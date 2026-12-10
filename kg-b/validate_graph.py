"""Compare KG-B (graphify-out/graph.json) with nobel.xlsx, read separately.

Run from kg-b/:  uv run --with openpyxl --with networkx python validate_graph.py
"""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import networkx as nx
import openpyxl

HERE = Path(__file__).parent
g = json.loads((HERE / "graphify-out/graph.json").read_text(encoding="utf-8"))
links = g.get("links") or g.get("edges")
nodes = {n["id"]: n for n in g["nodes"]}
G = nx.Graph()
G.add_nodes_from(nodes)
G.add_edges_from((e["source"], e["target"]) for e in links)


def kind(nid):
    m = re.search(r"nobel_622da880_([a-z]+)_", nid)
    return m.group(1) if m else "other"


print(f"nodes={len(nodes)} edges={len(links)} communities={len({n.get('community') for n in g['nodes']})}"
      f" components={nx.number_connected_components(G)} isolates={nx.number_of_isolates(G)}")
print("node kinds:", dict(Counter(kind(i) for i in nodes)))
print("file_type:", dict(Counter(n.get("file_type") for n in nodes.values())))
print("relations:", dict(Counter(e.get("relation") for e in links)))
print("confidence:", dict(Counter(e.get("confidence") for e in links)))
print("top degree:", [(nodes[n]["label"], d) for n, d in sorted(G.degree, key=lambda x: -x[1])[:8]])

wb = openpyxl.load_workbook(HERE / "nobel.xlsx", read_only=True)
by_country = {c: n for c, n in wb["ByCountry"].iter_rows(min_row=2, values_only=True)}
graph_counts = {}
for nid, n in nodes.items():
    if kind(nid) == "bycountry":
        m = re.match(r"(.+?): (\d+) Nobel laureates", n["label"])
        name = m.group(1) if m else n["label"].split(":")[0]
        graph_counts[name] = int(m.group(1 + 1)) if m else None
mism = {c: (by_country.get(c), graph_counts.get(c)) for c in set(by_country) | set(graph_counts)
        if by_country.get(c) != graph_counts.get(c)}
print(f"ByCountry: workbook {len(by_country)} vs graph {len(graph_counts)} value nodes; mismatches: {mism}")

pairs_wb = {(n, y, c, k) for n, y, c, k in wb["Laureates"].iter_rows(min_row=2, values_only=True)}
awards_wb = {(n, y, c) for n, y, c, _ in pairs_wb}
award_label = {}
for nid, n in nodes.items():
    if kind(nid) == "award":
        m = re.match(r"(.+) — (.+) (\d{4})$", n["label"])
        award_label[nid] = (m.group(1), int(m.group(3)), m.group(2))
country_of = {i: n["label"] for i, n in nodes.items() if kind(i) == "country"}
pairs_g = set()
for aid, (name, year, cat) in award_label.items():
    cs = [country_of[x] for x in G[aid] if x in country_of]
    pairs_g |= {(name, year, cat, c) for c in cs} or {(name, year, cat, None)}
print(f"awards: workbook {len(awards_wb)} vs graph {len(award_label)}; missing in graph:"
      f" {sorted(awards_wb - set(award_label.values()))[:5]}; extra: {sorted(set(award_label.values()) - awards_wb)[:5]}")
print(f"laureate-country rows: workbook {len(pairs_wb)} vs graph {len(pairs_g)}; "
      f"diff wb-g={sorted(pairs_wb - pairs_g, key=str)[:5]} g-wb={sorted(pairs_g - pairs_wb, key=str)[:5]}")
multi = [a for a in award_label if sum(1 for x in G[a] if x in country_of) > 1]
print(f"multi-country awards in graph: {len(multi)}")
years = Counter(y for _, y, _ in award_label.values())
print("years covered:", min(years), "-", max(years), "count", len(years))
print("categories:", dict(Counter(c for *_, c in award_label.values())))
src = [n for i, n in nodes.items() if kind(i) == "source"]
print("source nodes with URL:", sum(1 for n in src if n.get("source_url")), "of", len(src))
per_country = defaultdict(set)
for name, year, cat, c in pairs_g:
    per_country[c].add((name, year, cat))
print("2000+ awards per country (graph): Israel", len(per_country["Israel"]),
      "United States", len(per_country["United States"]), "Canada", len(per_country["Canada"]))
