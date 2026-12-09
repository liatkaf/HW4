"""Validate kg-b/nobel.xlsx and compare its country names with kg-a countries.xlsx.

Run from the repository root (the countries workbook is read-only input):
    uv run --with lxml --with openpyxl --with requests python kg-b/validate_nobel.py <countries.xlsx>
"""
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).parent))
import build_nobel as b  # noqa: E402

NOBEL = Path(__file__).with_name("nobel.xlsx")
SCHEMA = {"ByCountry": ("tblByCountry", ["Country", "Laureates"]),
          "Laureates": ("tblLaureates", ["Name", "Year", "Category", "Country"]),
          "ByCategory": ("tblByCategory", ["Category", "Count"]),
          "Sources": ("tblSources", ["Sheet", "URL", "Retrieved"])}
# Documented classification of names without an exact tblInfo match.
CLASS = {"Russia/USSR": "Historical state (Russian Empire / Soviet Union / Russia combined in source)",
         "Yugoslavia": "Historical state",
         "Tibet": "Distinct territory (no tblInfo entry)",
         "China, Republic of": "Ambiguous affiliation (pre-1949 Republic of China vs. Taiwan)"}


def rows(ws):
    return list(ws.iter_rows(min_row=2, values_only=True))


def main(countries_path):
    ref_hash = hashlib.sha256(Path(countries_path).read_bytes()).hexdigest()
    wb = openpyxl.load_workbook(NOBEL)
    ok = True

    def check(cond, msg):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + msg)

    check(wb.sheetnames == list(SCHEMA), f"sheets = {wb.sheetnames}")
    for name, (tbl, header) in SCHEMA.items():
        ws = wb[name]
        got = [c.value for c in ws[1]]
        check(got == header, f"{name} header {got}")
        check(list(ws.tables) == [tbl] and ws.tables[tbl].ref == f"A1:{chr(64 + len(header))}{ws.max_row}",
              f"{name} table {list(ws.tables)} {ws.tables[tbl].ref if tbl in ws.tables else ''}")
        print(f"     {name}: {ws.max_row - 1} data rows")
    bc, la, cat = rows(wb["ByCountry"]), rows(wb["Laureates"]), rows(wb["ByCategory"])
    check(all(isinstance(n, int) or n is None for _, n in bc), "ByCountry.Laureates int or empty")
    print("     empty ByCountry values:", [c for c, n in bc if n is None])
    check(all(isinstance(y, int) for _, y, _, _ in la), "Laureates.Year int")
    check(all(isinstance(n, int) for _, n in cat), "ByCategory.Count int")
    years = sorted({y for _, y, _, _ in la})
    check(years == list(range(2000, years[-1] + 1)), f"Laureates years {years[0]}-{years[-1]} complete")
    multi = {k: v for k, v in Counter((n, y, c) for n, y, c, _ in la).items() if v > 1}
    print(f"     multi-country laureate awards: {len(multi)}; e.g.",
          [(k, [r[3] for r in la if r[:3] == k]) for k in list(multi)[:3]])
    print(f"     distinct laureate awards 2000+: {len({r[:3] for r in la})}; rows with empty Country:"
          f" {sum(1 for r in la if r[3] is None)}")
    names = [c for c, _ in bc]
    check("Israel" in names and "United States" in names, "Israel and United States in ByCountry")

    # Re-derive from the pinned source revisions and compare every value.
    doc, url, _ = b.fetch("List_of_Nobel_laureates_by_country", False)
    summary, _ = b.parse_by_country(doc)
    raw = {c: r for c, _, r in summary}
    check([(c, n) for c, n, _ in summary] == bc, "ByCountry equals pinned source table (all rows)")
    for c in ("Israel", "United States", "Germany"):
        print(f"     source row {c!r}: {raw[c]!r} -> workbook {dict(bc)[c]}")
    for li in doc.xpath("//section[h3[normalize-space()='Israel']]/ol/li")[:3]:
        print("     source listing (Israel):", b.clean(li.text_content()))

    info_wb = openpyxl.load_workbook(countries_path, read_only=True)
    info = {r[0] for r in info_wb["Info"].iter_rows(min_row=2, values_only=True)}
    for label, values in (("ByCountry", names), ("Laureates", [r[3] for r in la if r[3]])):
        miss = sorted(set(values) - info)
        print(f"     {label}: {len(set(values))} names, {len(miss)} without exact tblInfo match")
        for m in miss:
            print(f"       - {m}: {CLASS.get(m, 'Unresolved source discrepancy')}")
    print("     aliases applied:", b.COUNTRY_ALIAS)
    after = hashlib.sha256(Path(countries_path).read_bytes()).hexdigest()
    check(ref_hash == after, f"countries.xlsx unchanged, SHA-256 {after}")
    print("RESULT:", "ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED")


if __name__ == "__main__":
    main(sys.argv[1])
