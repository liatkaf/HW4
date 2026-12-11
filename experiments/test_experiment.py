"""Synthetic tests. Never runs Codex, Graphify, or a live research query."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

from experiment import (
    ACCOUNTING_BOUNDARY, CONSTRUCTION_BOUNDARY, account_invocations, assess,
    break_even, parse_codex_events, run_plan, summarize_preliminary, validate_usage,
)
from codex_runner import extract_final_answer

REFERENCE = [{"entity": "SYNTHETIC_ENTITY", "value": 11, "unit": "fixture unit", "provenance": "fixture row 1"}]

FIXTURE_RUNNER = """
import json, os, pathlib, sys, time, uuid
request = json.load(sys.stdin)
mode = sys.argv[1]
assert set(os.listdir()) == set(request["source_files"])
assert request["fresh_session"] and request["model"] == "fixture-model"
if mode == "sleep":
    time.sleep(3)
if mode == "exit":
    sys.exit(7)
if mode == "evidence":
    print("not JSON")
    sys.exit(0)
session = "reused-session" if mode == "reuse" else str(uuid.uuid4())
usage = {"input_tokens": 100 if request["condition"] == "direct" else 80, "cached_input_tokens": 20, "output_tokens": 10}
events = [{"type": "thread.started", "thread_id": session}, {"type": "turn.started"},
          {"type": "turn.completed", "usage": usage}]
answer = [{"entity": "SYNTHETIC_ENTITY", "value": 0 if mode == "inaccurate" else 11,
           "unit": "fixture unit", "provenance": "fixture row 1"}]
print(json.dumps({"answer": answer, "invocations": [{"invocation_id": "primary", "parent_id": None, "provider": "codex",
    "model": "fixture-model", "scope": "exclusive_turn", "events": events}]}))
"""


def codex(invocation, session, parent=None):
    return {"invocation_id": invocation, "parent_id": parent, "provider": "codex",
            "model": "fixture-model", "scope": "exclusive_turn", "events": [
        {"type": "thread.started", "thread_id": session}, {"type": "turn.started"},
        {"type": "turn.completed", "usage": {"input_tokens": 100, "output_tokens": 10, "cached_input_tokens": 20,
                                             "reasoning_output_tokens": 2}}]}


class UsageTests(unittest.TestCase):
    def test_valid_codex_usage_does_not_charge_cache_and_reasoning_twice(self):
        _, usage = parse_codex_events(codex("parent", "s1")["events"])
        self.assertEqual(usage["total_tokens"], 110)
        self.assertEqual(usage["total_excluding_cached_input"], 90)
        self.assertIsNone(usage["cache_write_input_tokens"])

    def test_failed_and_multi_turn_events_rejected(self):
        started = codex("parent", "s1")["events"]
        for extra in ({"type": "turn.failed"}, started[-1]):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                parse_codex_events([*started, extra])

    def test_impossible_token_counts_rejected(self):
        with self.assertRaises(ValueError):
            validate_usage({"input_tokens": 0, "cached_input_tokens": 1, "output_tokens": 0})
        with self.assertRaises(ValueError):
            validate_usage({"input_tokens": True, "cached_input_tokens": 0, "output_tokens": 0})

    def test_distinct_child_is_counted_once(self):
        usage, ledger, comparable, _ = account_invocations(
            [codex("parent", "s1"), codex("child", "s2", "parent")], "fixture-model")
        self.assertEqual(usage["total_tokens"], 220)
        self.assertEqual(len(ledger), 2)
        self.assertTrue(comparable)

    def test_duplicate_session_and_inclusive_parent_rejected(self):
        parent = codex("parent", "s1")
        with self.assertRaises(ValueError):
            account_invocations([parent, codex("child", "s1", "parent")], "fixture-model")
        parent["scope"] = "includes_nested"
        with self.assertRaises(ValueError):
            account_invocations([parent], "fixture-model")

    def test_cyclic_and_missing_parents_rejected(self):
        p = codex("parent", "s1")
        with self.assertRaises(ValueError):
            account_invocations([p, codex("child", "s2", "missing")], "fixture-model")
        with self.assertRaises(ValueError):
            account_invocations([p, codex("child", "s2", "grandchild"),
                                 codex("grandchild", "s3", "child")], "fixture-model")

    def test_claude_usage_is_separate(self):
        foreign = {"invocation_id": "child", "parent_id": "parent", "provider": "claude",
                   "scope": "separate_provider", "model": "fixture-claude"}
        usage, ledger, comparable, _ = account_invocations([codex("parent", "s1"), foreign], "fixture-model")
        self.assertEqual(usage["total_tokens"], 110)
        self.assertIsNone(ledger[-1]["usage"])
        self.assertFalse(comparable)

    def test_accuracy_requires_exact_values_and_provenance(self):
        self.assertTrue(assess(REFERENCE, REFERENCE)["passed"])
        self.assertFalse(assess([{**REFERENCE[0], "value": 11.0}], REFERENCE)["passed"])
        self.assertFalse(assess([{**REFERENCE[0], "provenance": "other"}], REFERENCE)["passed"])

    def test_codex_launcher_uses_last_completed_agent_message(self):
        events = codex("root", "s1")["events"]
        events[2:2] = [
            {"type": "item.completed", "item": {"type": "agent_message", "text": "Progress message"}},
            {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(REFERENCE)}},
        ]
        self.assertEqual(extract_final_answer(events), REFERENCE)

    def test_single_turn_launcher_rejects_delegation_and_non_json(self):
        events = codex("root", "s1")["events"]
        events.insert(2, {"type": "item.completed", "item": {"type": "agent_message", "text": "bad"}})
        with self.assertRaises(ValueError):
            extract_final_answer(events)
        events[2]["item"]["text"] = json.dumps(REFERENCE)
        events.insert(2, {"type": "item.completed", "item": {"type": "collab_tool_call"}})
        with self.assertRaisesRegex(ValueError, "Delegate"):
            extract_final_answer(events)


class BreakEvenTests(unittest.TestCase):
    def setUp(self):
        scope = {"provider": "codex", "model": "fixture-model", "token_metric": "total_tokens"}
        self.spec = {"direct": 100, "graph": 70, "retrieval_scope": {**scope, "boundary": ACCOUNTING_BOUNDARY},
                     "construction": {"tokens": 101, "scope": {**scope, "boundary": CONSTRUCTION_BOUNDARY}}}

    def test_finite_threshold_uses_ceiling(self):
        self.assertEqual(break_even(self.spec)["query_count"], 4)

    def test_zero_or_negative_saving(self):
        for total in (100, 110):
            self.assertEqual(break_even({**self.spec, "graph": total})["status"], "no_positive_token_saving")

    def test_missing_construction_cost(self):
        self.assertEqual(break_even({**self.spec, "construction": None})["status"], "missing_construction_cost")

    def test_mixed_scope_rejected(self):
        self.spec["construction"]["scope"]["boundary"] = "build-and-qa"
        self.assertEqual(break_even(self.spec)["status"], "incompatible_measurement_scopes")

    def test_invalid_measurement(self):
        for value in (float("nan"), True, -1):
            self.assertEqual(break_even({**self.spec, "direct": value})["status"], "invalid_measurement_input")

    def test_malformed_scope_precedes_missing_cost_or_zero_saving(self):
        for graph in (70, 100):
            with self.subTest(graph=graph):
                spec = {**self.spec, "graph": graph, "retrieval_scope": None, "construction": None}
                self.assertEqual(break_even(spec)["status"], "invalid_measurement_input")
        spec = {**self.spec, "graph": 100, "construction": {"tokens": 101, "scope": []}}
        self.assertEqual(break_even(spec)["status"], "invalid_measurement_input")


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.plan_path = self.base / "plan.json"
        runner = self.base / "synthetic_runner.py"
        runner.write_text(FIXTURE_RUNNER, encoding="utf-8")
        (self.base / "reference.json").write_text(json.dumps(REFERENCE), encoding="utf-8")
        conditions = {}
        for name, source in (("direct", "countries.xlsx"), ("graph", "kg-a.json")):
            payload = b"SYNTHETIC INPUT FILE - NOT RESEARCH DATA"
            (self.base / source).write_bytes(payload)
            conditions[name] = {
                "command": [sys.executable, str(runner), "ok"],
                "sources": {source: {"path": source, "sha256": hashlib.sha256(payload).hexdigest(), "validation": "missing.json"}},
            }
        self.plan = {"version": "1.0", "scope": "countries", "question": "Synthetic test prompt",
                     "output_requirements": "Exact ordered rows", "model": "fixture-model", "reasoning": "low",
                     "repetitions": 2, "timeout_seconds": 2, "reference": "reference.json", "conditions": conditions}

    def execute(self, fixture=True):
        self.plan_path.write_text(json.dumps(self.plan), encoding="utf-8")
        return run_plan(self.plan_path, fixture)

    def test_synthetic_paired_fixture(self):
        result = self.execute()
        self.assertEqual(result["evidence_kind"], "synthetic_fixture")
        self.assertEqual(result["complete_valid_pairs"], 2)
        self.assertEqual(result["comparison"]["total_tokens"]["saving"], 20)
        self.assertEqual([r["condition"] for r in result["runs"]], ["direct", "graph", "graph", "direct"])

    def test_missing_kg_b_and_validation_block_research(self):
        with self.assertRaises(FileNotFoundError):
            self.execute(fixture=False)
        self.plan["scope"] = "combined"
        with self.assertRaisesRegex(ValueError, "source set"):
            self.execute()

    def test_digest_mismatch_blocks_even_fixtures(self):
        (self.base / "countries.xlsx").write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            self.execute()

    def test_reused_session_is_excluded(self):
        for config in self.plan["conditions"].values():
            config["command"][-1] = "reuse"
        result = self.execute()
        self.assertEqual([row["status"] for row in result["runs"]].count("reused_session"), 3)
        self.assertIsNone(result["comparison"])

    def test_failed_or_timed_out_runner_has_no_comparison(self):
        self.plan["repetitions"] = 1
        self.plan["timeout_seconds"] = 1
        self.plan["conditions"]["direct"]["command"][-1] = "sleep"
        self.plan["conditions"]["graph"]["command"][-1] = "exit"
        result = self.execute()
        self.assertEqual([r["status"] for r in result["runs"]], ["timeout", "runner_failed"])
        self.assertIsNone(result["comparison"])

    def test_invalid_evidence_and_inaccurate_answer_excluded(self):
        self.plan["repetitions"] = 1
        self.plan["conditions"]["direct"]["command"][-1] = "evidence"
        self.plan["conditions"]["graph"]["command"][-1] = "inaccurate"
        result = self.execute()
        self.assertEqual([r["status"] for r in result["runs"]], ["invalid_evidence", "inaccurate"])
        self.assertIsNone(result["comparison"])


class PublishedPreliminaryArithmeticTests(unittest.TestCase):
    def test_recalculate_from_unchanged_published_evidence(self):
        root = Path(__file__).resolve().parent.parent
        result = summarize_preliminary(root / "kg-a/measurements/calibration/retrieval_results.json")
        self.assertAlmostEqual(result["statistics"]["direct"]["cached_input_tokens"]["mean"], 44160)
        self.assertAlmostEqual(result["statistics"]["graph"]["cached_input_tokens"]["mean"], 48768)
        self.assertAlmostEqual(result["total_tokens"]["percentage"], -1.9430183)
        self.assertAlmostEqual(result["total_excluding_cached_input"]["percentage"], 41.8717869)


if __name__ == "__main__":
    unittest.main()
