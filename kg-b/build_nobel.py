"""Build kg-b/nobel.xlsx from pinned English Wikipedia revisions.

Run from the repository root:
    uv run --with pandas --with lxml --with openpyxl --with requests python kg-b/build_nobel.py
Add --latest to use the current page revisions instead of the pinned ones.
"""
import re
import sys
from urllib.parse import unquote
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests
from lxml import html
from openpyxl import Workbook
from openpyxl.worksheet.table import Table, TableStyleInfo

UA = {"User-Agent": "HW4-LIATLVNT-course-project/1.0 "
      "(Bar-Ilan University GenAI course; educational data retrieval)"}
WIKI = "https://en.wikipedia.org"
PAGES = {  # title -> revision pinned on 2026-12-09
    "List_of_Nobel_laureates_by_country": 1387815793,
    "List_of_Nobel_laureates": 1388750816,
}
FIRST_YEAR = 2000
CATEGORIES = ["Physics", "Chemistry", "Physiology or Medicine", "Literature",
              "Peace", "Economic Sciences"]
CAT_ALIAS = {"Economics": "Economic Sciences", "Medicine": "Physiology or Medicine"}
# Unambiguous naming variations -> exact name in tblInfo[Country] of kg-a/countries.xlsx.
# Historical states and ambiguous labels are intentionally NOT mapped.
COUNTRY_ALIAS = {
    "Czechia": "Czech Republic",
    "East Timor": "Timor-Leste",
    "Myanmar (Burma)": "Myanmar",
    "Congo, Democratic Republic": "Democratic Republic of the Congo",
    "China, People's Republic of": "China",
    "Russia/ USSR": "Russia/USSR",              # same source entity, spacing only
    "Russia and Soviet Union": "Russia/USSR",   # section label of that entity
}
OUT = Path(__file__).with_name("nobel.xlsx")


def clean(text):
    text = re.sub(r"\[[^\]]*\]", "", text)  # footnote markers
    return re.sub(r"\s+", " ", text).strip()


def country(label):
    label = clean(label)
    return COUNTRY_ALIAS.get(label, label)


def fetch(title, latest):
    rev = PAGES[title]
    if latest:
        q = requests.get(f"{WIKI}/w/api.php", headers=UA, timeout=60, params={
            "action": "query", "prop": "revisions", "titles": title,
            "rvprop": "ids", "format": "json", "formatversion": 2}).json()
        rev = q["query"]["pages"][0]["revisions"][0]["revid"]
    r = requests.get(f"{WIKI}/w/rest.php/v1/revision/{rev}/html", headers=UA, timeout=120)
    r.raise_for_status()
    retrieved = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    url = f"{WIKI}/w/index.php?title={title}&oldid={rev}"
    return html.fromstring(r.content), url, retrieved


def link_key(el):
    """Wikipedia article key of the first link in (or at) el."""
    a = el if el.tag == "a" else (el.xpath(".//a[@href]") or [None])[0]
    href = a.get("href", "") if a is not None else ""
    return href.split("/wiki/")[-1] if "/wiki/" in href else href.removeprefix("./")


def canonical(keys):
    """Resolve Wikipedia redirects so both pages name a laureate by one article."""
    keys = sorted({k for k in keys if k})
    out = {}
    for i in range(0, len(keys), 50):
        batch = {unquote(k).replace("_", " "): k for k in keys[i:i + 50]}
        q = requests.post(f"{WIKI}/w/api.php", headers=UA, timeout=60, data={
            "action": "query", "titles": "|".join(batch), "redirects": 1,
            "format": "json", "formatversion": 2}).json()["query"]
        step = {}
        for kind in ("normalized", "redirects"):
            for m in q.get(kind, []):
                step[m["from"]] = m["to"]
        for title, key in batch.items():
            while title in step:
                title = step[title]
            out[key] = title
    return out


def parse_by_country(doc):
    """Summary table rows and per-country listings."""
    summary, listings = [], []
    table = doc.xpath("//table[contains(@class,'wikitable')]")[0]
    for tr in table.xpath(".//tr[td]"):
        cells = [clean(c.text_content()) for c in tr.xpath("./th|./td")]
        m = re.fullmatch(r"(\d+)(?: \((\d+)\))?", cells[1])
        summary.append((country(cells[0]), int(m.group(1)) if m else None, cells[1]))
    for sec in doc.xpath("//section"):
        head = sec.xpath("./h2|./h3|./div[contains(@class,'mw-heading')]/*[self::h2 or self::h3]")
        if not head:
            continue
        label = clean(head[0].text_content())
        for li in sec.xpath("./ol/li"):
            text = clean(li.text_content())
            hits = re.findall(r"(Physics|Chemistry|Physiology or Medicine|Medicine|"
                              r"Literature|Peace|Economics), ?((?:\d{4}(?:,| and)? ?)+)", text)
            if not hits:
                listings.append((label, text, None, None, None, False))
                continue
            birth_only = bool(re.match(r"[^,]*\*", text))
            for cat, years in hits:
                for y in re.findall(r"\d{4}", years):
                    listings.append((label, text, link_key(li), CAT_ALIAS.get(cat, cat),
                                     int(y), birth_only))
    return summary, listings


def parse_list(doc):
    """(year, category, name, link key) for every recipient in the main table."""
    rows = []
    table = doc.xpath("//table[contains(@class,'wikitable')]")[0]
    for tr in table.xpath(".//tr[th[@scope='row']]"):
        year = int(re.match(r"\d{4}", clean(tr.xpath("./th")[0].text_content())).group())
        cells = [td for td in tr.xpath("./td") for _ in range(int(td.get("colspan", 1)))]
        for cat, td in zip(CATEGORIES, cells):
            for junk in td.xpath(".//sup|.//style|.//link"):
                junk.drop_tree()
            links = {clean(a.text_content()): a for a in td.xpath(".//a[@href]")}
            for part in clean(td.text_content()).split(";"):
                name = re.sub(r"\s*\(\d\)$", "", part.strip())
                if name and name not in {"—", "-", "None"} and not re.match(
                        r"(cancelled|not awarded)", name, re.I):
                    a = links.get(name)
                    rows.append((year, cat, name, link_key(a) if a is not None else ""))
    return rows


def add_sheet(wb, title, table, header, rows):
    ws = wb.create_sheet(title)
    ws.append(header)
    for r in rows:
        ws.append(list(r))
    ref = f"A1:{chr(64 + len(header))}{len(rows) + 1}"
    t = Table(displayName=table, ref=ref)
    t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws.add_table(t)
    print(f"{title}: {len(rows)} data rows")


def main():
    latest = "--latest" in sys.argv
    bc_doc, bc_url, bc_day = fetch("List_of_Nobel_laureates_by_country", latest)
    li_doc, li_url, li_day = fetch("List_of_Nobel_laureates", latest)
    summary, listings = parse_by_country(bc_doc)
    awards = parse_list(li_doc)
    last_year = max(y for y, *_ in awards)

    canon = canonical([l[2] for l in listings if l[4] and l[4] >= FIRST_YEAR]
                      + [a[3] for a in awards if a[0] >= FIRST_YEAR])
    by_key = {}
    for label, _t, key, cat, year, birth_only in listings:
        if year and year >= FIRST_YEAR and not birth_only:
            by_key.setdefault((canon.get(key, key), year, cat), []).append(country(label))
    laureates, unmatched = [], []
    for year, cat, name, key in awards:
        if year < FIRST_YEAR:
            continue
        countries = list(dict.fromkeys(by_key.get((canon.get(key, key), year, cat), [])))
        if not countries:
            unmatched.append((year, cat, name))
        for c in countries or [None]:
            laureates.append((name, year, cat, c))
    counts = Counter(cat for _y, cat, *_ in awards)

    wb = Workbook()
    wb.remove(wb.active)
    add_sheet(wb, "ByCountry", "tblByCountry", ["Country", "Laureates"],
              [(c, n) for c, n, _raw in summary])
    add_sheet(wb, "Laureates", "tblLaureates", ["Name", "Year", "Category", "Country"],
              sorted(laureates, key=lambda r: (-r[1], CATEGORIES.index(r[2]), r[0], r[3] or "")))
    add_sheet(wb, "ByCategory", "tblByCategory", ["Category", "Count"],
              [(c, counts[c]) for c in CATEGORIES])
    notes = [
        ("ByCountry", bc_url + "#Summary", bc_day),
        ("ByCountry note: all years in the source Summary table (1901 to its last update); "
         "Laureates = first number in the source cell (laureates), the bracketed prize "
         "count is not kept; a range such as Taiwan '1–6' is left empty", bc_url, bc_day),
        ("Laureates", li_url, li_day),
        ("Laureates", bc_url, bc_day),
        (f"Laureates note: years {FIRST_YEAR}–{last_year}; Name/Year/Category from the list "
         "page; Country from the by-country listings (Nobel committee countries per the "
         "source); one row per laureate-country pair, so multi-country laureates repeat; "
         "birthplace-only listings (marked *) are excluded; empty Country = no listing",
         bc_url, bc_day),
        ("ByCategory", li_url, li_day),
        (f"ByCategory note: years 1901–{last_year}; counts laureate awards in the list "
         "page (a person awarded twice counts twice; organizations included); computed "
         "from the list page, not from Laureates rows", li_url, li_day),
        ("Country names note: unambiguous variations mapped to kg-a tblInfo names "
         "(see COUNTRY_ALIAS in build_nobel.py); historical states kept as listed",
         bc_url, bc_day),
    ]
    add_sheet(wb, "Sources", "tblSources", ["Sheet", "URL", "Retrieved"], notes)
    wb.save(OUT)
    print(f"Laureates: {len(unmatched)} award rows without a country listing")
    for u in unmatched:
        print("  no country:", *u)
    bad = [l for l in listings if l[4] is None]
    print(f"Unparsed by-country items: {len(bad)}")
    for b in bad:
        print("  unparsed:", b[0], "|", b[1][:90])


if __name__ == "__main__":
    main()
