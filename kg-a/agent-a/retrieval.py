"""Retrieve KG-A fields through Graphify and validate its traversal against KG-A edges."""

from collections import defaultdict
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from protocol import FIELDS, UNITS, envelope, normalize

GRAPH = Path(__file__).resolve().parents[1] / "graphify-out" / "graph.json"
GRAPH_REFERENCE = "kg-a/graphify-out/graph.json"
FIELD_NODES = {
    "population": ("population", "Population"),
    "population_reference_date": ("population", "Population"),
    "area_km2": ("area", "Area"),
    "continent": ("continent", "Info"),
    "capital": ("capital", "Info"),
}
ALIASES = {
    "congo": ("Democratic Republic of the Congo", "Republic of the Congo"),
    "usa": ("United States",), "u.s.a.": ("United States",),
    "united states of america": ("United States",),
    "dr congo": ("Democratic Republic of the Congo",),
    "congo-kinshasa": ("Democratic Republic of the Congo",),
    "congo-brazzaville": ("Republic of the Congo",),
}
# The graph mixes entity types without a sovereignty field. These narrow overrides
# are metadata, never inputs to identity normalization or fact retrieval.
SCOPE_OVERRIDES = {
    "India": "country", "Canada": "country", "Vatican City": "country",
    "Israel": "country", "United States": "country", "France": "country",
    "Norway": "country", "Democratic Republic of the Congo": "country",
    "Republic of the Congo": "country", "Greenland": "territory",
    "Puerto Rico": "territory", "American Samoa": "territory", "Guam": "territory",
    "Bouvet Island": "territory", "France (metropolitan)": "overlapping",
    "Norway (mainland)": "overlapping", "Antarctica": "geographic",
}
LOCATION = re.compile(r"([A-Za-z]+)!(\d+)(?: .*)?\Z")
SEED_ID = re.compile(r"graphify_[\w]+\Z")
GRAPHIFY_TIMEOUT_SECONDS = 15


def empty_fact(field):
    return {"value": None, "unit": UNITS.get(field), "reference_date": None, "source": None}


class GraphifyRetriever:
    def __init__(self, graph):
        self.graph = graph
        with graph.open(encoding="utf-8") as handle:
            export = json.load(handle)
        self.nodes = {node["id"]: node for node in export["nodes"]}
        if len(self.nodes) != len(export["nodes"]):
            raise ValueError("duplicate graph node IDs")
        self.countries = defaultdict(list)
        self.edges = defaultdict(list)
        for node in self.nodes.values():
            if node["record_type"] == "entity":
                self.countries[normalize(node["canonical_name"])].append(node)
        for edge in export["links"]:
            if edge["confidence"] != "EXTRACTED":
                continue
            for key, other in (("source", "target"), ("target", "source")):
                self.edges[(edge[key], edge["relation"])].append(self.nodes[edge[other]])

    def resolve(self, requested):
        name = normalize(requested)
        if name in ALIASES:
            return sorted((node for alias in ALIASES[name] for node in self.countries[normalize(alias)]),
                          key=lambda node: node["canonical_name"])
        return self.countries.get(name, [])

    def _query(self, entity):
        seed = entity["id"]
        if not SEED_ID.fullmatch(seed):
            raise ValueError("invalid Graphify seed")
        executable = shutil.which("graphify")
        if executable is None:
            raise OSError("Graphify CLI unavailable")
        result = subprocess.run(
            [executable, "query", "country facts", "--seed", seed, "--depth", "1",
             "--budget", "2000", "--graph", str(self.graph)],
            cwd=self.graph.parent.parent, shell=False, stdin=subprocess.DEVNULL,
            capture_output=True, encoding="utf-8", errors="strict",
            timeout=GRAPHIFY_TIMEOUT_SECONDS, env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        if result.returncode != 0:
            raise OSError("Graphify query failed")
        traversed = {line.partition(" [src=")[0][5:] for line in result.stdout.splitlines()
                     if line.startswith("NODE ") and " [src=" in line}
        if entity["label"] not in traversed:
            raise ValueError("Graphify did not return the requested entity")
        return traversed

    def _provenance(self, node, sheet):
        location = LOCATION.fullmatch(node["source_location"])
        if not location or location[1] != sheet or node["source_file"] != "countries.xlsx":
            raise ValueError("invalid graph workbook location")
        source_nodes = [
            source for source in self.edges[(node["id"], "references")]
            if source["record_type"] == "source"
            and source["data_kind"] == node["record_type"]
        ]
        if len(source_nodes) != 1:
            raise ValueError("unverified graph source")
        source = source_nodes[0]
        source_location = LOCATION.fullmatch(source["source_location"])
        if not source_location or source_location[1] != "Sources":
            raise ValueError("invalid graph source location")
        return {"graph": GRAPH_REFERENCE, "workbook": "countries.xlsx", "sheet": sheet,
                "row": int(location[2]), "source_url": source["url"],
                "source_row": int(source_location[2]), "retrieved": source["retrieved"]}

    def _facts(self, entity, requested_fields, returned):
        canonical = entity["canonical_name"]
        neighbors = defaultdict(list)
        for node in self.edges[(entity["id"], "shares_data_with")]:
            if node.get("country") == canonical:
                neighbors[node["record_type"]].append(node)
        facts, provenance, warnings = {}, [], []
        for field in requested_fields:
            facts[field] = empty_fact(field)
            if field not in FIELDS:
                warnings.append(f"unsupported_field:{field}")
                continue
            node_kind, sheet = FIELD_NODES[field]
            options = neighbors[node_kind]
            if not options:
                warnings.append(f"missing_field:{field}")
                continue
            if len(options) != 1 or options[0]["label"] not in returned:
                raise ValueError("ambiguous or incomplete Graphify evidence")
            node = options[0]
            source = self._provenance(node, sheet)
            date = node.get("reference_date")
            value = date if field == "population_reference_date" else node.get("value")
            if value is None:
                warnings.append(f"missing_field:{field}")
                continue
            facts[field] = {"value": value, "unit": UNITS[field], "reference_date": date,
                            "source": source}
            if source not in provenance:
                provenance.append(source)
        return facts, provenance, warnings

    def lookup(self, request_id, requested, fields):
        options = self.resolve(requested)
        absent = {field: empty_fact(field) for field in fields}
        if not options:
            return envelope(request_id, "not_found", requested_country=requested, facts=absent,
                            warnings=["no_exact_country_or_approved_alias"])
        if len(options) != 1:
            return envelope(request_id, "ambiguous", requested_country=requested, facts=absent,
                            candidates=sorted(node["canonical_name"] for node in options),
                            warnings=["specify_canonical_country"])
        entity = options[0]
        canonical = entity["canonical_name"]
        try:
            returned = self._query(entity)
            facts, provenance, warnings = self._facts(entity, fields, returned)
        except (ValueError, OSError, subprocess.TimeoutExpired):
            return envelope(request_id, "error", requested_country=requested, facts=absent,
                            warnings=["graphify_retrieval_failed"])
        status = "partial" if warnings else "ok"
        scope = SCOPE_OVERRIDES.get(canonical, "unknown")
        if scope == "unknown":
            warnings.append("entity_scope_not_verified")
        return envelope(request_id, status, requested_country=requested, canonical_country=canonical,
                        entity_scope=scope, facts=facts, provenance=provenance, warnings=warnings)


def retrieve(request):
    request_id = request["request_id"]
    if request["operation"] == "ping":
        return envelope(request_id, "ok", operation="pong")
    try:
        with tempfile.TemporaryDirectory(prefix="hw4-kg-a-query-") as temp:
            graph = Path(temp) / "graphify-out" / "graph.json"
            graph.parent.mkdir()
            shutil.copyfile(GRAPH, graph)
            retriever = GraphifyRetriever(graph)
            if "country" in request:
                return retriever.lookup(request_id, request["country"], request["fields"])
            results = [retriever.lookup(request_id, name, request["fields"]) for name in request["countries"]]
        statuses = {result["status"] for result in results}
        status = next(iter(statuses)) if len(statuses) == 1 and "ambiguous" not in statuses else "partial"
        return {**envelope(request_id, status), "results": results}
    except (OSError, KeyError, TypeError, ValueError):
        return envelope(request_id, "error", warnings=["graph_artifact_unavailable_or_invalid"])
