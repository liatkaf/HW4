"""Country-population and Nobel-count orchestration. This module does not acquire real data."""

from collections import Counter
from dataclasses import dataclass, field
from decimal import Decimal, localcontext
from fractions import Fraction
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
import argparse
import json
from pathlib import Path
import sys
from typing import Callable, Protocol
import unicodedata
from uuid import uuid4

from transport import OneShot, TransportError, strict_json

VERSION = "1.0"
BATCH_SIZE = 20
SCOPES = frozenset({"country", "territory", "historical", "overlapping", "geographic", "unknown"})
AFFILIATIONS = frozenset({"single", "policy_allocated", "unresolved"})
ARTIFACTS = ("kg-b/nobel.xlsx", "kg-b/build_nobel.py", "kg-b/graphify-out/graph.json")


@dataclass(frozen=True)
class Match:
    canonical_country: str
    source: str


@dataclass(frozen=True)
class ReviewedScope:
    scope: str
    source: str


@dataclass(frozen=True)
class RankingPolicy:
    included_scopes: frozenset[str] = frozenset({"country"})
    allow_policy_allocated_affiliations: bool = False
    require_population_date: bool = True
    population_reference_date: str | None = None
    matches: dict[str, Match] = field(default_factory=dict)
    reviewed_scopes: dict[str, ReviewedScope] = field(default_factory=dict)


class NobelAdapter(Protocol):
    def counts(self, question: str, request_id: str, log: list[dict]) -> dict:
        """Return a versioned count envelope. See README for the KG-B adapter contract."""
        ...


@dataclass(frozen=True)
class ArtifactKG_B:
    """Call a future trusted adapter only after input and methodology readiness checks."""

    project: Path
    methodology: Path | None = None
    transport: OneShot | None = None

    def counts(self, question: str, request_id: str, log: list[dict]) -> dict:
        missing = [path for path in ARTIFACTS if not (self.project / path).is_file()]
        if self.methodology is None or not self.methodology.is_file():
            missing.append("reviewed_counting_methodology")
        if self.transport is None:
            missing.append("configured_kg_b_adapter")
        if missing:
            return {
                "protocol_version": VERSION, "request_id": request_id,
                "status": "kg_b_unavailable", "missing": missing,
            }
        return self.transport.request({
            "protocol_version": VERSION, "request_id": request_id,
            "operation": "nobel_counts", "question": question,
        }, log)


def text_value(value: object, limit: int = 400) -> bool:
    return (isinstance(value, str) and 0 < len(value) <= limit and value.strip() == value
            and value.isprintable())


def read_policy(value: dict) -> RankingPolicy:
    allowed = {"included_scopes", "allow_policy_allocated_affiliations",
               "require_population_date", "population_reference_date", "matches", "reviewed_scopes"}
    if not isinstance(value, dict) or value.keys() - allowed:
        raise ValueError("invalid ranking policy fields")
    scopes = value.get("included_scopes", ["country"])
    allow_multiple = value.get("allow_policy_allocated_affiliations", False)
    require_date = value.get("require_population_date", True)
    on_date = value.get("population_reference_date")
    aliases = value.get("matches", {})
    scopes_to_review = value.get("reviewed_scopes", {})
    if not isinstance(scopes, list) or not scopes or not all(isinstance(s, str) and s in SCOPES for s in scopes):
        raise ValueError("invalid included scopes")
    if type(allow_multiple) is not bool or type(require_date) is not bool:
        raise ValueError("invalid affiliation or date policy")
    if ((on_date is not None and not text_value(on_date, 80)) or not isinstance(aliases, dict)
            or not isinstance(scopes_to_review, dict)):
        raise ValueError("invalid date or match policy")
    matches = {}
    for original, match in aliases.items():
        if (not text_value(original, 160) or not isinstance(match, dict)
                or set(match) != {"canonical_country", "source"}
                or not text_value(match["canonical_country"], 160) or not text_value(match["source"])):
            raise ValueError("invalid documented country match")
        matches[original] = Match(match["canonical_country"], match["source"])
    checked_scopes = {}
    for country, scoped in scopes_to_review.items():
        if (not text_value(country, 160) or not isinstance(scoped, dict) or set(scoped) != {"scope", "source"}
                or scoped["scope"] not in ("country", "territory") or not text_value(scoped["source"])):
            raise ValueError("invalid independently reviewed scope")
        checked_scopes[country] = ReviewedScope(scoped["scope"], scoped["source"])
    return RankingPolicy(frozenset(scopes), allow_multiple, require_date, on_date, matches, checked_scopes)


def validate_nobel_result(envelope: object, request_id: str, synthetic: bool) -> tuple[str, list[dict]]:
    if (not isinstance(envelope, dict) or envelope.get("status") != "ok"
            or envelope.get("protocol_version") != VERSION or envelope.get("request_id") != request_id
            or envelope.get("synthetic") is not synthetic or not text_value(envelope.get("methodology"))):
        raise ValueError("invalid KG-B response envelope")
    records = envelope.get("records")
    if not isinstance(records, list) or len(records) > 1000:
        raise ValueError("invalid KG-B record list")
    for record in records:
        if (not isinstance(record, dict) or set(record) != {"entity", "scope", "affiliation", "laureate_count", "source"}
                or not text_value(record["entity"], 160) or not isinstance(record["scope"], str)
                or record["scope"] not in SCOPES or not isinstance(record["affiliation"], str)
                or record["affiliation"] not in AFFILIATIONS
                or (record["laureate_count"] is not None and
                    (type(record["laureate_count"]) is not int or not 0 <= record["laureate_count"] <= 10**12))
                or not text_value(record["source"])):
            raise ValueError("invalid KG-B record")
    return envelope["methodology"], records


def select_candidates(records: list[dict], policy: RankingPolicy, excluded: list[dict]) -> list[tuple[dict, str]]:
    candidates = []
    for record in records:
        entity, scope = record["entity"], record["scope"]
        match = policy.matches.get(entity)
        if scope not in policy.included_scopes or scope == "unknown":
            excluded.append({"entity": entity, "reason": f"scope_{scope}"})
        elif record["affiliation"] == "unresolved" or (
            record["affiliation"] == "policy_allocated" and not policy.allow_policy_allocated_affiliations
        ):
            excluded.append({"entity": entity, "reason": "affiliation_policy"})
        elif record["laureate_count"] is None:
            excluded.append({"entity": entity, "reason": "missing_laureate_count"})
        else:
            candidates.append((record, match.canonical_country if match else entity))
    return candidates


def populate(
    candidates: list[tuple[dict, str]], population_request: Callable[[dict], dict],
    country_validator: Callable[[dict, dict], dict], batch_size: int,
) -> dict[str, dict]:
    requested = list(dict.fromkeys(key for _, key in candidates))
    resolved = {}
    for index in range(0, len(requested), batch_size):
        batch = requested[index:index + batch_size]
        request = {
            "protocol_version": VERSION, "request_id": uuid4().hex, "operation": "lookup",
            "countries": batch, "fields": ["population"],
        }
        response = country_validator(population_request(request), request)
        results = response.get("results")
        if (not isinstance(results, list) or len(results) != len(batch)
                or [result.get("requested_country") for result in results] != batch):
            raise ValueError("Agent A response does not correlate to batch")
        resolved.update(zip(batch, results))
    return resolved


def country_population(candidate: dict, requested: str, reply: dict, policy: RankingPolicy):
    status = reply.get("status")
    if status in {"not_found", "ambiguous"}:
        return f"population_{status}", None
    if status not in {"ok", "partial"}:
        return "population_retrieval_error", None
    canonical = reply.get("canonical_country")
    if canonical != requested:
        return "unapproved_country_mapping", None
    scope_source = None
    if reply.get("entity_scope") != candidate["scope"]:
        reviewed = policy.reviewed_scopes.get(canonical)
        if (reply.get("entity_scope") != "unknown" or reviewed is None or reviewed.scope != candidate["scope"]
                or reviewed.scope not in {"country", "territory"}):
            return "entity_scope_mismatch", None
        scope_source = reviewed.source
    fact = reply.get("facts", {}).get("population")
    if not isinstance(fact, dict) or fact.get("value") is None:
        return "missing_population", None
    value, date, source = fact.get("value"), fact.get("reference_date"), fact.get("source")
    if type(value) is not int or not 0 < value <= 10**12:
        return "invalid_population", None
    if fact.get("unit") != "people" or not isinstance(source, dict) or not source:
        return "invalid_population_unit_or_provenance", None
    if (policy.require_population_date or date is not None) and not text_value(date, 80):
        return "missing_or_invalid_population_date", None
    if policy.population_reference_date is not None and date != policy.population_reference_date:
        return "population_date_outside_policy", None
    return None, (canonical, value, date, source, scope_source)


def rate_text(value: Fraction) -> str:
    with localcontext() as context:
        context.prec = 28
        return format(Decimal(value.numerator) / Decimal(value.denominator), ".12f")


def country_key(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def coordinate(
    question: str, adapter: NobelAdapter, population_request: Callable[[dict], dict],
    country_validator: Callable[[dict, dict], dict], policy: RankingPolicy = RankingPolicy(),
    *, synthetic: bool = False, log: list[dict] | None = None,
    country_name_validator: Callable[[str], bool] = text_value,
    batch_size: int = BATCH_SIZE,
) -> dict:
    exchanges = log if log is not None else []
    request_id = uuid4().hex
    base = {"protocol_version": VERSION, "request_id": request_id, "synthetic": synthetic,
            "ranking": [], "excluded": [], "unmatched": [], "warnings": []}
    if not text_value(question, 1000) or type(batch_size) is not int or not 1 <= batch_size <= BATCH_SIZE:
        return {**base, "status": "invalid_request"}
    try:
        counts = adapter.counts(question, request_id, exchanges)
        if (isinstance(counts, dict) and counts.get("status") == "kg_b_unavailable"
                and counts.get("protocol_version") == VERSION and counts.get("request_id") == request_id):
            return {**base, "status": "kg_b_unavailable", "missing": counts.get("missing", [])}
        methodology, records = validate_nobel_result(counts, request_id, synthetic)
    except (TransportError, ValueError):
        return {**base, "status": "error", "error": "invalid_or_failed_kg_b_response"}

    proposed = select_candidates(records, policy, base["excluded"])
    mapped_counts = Counter(country_key(requested) for _, requested in proposed)
    candidates = []
    try:
        for record, requested in proposed:
            if mapped_counts[country_key(requested)] > 1:
                base["excluded"].append({"entity": record["entity"], "reason": "duplicate_canonical_candidate"})
            elif not country_name_validator(requested):
                base["unmatched"].append({"entity": record["entity"], "reason": "invalid_country_lookup_name"})
            else:
                candidates.append((record, requested))
        resolved = populate(candidates, population_request, country_validator, batch_size)
    except (TransportError, OSError, ValueError):
        return {**base, "status": "error", "error": "invalid_or_failed_agent_a_response"}

    rankable = []
    for record, requested in candidates:
        reason, result = country_population(record, requested, resolved[requested], policy)
        if reason:
            bucket = "unmatched" if reason in {
                "population_not_found", "population_ambiguous", "unapproved_country_mapping", "entity_scope_mismatch"
            } else "excluded"
            base[bucket].append({"entity": record["entity"], "reason": reason})
            continue
        canonical, population, date, population_source, scope_source = result
        rate = Fraction(record["laureate_count"] * 1_000_000, population)
        match = policy.matches.get(record["entity"])
        rankable.append((rate, {
            "entity": record["entity"], "canonical_country": canonical, "scope": record["scope"],
            "laureate_count": record["laureate_count"], "population": population,
            "population_reference_date": date, "laureates_per_million": rate_text(rate),
            "nobel_source": record["source"], "population_source": population_source,
            "match_source": match.source if match else None,
            "reviewed_scope_source": scope_source,
        }))
    rankable.sort(key=lambda item: (-item[0], item[1]["canonical_country"].casefold()))
    previous = None
    rank = 0
    for index, (rate, item) in enumerate(rankable, 1):
        if rate != previous:
            rank = index
        base["ranking"].append({**item, "rank": rank})
        previous = rate
    dates = {item["population_reference_date"] for item in base["ranking"]}
    if len(dates) > 1:
        base["warnings"].append("mixed_population_reference_dates")
    status = "partial" if base["unmatched"] or base["excluded"] or not rankable else "ok"
    return {**base, "status": status, "methodology": methodology}


@lru_cache(maxsize=1)
def load_country_protocol(project: Path):
    spec = spec_from_file_location("hw4_country_protocol", project / "kg-a" / "agent-a" / "protocol.py")
    if spec is None or spec.loader is None:
        raise ValueError("Agent A protocol unavailable")
    protocol = module_from_spec(spec)
    sys.modules[spec.name] = protocol
    spec.loader.exec_module(protocol)
    return protocol


def load_country_validator(project: Path) -> Callable:
    return load_country_protocol(project).validate_response


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--kg-b-methodology", type=Path)
    parser.add_argument("--kg-b-command", help="Trusted command argv as a JSON array")
    parser.add_argument("--agent-a-command", help="Optional trusted command argv as a JSON array")
    parser.add_argument("--timeout", type=float, default=180)
    parser.add_argument("--batch-size", type=int, default=8)
    args = parser.parse_args()
    project = Path(__file__).resolve().parent.parent

    def command(value, fallback=None):
        argv = strict_json(value) if value is not None else fallback
        if not isinstance(argv, list) or not argv:
            raise ValueError("command must be a JSON argv array")
        return OneShot(tuple(argv), project, args.timeout)

    try:
        policy = read_policy(strict_json(args.policy.read_text(encoding="utf-8"))) if args.policy else RankingPolicy()
        methodology = args.kg_b_methodology
        adapter = ArtifactKG_B(project, methodology, command(args.kg_b_command) if args.kg_b_command else None)
        audit = []
        country = command(args.agent_a_command, [
            sys.executable, str(project / "kg-a" / "agent-a" / "agent.py"), "--mode", "codex",
        ])
        output = coordinate(
            args.question, adapter, lambda request: country.request(request, audit),
            lambda reply, request: load_country_validator(project)(reply, request), policy, log=audit,
            country_name_validator=lambda name: load_country_protocol(project).is_country_name(name),
            batch_size=args.batch_size,
        )
    except (OSError, ValueError):
        output = {"status": "invalid_configuration"}
        audit = []
    print(json.dumps({**output, "exchange_log": audit}, ensure_ascii=True))
    return 0 if output["status"] in {"ok", "partial"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
