"""Synthetic coordinator and transport tests. None of these values are research data."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

from coordinator import ArtifactKG_B, Match, RankingPolicy, coordinate, read_policy
from transport import OneShot, TransportError, strict_json


PROJECT = Path(__file__).resolve().parent.parent
QUESTION = "Synthetic countries per million fixture"


def record(entity, count=8, scope="country", affiliation="single"):
    return {"entity": entity, "scope": scope, "affiliation": affiliation,
            "laureate_count": count, "source": "SYNTHETIC FIXTURE"}


class SyntheticCounts:
    def __init__(self, records, synthetic=True):
        self.records = records
        self.synthetic = synthetic

    def counts(self, question, request_id, log):
        return {"protocol_version": "1.0", "request_id": request_id, "status": "ok",
                "synthetic": self.synthetic, "methodology": "SYNTHETIC FIXTURE ONLY",
                "records": self.records}


def fixture_country_request(request):
    def country(name):
        attributes = {
            "Fixture Alpha": (2_000_000, "1 Jan 2000", "country"),
            "Fixture Beta": (1_000_000, "1 Jan 2001", "country"),
            "Fixture Gamma": (4_000_000, "1 Jan 2000", "country"),
            "Fixture Territory": (2_000_000, "1 Jan 2000", "territory"),
            "Fixture Bad Population": (0, "1 Jan 2000", "country"),
            "Fixture Missing Population": (None, "1 Jan 2000", "country"),
            "Fixture Missing Date": (2_000_000, None, "country"),
            "Fixture Unknown Scope": (2_000_000, "1 Jan 2000", "unknown"),
        }.get(name)
        status = "ok" if attributes else "not_found"
        value, date, scope = attributes or (None, None, None)
        return {
            "protocol_version": "1.0", "request_id": request["request_id"],
            "agent_id": "country-expert-a", "status": status, "requested_country": name,
            "canonical_country": name if attributes else None, "entity_scope": scope,
            "facts": {"population": {"value": value, "unit": "people", "reference_date": date,
                                     "source": {"graph": "SYNTHETIC"}}} if attributes else {},
            "provenance": [], "warnings": [],
        }

    return {
        "protocol_version": "1.0", "request_id": request["request_id"],
        "agent_id": "country-expert-a", "status": "partial", "requested_country": None,
        "canonical_country": None, "facts": {}, "provenance": [], "warnings": [],
        "results": [country(name) for name in request["countries"]],
    }


def fixture_validate(reply, request):
    if reply.get("request_id") != request["request_id"]:
        raise ValueError("invalid synthetic correlation")
    return reply


class CoordinatorTests(unittest.TestCase):
    def run_fixture(self, records, policy=RankingPolicy(), population=fixture_country_request, synthetic=True):
        return coordinate(QUESTION, SyntheticCounts(records), population, fixture_validate,
                          policy, synthetic=synthetic)

    def test_higher_rate_first_and_ties_share_rank(self):
        result = self.run_fixture([
            record("Fixture Alpha", 8), record("Fixture Beta", 9), record("Fixture Gamma", 16)
        ])
        self.assertTrue(result["synthetic"])
        self.assertEqual(result["status"], "ok")
        self.assertEqual([(r["canonical_country"], r["rank"], r["laureates_per_million"])
                          for r in result["ranking"]],
                         [("Fixture Beta", 1, "9.000000000000"),
                          ("Fixture Alpha", 2, "4.000000000000"),
                          ("Fixture Gamma", 2, "4.000000000000")])
        self.assertEqual(result["warnings"], ["mixed_population_reference_dates"])
        self.assertEqual(result["ranking"][0]["population_source"], {"graph": "SYNTHETIC"})

    def test_no_silent_discard_for_missing_or_unmatched(self):
        result = self.run_fixture([
            record("Fixture Unknown"), record("Fixture Missing Population"),
            record("Fixture Bad Population"), record("Fixture Missing Date"),
            record("Fixture Beta", None),
        ])
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["unmatched"], [{"entity": "Fixture Unknown", "reason": "population_not_found"}])
        self.assertEqual({item["reason"] for item in result["excluded"]},
                         {"missing_population", "invalid_population", "missing_or_invalid_population_date",
                          "missing_laureate_count"})

    def test_scopes_aliases_and_affiliations_are_explicit(self):
        result = self.run_fixture([
            record("Fixture Historic", scope="historical"), record("Fixture Overlap", scope="overlapping"),
            record("Fixture Territory", scope="territory"),
            record("Fixture Alpha Alias"), record("Fixture Beta", affiliation="unresolved"),
        ], RankingPolicy(matches={"Fixture Alpha Alias": Match("Fixture Alpha", "SYNTHETIC MATCH")}))
        self.assertEqual(result["ranking"][0]["match_source"], "SYNTHETIC MATCH")
        self.assertEqual({e["reason"] for e in result["excluded"]},
                         {"scope_historical", "scope_overlapping", "scope_territory", "affiliation_policy"})

    def test_historical_alias_to_current_country_stays_unmatched(self):
        result = self.run_fixture([record("Fixture Historic", scope="historical")],
                                  RankingPolicy(frozenset({"historical"}),
                                                matches={"Fixture Historic": Match("Fixture Alpha", "SYNTHETIC")}))
        self.assertEqual(result["ranking"], [])
        self.assertEqual(result["unmatched"][0]["reason"], "entity_scope_mismatch")

    def test_opt_in_policy_allocated_counts_and_territories(self):
        result = self.run_fixture([record("Fixture Territory", scope="territory", affiliation="policy_allocated")],
                                  RankingPolicy(frozenset({"territory"}), True))
        self.assertEqual(result["ranking"][0]["scope"], "territory")

    def test_unknown_agent_scope_requires_reviewed_evidence(self):
        rows = [record("Fixture Unknown Scope")]
        self.assertEqual(self.run_fixture(rows)["unmatched"][0]["reason"], "entity_scope_mismatch")
        policy = read_policy({"reviewed_scopes": {
            "Fixture Unknown Scope": {"scope": "country", "source": "SYNTHETIC REVIEW RECORD"}
        }})
        ranked = self.run_fixture(rows, policy)["ranking"][0]
        self.assertEqual(ranked["reviewed_scope_source"], "SYNTHETIC REVIEW RECORD")

    def test_reviewed_scope_never_overrides_known_conflict(self):
        policy = read_policy({"included_scopes": ["territory"], "reviewed_scopes": {
            "Fixture Alpha": {"scope": "territory", "source": "SYNTHETIC CONFLICT"}
        }})
        result = self.run_fixture([record("Fixture Alpha", scope="territory")], policy)
        self.assertEqual(result["unmatched"][0]["reason"], "entity_scope_mismatch")

    def test_zero_laureates_is_a_valid_observation(self):
        result = self.run_fixture([record("Fixture Beta", 0)])
        self.assertEqual(result["ranking"][0]["laureates_per_million"], "0.000000000000")

    def test_different_population_date_can_be_excluded(self):
        result = self.run_fixture([record("Fixture Beta")],
                                  RankingPolicy(population_reference_date="1 Jan 2000"))
        self.assertEqual(result["excluded"][0]["reason"], "population_date_outside_policy")

    def test_duplicate_canonical_country_is_not_double_counted(self):
        result = self.run_fixture([record("Fixture Alpha"), record("Fixture Alias")],
                                  RankingPolicy(matches={"Fixture Alias": Match("Fixture Alpha", "SYNTHETIC MATCH")}))
        self.assertEqual(result["ranking"], [])
        self.assertEqual([item["reason"] for item in result["excluded"]], ["duplicate_canonical_candidate"] * 2)

    def test_normalized_duplicate_names_never_share_agent_lookup_batch(self):
        result = self.run_fixture([record("Fixture Alpha"), record("fixture ALPHA")],
                                  population=lambda _: self.fail("unexpected population lookup"))
        self.assertEqual([item["reason"] for item in result["excluded"]], ["duplicate_canonical_candidate"] * 2)

    def test_invalid_name_is_unmatched_without_poisoning_batch(self):
        result = coordinate(QUESTION, SyntheticCounts([record("Fixture / Invalid"), record("Fixture Alpha")]),
                            fixture_country_request, fixture_validate, synthetic=True,
                            country_name_validator=lambda name: "/" not in name)
        self.assertEqual(result["unmatched"][0]["reason"], "invalid_country_lookup_name")
        self.assertEqual(result["ranking"][0]["canonical_country"], "Fixture Alpha")

    def test_population_requests_are_batched(self):
        batches = []
        def population(request):
            batches.append(len(request["countries"]))
            return fixture_country_request(request)
        self.run_fixture([record(f"Fixture {i}") for i in range(41)], population=population)
        self.assertEqual(batches, [20, 20, 1])

    def test_response_mismatched_correlation_fails_closed(self):
        result = self.run_fixture([record("Fixture Alpha")],
                                  population=lambda request: {**fixture_country_request(request), "request_id": "wrong"})
        self.assertEqual(result["error"], "invalid_or_failed_agent_a_response")

    def test_synthetic_result_cannot_be_used_as_real(self):
        result = self.run_fixture([record("Fixture Alpha")], synthetic=False)
        self.assertEqual(result["error"], "invalid_or_failed_kg_b_response")

    def test_missing_artifacts_never_invoke_population(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = coordinate(QUESTION, ArtifactKG_B(Path(tmp)),
                                lambda _: self.fail("unexpected population invocation"), fixture_validate)
        self.assertEqual(result["status"], "kg_b_unavailable")
        self.assertIn("kg-b/nobel.xlsx", result["missing"])

    def test_policy_rejects_unattributed_alias(self):
        with self.assertRaises(ValueError):
            read_policy({"matches": {"Fixture Unknown": {"canonical_country": "Fixture Alpha"}}})


class TransportTests(unittest.TestCase):
    def launcher(self, script, timeout=10, max_bytes=1_000_000):
        return OneShot((sys.executable, "-c", script), PROJECT, timeout=timeout, max_bytes=max_bytes)

    def test_one_shot_correlates_json_status_and_keeps_logs_minimal(self):
        transport = self.launcher("import json,sys; r=json.load(sys.stdin); print(json.dumps(dict(request_id=r['request_id'], operation='pong')))")
        log = []
        result = transport.request({"request_id": "synthetic-transport", "operation": "ping",
                                    "private_fixture": "not part of log"}, log)
        self.assertEqual(result["operation"], "pong")
        self.assertEqual(set(log[0]), {"request_id", "status", "elapsed_ms"})
        self.assertEqual(log[0]["status"], "received")

    def test_failed_correlations_and_timeouts_are_reported(self):
        with self.assertRaisesRegex(TransportError, "correlation_mismatch"):
            self.launcher("print('{\"request_id\":\"different\"}')").request({"request_id": "synthetic-transport"})
        with self.assertRaisesRegex(TransportError, "timeout"):
            self.launcher("import time; time.sleep(4)", timeout=0.1).request({"request_id": "synthetic-transport"})

    def test_malformed_duplicate_nonfinite_json_is_rejected(self):
        for text in ('{"a": 1, "a": 2}', '{"a": NaN}', '{'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                strict_json(text)

    def test_oversized_response_is_rejected(self):
        with self.assertRaisesRegex(TransportError, "response_too_large"):
            self.launcher("print('x'*1000)", max_bytes=100).request({"request_id": "synthetic-transport"})

    def test_shell_wrappers_rejected(self):
        with self.assertRaises(ValueError):
            OneShot(("arbitrary.cmd",), PROJECT)


if __name__ == "__main__":
    unittest.main(verbosity=2)
