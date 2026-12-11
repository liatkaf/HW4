"""Validated source adapters and matched all-years Nobel-per-million calculation."""

import argparse
from hashlib import sha256
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

from coordinator import (
    ArtifactKG_B, RankingPolicy, ReviewedScope, VERSION, coordinate, load_country_protocol, validate_nobel_result,
)
from transport import OneShot, TransportError, is_request_id, strict_json

ROOT = Path(__file__).resolve().parent.parent
QUESTION = "Which countries have the highest number of Nobel laureates per million inhabitants?"
METHOD = "Wikipedia ByCountry Summary (oldid 1387815793), 1901–last update; laureates, not prizes"
REVIEW_SOURCE = "KG-B ByCountry and KG-A population exact-match review, integration/COUNTRY_RECONCILIATION.md"
SCOPE_EXCEPTIONS = {
    "Russia/USSR": "historical", "Yugoslavia": "historical",
    "Faroe Islands": "territory", "Hong Kong": "territory", "Tibet": "territory",
}
PINNED_COUNTS = 83
PINNED_POPULATION = 239
NOBEL_URL = "https://en.wikipedia.org/w/index.php?title=List_of_Nobel_laureates_by_country&oldid=1387815793#Summary"
POPULATION_URL = "https://en.wikipedia.org/wiki/List_of_countries_and_dependencies_by_population"
A_WORKBOOK = "kg-a/countries.xlsx"
B_WORKBOOK = "kg-b/nobel.xlsx"
A_GRAPH = "kg-a/graphify-out/graph.json"
B_GRAPH = "kg-b/graphify-out/graph.json"
PINNED_HASHES = {
    A_WORKBOOK: "617ce14ab2a6714a7b947a50df25ec2da2125070547306b86b21cefbb6f57f15",
    B_WORKBOOK: "0b8c8df93aceb652a861e9495df065d0fe0458bb159c0dbd8bb05dbe4584be72",
    A_GRAPH: "6a93986b6e7df9712be46c5444ebc187a8b0dbb91e2c70b5c4b873c347b193a4",
    B_GRAPH: "3f0b8cc77449741ef64d30a7ed5ef16041d41e465f7924f483a4ff60c7eadc7b",
}

BYCOUNTRY = re.compile(r"^(.+): (\d+) Nobel laureates \(ByCountry, 1901 to source update\)$")
EMPTY_BYCOUNTRY = re.compile(r"^(.+): laureate count empty in source \(ByCountry\)$")
NODE = re.compile(r"^NODE (.*?) \[src=.*? loc=(.*?) community=.*\]\s*$")
SEED = re.compile(r"graphify_[\w]+\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned(root, relative_path):
    path = root / relative_path
    with path.open("rb") as file:
        digest = sha256()
        for block in iter(lambda: file.read(1_048_576), b""):
            digest.update(block)
    require(digest.hexdigest() == PINNED_HASHES[relative_path], "research artifact digest mismatch")
    return path


def population_row(country, date, value, row, url, retrieved, source_row):
    require(isinstance(country, str) and country and type(value) is int and value > 0
            and isinstance(date, str) and date.strip(), "invalid Population row")
    return (country, {
        "value": value, "unit": "people", "reference_date": date,
        "source": {"file": A_WORKBOOK, "sheet": "Population", "row": row, "column": "B",
                   "source_url": url, "retrieved": retrieved, "source_row": source_row},
    })


def nobel_row(country, value, row, url):
    require(isinstance(country, str) and country and (value is None or type(value) is int and value >= 0),
            "invalid ByCountry row")
    return {"entity": country, "scope": SCOPE_EXCEPTIONS.get(country, "country"),
            "laureate_count": value, "affiliation": "policy_allocated",
            "source": f"{B_WORKBOOK}:ByCountry!B{row} | {url}"}


def unique_records(records, key, number):
    keys = [key(record) for record in records]
    require(len(keys) == number and len(keys) == len(set(keys)), "unexpected source coverage or duplicates")
    return records


def sheet_source(book, name, expected_url):
    rows = [(i, r[1], r[2]) for i, r in enumerate(book["Sources"].values, 1) if r[0] == name]
    require(len(rows) == 1 and rows[0][1] == expected_url, "unexpected workbook source")
    index, url, retrieved = rows[0]
    return url, str(retrieved).split(" ")[0], index


def direct_inputs(root):
    from openpyxl import load_workbook

    book = load_workbook(pinned(root, A_WORKBOOK), read_only=True, data_only=True)
    try:
        url, retrieved, source_row = sheet_source(book, "Population", POPULATION_URL)
        rows = iter(book["Population"].values)
        require(next(rows) == ("Country", "Population", "Date"), "unexpected Population schema")
        population = [population_row(name, date, value, row, url, retrieved, source_row)
                      for row, (name, value, date) in enumerate(rows, 2)]
    finally:
        book.close()

    book = load_workbook(pinned(root, B_WORKBOOK), read_only=True, data_only=True)
    try:
        url, _, _ = sheet_source(book, "ByCountry", NOBEL_URL)
        rows = iter(book["ByCountry"].values)
        require(next(rows) == ("Country", "Laureates"), "unexpected ByCountry schema")
        counts = [nobel_row(name, count, row, url) for row, (name, count) in enumerate(rows, 2)]
    finally:
        book.close()
    return counts, population


def read_neighborhood(path, matches_seed):
    graph = json.loads(path.read_bytes())
    nodes = {node["id"]: node for node in graph["nodes"]}
    require(len(nodes) == len(graph["nodes"]), "duplicate graph node identifier")
    seeds = [node for node in nodes.values() if matches_seed(node)]
    require(len(seeds) == 1, "missing or ambiguous Graphify seed")
    seed = seeds[0]["id"]
    require(SEED.fullmatch(seed), "invalid Graphify seed")
    executable = shutil.which("graphify")
    if executable is None:
        raise OSError("Graphify CLI unavailable")
    with TemporaryDirectory(prefix="hw4-research-") as directory:
        query_graph = Path(directory) / "graph.json"
        shutil.copyfile(path, query_graph)
        completed = subprocess.run(
            [executable, "query", "source records", "--seed", seed, "--depth", "1", "--budget", "50000",
             "--graph", str(query_graph)], cwd=directory, shell=False,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=60, check=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
    observed = {tuple(match.groups()) for line in completed.stdout.decode("utf-8").splitlines()
                if (match := NODE.fullmatch(line))}
    linked = set()
    for edge in graph["links"]:
        if edge.get("confidence") != "EXTRACTED":
            continue
        if edge["source"] == seed:
            linked.add(edge["target"])
        if edge["target"] == seed:
            linked.add(edge["source"])
    return seeds[0], [nodes[key] for key in linked
                      if (nodes[key]["label"], nodes[key].get("source_location")) in observed]


def graph_nobel_counts(root):
    _, neighbors = read_neighborhood(pinned(root, B_GRAPH), lambda n: n.get("label") == "Sheet: ByCountry")
    source = [node for node in neighbors if node.get("source_location") == "Sources row 1"]
    require(len(source) == 1 and source[0].get("source_url") == NOBEL_URL, "missing KG-B Summary provenance")
    counts = []
    for node in neighbors:
        location = re.fullmatch(r"ByCountry row (\d+)", node.get("source_location") or "")
        if not location:
            continue
        exact = BYCOUNTRY.fullmatch(node["label"])
        missing = EMPTY_BYCOUNTRY.fullmatch(node["label"])
        require(exact or missing, "unclear KG-B laureate count")
        name, value = (exact[1], int(exact[2])) if exact else (missing[1], None)
        # Graphify uses one-based data rows for KG-B. Excel row 1 is the header.
        row_number = int(location[1]) + 1
        counts.append((row_number, nobel_row(name, value, row_number, source[0]["source_url"])))
    return [record for _, record in sorted(counts, key=lambda pair: pair[0])]


def graph_population(root):
    origin, neighbors = read_neighborhood(
        pinned(root, A_GRAPH), lambda n: n.get("record_type") == "source" and n.get("data_kind") == "population")
    require(origin.get("source_url") == POPULATION_URL, "missing KG-A Population provenance")
    origin_location = re.match(r"Sources!(\d+)\b", origin["source_location"])
    require(origin_location, "unrecognized KG-A source row")
    population = []
    for node in neighbors:
        if node.get("record_type") != "population":
            continue
        location = re.match(r"Population!(\d+)\b", node["source_location"])
        require(location, "unrecognized KG-A Population location")
        population.append(population_row(node["country"], node["reference_date"], node["value"], int(location[1]),
                                         origin["source_url"], origin["retrieved"], int(origin_location[1])))
    return population


class VerifiedCounts:
    def __init__(self, counts):
        self.counts_ = counts

    def counts(self, question, request_id, log):
        return {"protocol_version": VERSION, "request_id": request_id, "status": "ok",
                "synthetic": False, "methodology": METHOD, "records": self.counts_}


def _calculate(counts, population, *, include_territories=False):
    unique_records(counts, lambda record: record["entity"], PINNED_COUNTS)
    indexed = dict(unique_records(population, lambda item: item[0], PINNED_POPULATION))
    scopes = frozenset({"country", "territory"} if include_territories else {"country"})
    reviewed = {row["entity"]: ReviewedScope(row["scope"], REVIEW_SOURCE) for row in counts
                if row["scope"] in scopes and row["entity"] in indexed}

    def populations(request):
        # A deterministic projection for the two independently extracted data paths.
        # The externally invoked Agent A has a separate production transport contract.
        results = [
            {"requested_country": name, "canonical_country": name if name in indexed else None,
             "entity_scope": "unknown" if name in indexed else None, "status": "ok" if name in indexed else "not_found",
             "facts": {"population": indexed[name]} if name in indexed else {}}
            for name in request["countries"]
        ]
        return {"request_id": request["request_id"], "results": results}

    def validate_projection(reply, request):
        require(reply["request_id"] == request["request_id"], "uncorrelated population projection")
        return reply

    output = coordinate(QUESTION, VerifiedCounts(counts), populations, validate_projection,
                        RankingPolicy(scopes, allow_policy_allocated_affiliations=True, reviewed_scopes=reviewed))
    require(output["status"] in {"ok", "partial"}, "coordinator rejected verified project data")
    output.pop("request_id")
    output["source_coverage"] = {"nobel_rows": len(counts), "population_rows": len(indexed)}
    output["eligibility"] = "countries_and_matching_territories" if include_territories else "countries_only"
    reasons = {
        "Russia/USSR": "Historical mixed entity; no compatible population denominator",
        "Yugoslavia": "Historical entity; no compatible population denominator",
        "Tibet": "Territory with no separate KG-A population record",
        "Faroe Islands": "Separate territory; excluded from the countries-only primary ranking",
        "Hong Kong": "Separate territory; excluded from the countries-only primary ranking",
        "Taiwan": "The original source provides a range (1–6), not an exact laureate count",
    }
    for item in output["excluded"] + output["unmatched"]:
        name = item["entity"]
        if name in reasons:
            item["detail"] = reasons[name]
    return output


def direct_research(root, *, include_territories=False):
    """Run the exact research join, reading only the two workbooks."""
    return _calculate(*direct_inputs(Path(root)), include_territories=include_territories)


def graph_research(root, *, include_territories=False):
    """Run the exact research join using actual Graphify traversal of both graphs."""
    root = Path(root)
    return _calculate(graph_nobel_counts(root), graph_population(root), include_territories=include_territories)


def raw_shortlist(counts, primary, limit=25):
    """Lecture Step 15: choose exactly 25 raw-count names before eligibility."""
    require(type(limit) is int and 1 <= limit <= PINNED_COUNTS, "invalid shortlist limit")
    raw = sorted((record for record in counts if record["laureate_count"] is not None),
                 key=lambda record: (-record["laureate_count"], record["entity"].casefold()))[:limit]
    name_set = {record["entity"] for record in raw}
    ranking = []
    rank = 0
    last_rate = None
    for row in primary["ranking"]:
        if row["entity"] not in name_set:
            continue
        rate = Fraction(row["laureate_count"], row["population"])
        if rate != last_rate:
            rank = len(ranking) + 1
            last_rate = rate
        ranking.append({**row, "rank": rank})
    return {
        "method": "Top raw counts before geographic and population exclusions; alphabetical tie break at shortlist cutoff",
        "input_limit": limit, "raw_candidates": raw, "ranking": ranking,
        "excluded": [record for record in primary["excluded"] if record["entity"] in name_set],
        "unmatched": [record for record in primary["unmatched"] if record["entity"] in name_set],
    }


def local_integrated(root, *, agent_a_mode="deterministic", batch_size=None):
    """Full one-shot protocol join. Codex mode is explicit to bound live LLM work."""
    root = Path(root).resolve()
    require(agent_a_mode in {"deterministic", "codex"}, "unsupported Agent A mode")
    exchanges = []
    request_id = uuid4().hex
    kg_b = ArtifactKG_B(
        root, root / "kg-b" / "DATA_VALIDATION.md",
        OneShot((sys.executable, "-B", str(Path(__file__).resolve()), "nobel-adapter", "--root", str(root)), root, 120),
    )
    observed = kg_b.counts(QUESTION, request_id, exchanges)
    if observed["status"] == "kg_b_unavailable":
        return observed
    pinned(root, A_GRAPH)
    method, records = validate_nobel_result(observed, request_id, False)
    require(method == METHOD, "unapproved counting methodology")
    unique_records(records, lambda record: record["entity"], PINNED_COUNTS)
    reviewed = {row["entity"]: ReviewedScope("country", REVIEW_SOURCE) for row in records
                if row["scope"] == "country"}
    agent_a = OneShot(
        (sys.executable, "-B", str(root / "kg-a" / "agent-a" / "agent.py"), "--mode", agent_a_mode),
        root, 180,
    )
    protocol = load_country_protocol(root)
    result = coordinate(
        QUESTION, VerifiedCounts(records), lambda request: agent_a.request(request, exchanges),
        protocol.validate_response, RankingPolicy(allow_policy_allocated_affiliations=True,
                                                 reviewed_scopes=reviewed),
        log=exchanges, country_name_validator=protocol.is_country_name,
        batch_size=(8 if agent_a_mode == "deterministic" else 2) if batch_size is None else batch_size,
    )
    return {**result, "agent_a_mode": agent_a_mode, "exchange_log": exchanges}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("condition", choices=("direct", "graph", "compare", "nobel-adapter", "integrated", "shortlist"))
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--include-territories", action="store_true")
    parser.add_argument("--agent-a-mode", choices=("deterministic", "codex"), default="deterministic")
    parser.add_argument("--batch-size", type=int)
    args = parser.parse_args()
    if args.condition == "nobel-adapter":
        request = strict_json(sys.stdin.read(10001))
        require(isinstance(request, dict) and set(request) == {"protocol_version", "request_id", "operation", "question"}
                and request["protocol_version"] == VERSION and request["operation"] == "nobel_counts"
                and is_request_id(request["request_id"]) and isinstance(request["question"], str)
                and 0 < len(request["question"]) <= 1000 and request["question"].isprintable(),
                "unsupported Nobel request")
        counts = unique_records(graph_nobel_counts(args.root), lambda record: record["entity"], PINNED_COUNTS)
        result = VerifiedCounts(counts).counts(request["question"], request["request_id"], [])
    elif args.condition == "integrated":
        require(not args.include_territories, "use compare for territory sensitivity")
        result = local_integrated(args.root, agent_a_mode=args.agent_a_mode, batch_size=args.batch_size)
    elif args.condition == "shortlist":
        require(not args.include_territories, "shortlist uses the primary country policy")
        counts, population = direct_inputs(args.root)
        graph_counts, graph_pop = graph_nobel_counts(args.root), graph_population(args.root)
        direct = raw_shortlist(counts, _calculate(counts, population))
        graph = raw_shortlist(graph_counts, _calculate(graph_counts, graph_pop))
        require(direct == graph, "workbook and graph shortlist differ")
        result = {"comparison": "exact_match", "result": direct}
    elif args.condition == "compare":
        direct = direct_research(args.root, include_territories=args.include_territories)
        graph = graph_research(args.root, include_territories=args.include_territories)
        require(direct == graph, "workbook and graph ranking differ")
        result = {"comparison": "exact_match", "result": direct}
    else:
        calculation = direct_research if args.condition == "direct" else graph_research
        result = calculation(args.root, include_territories=args.include_territories)
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError, TransportError, subprocess.SubprocessError):
        sys.exit("Research input, provenance or traversal did not validate.")
