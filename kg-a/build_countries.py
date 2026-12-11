"""Download Wikipedia tables and build the lecturer's four-sheet workbook.

From the repository root:
    uv run --with pandas --with lxml --with openpyxl --with requests python kg-a/build_countries.py
"""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from lxml import etree, html
from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
import pandas as pd
import requests


BASE = "https://en.wikipedia.org/wiki/"
PAGES = {
    "population": "List_of_countries_and_dependencies_by_population",
    "area": "List_of_countries_and_dependencies_by_area",
    "continents": "List_of_sovereign_states_and_dependent_territories_by_continent",
    "capitals": "List_of_national_capitals",
}
SCHEMA = {
    "Population": ("tblPopulation", ("Country", "Population", "Date"), (54, 20, 24)),
    "Area": ("tblArea", ("Country", "Area_km2"), (54, 20)),
    "Info": ("tblInfo", ("Country", "Continent", "Capital"), (54, 36, 88)),
    "Sources": ("tblSources", ("Sheet", "URL", "Retrieved"), (18, 106, 17)),
}
ALIASES = {
    "Bahamas, The": "Bahamas",
    "The Bahamas": "Bahamas",
    "Cape Verde": "Cabo Verde",
    "Czechia": "Czech Republic",
    "Côte d’Ivoire": "Ivory Coast",
    "Côte d'Ivoire": "Ivory Coast",
    "Congo, Democratic Republic of the": "Democratic Republic of the Congo",
    "Congo, Republic of the": "Republic of the Congo",
    "Ivory Coast (Côte d'Ivoire)": "Ivory Coast",
    "Democratic Republic of Congo": "Democratic Republic of the Congo",
    "East Timor": "Timor-Leste",
    "Falklands": "Falkland Islands",
    "Gambia, The": "Gambia",
    "Guernsey, Bailiwick of": "Guernsey",
    "Korea, North": "North Korea",
    "Korea, South": "South Korea",
    "The Gambia": "Gambia",
    "Macao": "Macau",
    "Republic of Congo": "Republic of the Congo",
    "Türkiye": "Turkey",
    "United States of America": "United States",
    "United States Virgin Islands": "U.S. Virgin Islands",
    "US Virgin Islands": "U.S. Virgin Islands",
    "Vatican City (Holy See)": "Vatican City",
    "Åland Islands": "Åland",
}
LINK_NAMES = {"Democratic Republic of the Congo", "Republic of the Congo"}
AFFILIATION = re.compile(
    r" \((?:Argentina|Australia|Chile|China|Denmark|Finland|France|Netherlands|"
    r"New Zealand|Norway|UK|US|Unclaimed|disputed)\)$"
)
CONTINENTS = {
    "Africa", "Antarctica", "Asia", "Europe", "North America", "Oceania", "South America"
}
EMPTY = {"", "–", "—", "-", "N/A", "None", "No capital"}
NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"


def fetch(slug):
    response = requests.get(
        BASE + slug,
        headers={"User-Agent": "HW4-LIATLVNT/1.0 (educational data; https://github.com/liatkaf/HW4)"},
        timeout=45,
    )
    response.raise_for_status()
    retrieved = datetime.now(timezone.utc).date()
    root = html.fromstring(response.content)
    for citation in root.xpath("//sup[contains(@class, 'reference')]"):
        citation.drop_tree()
    return root, response.url, retrieved


def clean(value):
    return " ".join(str(value).split())


def cell(node):
    return clean(node.text_content())


def country(value):
    name = AFFILIATION.sub("", clean(value))
    return ALIASES.get(name, name)


def tables(root, columns):
    matches = []
    for table in root.xpath("//table[contains(concat(' ', normalize-space(@class), ' '), ' wikitable ')]"):
        rows = [row.xpath("./th|./td") for row in table.xpath("./tr|./tbody/tr")]
        if rows and tuple(map(cell, rows[0][:len(columns)])) == columns:
            matches.append((table, [row for row in rows[1:] if row]))
    if not matches:
        raise ValueError(f"No Wikipedia table starts with {columns}")
    return matches


def single_table(root, columns):
    [(table, rows)] = tables(root, columns)
    return table, rows


def number(text, *, area=False):
    if text in EMPTY:
        return None
    pattern = rf"({NUMBER})(?: \({NUMBER}\))?" if area else r"([0-9,]+)"
    match = re.fullmatch(pattern, text)
    if not match:
        raise ValueError(f"Unexpected {'area' if area else 'population'}: {text!r}")
    token = match[1].replace(",", "")
    return float(token) if "." in token else int(token)


def add_unique(records, name, values):
    if not name or name in records:
        raise ValueError(f"Missing or repeated country after normalization: {name!r}")
    records[name] = values


def parse_metrics(pop_root, area_root):
    population, area = {}, {}
    _, pop_rows = single_table(pop_root, ("Location", "Population", "% ofworld", "Date"))
    for location, count, _, date, *_ in pop_rows:
        name = country(cell(location))
        if name != "World":
            text = cell(date)
            add_unique(population, name, (number(cell(count)), None if text in EMPTY else text))
    _, area_rows = single_table(area_root, ("", "Country / dependency", "Totalin km2 (mi2)"))
    for _, location, total, *_ in area_rows:
        name = country(cell(location))
        if name != "Earth":
            add_unique(area, name, (number(cell(total), area=True),))
    return population, area


def parse_info(continent_root, capital_root):
    continents, capitals = defaultdict(set), defaultdict(list)
    for table, rows in tables(continent_root, ("Common and formal names",)):
        heading = table.xpath("preceding::h2[1]/@id")
        [region] = heading
        region = region.replace("_", " ")
        if region not in CONTINENTS:
            raise ValueError(f"Unrecognized continent: {region}")
        for location, *_ in rows:
            text = cell(location)
            links = location.xpath(".//a/@title")
            if links and not text.startswith(("↓", "↑")) and "→" not in text:
                name = country(text.split(" – ", 1)[0])
                if name == "Congo" and links[0] in LINK_NAMES:
                    name = links[0]
                continents[name].add(region)

    table, _ = single_table(capital_root, ("City/Town", "Country/Territory", "Continent", "Notes"))
    for location in table.xpath(".//td[.//a[@title]]"):
        links = location.xpath(".//a/@title")
        if cell(location) == "Congo" and len(links) == 1 and links[0] in LINK_NAMES:
            for child in list(location):
                location.remove(child)
            location.text = links[0]
    [frame] = pd.read_html(StringIO(etree.tostring(table, encoding="unicode")), keep_default_na=False)
    for city, location, region, _ in frame.itertuples(index=False, name=None):
        name, city = country(location), clean(city)
        for label in re.split(r"\s*[,;/]\s*|\s+and\s+", clean(region)):
            if label in CONTINENTS:
                continents[name].add(label)
        if city not in EMPTY and city.casefold() != "none" and not re.search(r"\bformer capital\b", city, re.I):
            if city not in capitals[name]:
                capitals[name].append(city)
    return continents, capitals


def format_workbook(rows_by_sheet, output):
    workbook = Workbook()
    workbook.remove(workbook.active)
    for name, (table_name, headers, widths) in SCHEMA.items():
        sheet = workbook.create_sheet(name)
        sheet.append(headers)
        for row in rows_by_sheet[name]:
            sheet.append(row)
        table = Table(displayName=table_name, ref=sheet.dimensions)
        table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
        sheet.add_table(table)
        sheet.freeze_panes = "B2"
        for index, width in enumerate(widths, start=1):
            sheet.column_dimensions[get_column_letter(index)].width = width
        if name == "Sources":
            for url, retrieved in sheet.iter_rows(min_row=2, min_col=2, max_col=3):
                url.hyperlink = url.value
                url.style = "Hyperlink"
                retrieved.number_format = "yyyy-mm-dd"
        if name in {"Population", "Area"}:
            for (numeric,) in sheet.iter_rows(min_row=2, min_col=2, max_col=2):
                numeric.number_format = "#,##0.00" if isinstance(numeric.value, float) else "#,##0"
    workbook.save(output)


def validate(output, expected):
    with output.open("rb") as stream:
        workbook = load_workbook(stream)
    try:
        if workbook.sheetnames != list(SCHEMA):
            raise ValueError(f"Unexpected worksheet names: {workbook.sheetnames}")
        for name, (table_name, headers, _) in SCHEMA.items():
            sheet = workbook[name]
            header, *rows = sheet.values
            wanted = expected[name]
            if name == "Sources":
                rows = [(sheet_name, url, retrieved.date()) for sheet_name, url, retrieved in rows]
            if header != headers or list(sheet.tables) != [table_name]:
                raise ValueError(f"Wrong headers or Excel table in {name}")
            if sheet.tables[table_name].ref != sheet.dimensions or rows != wanted:
                raise ValueError(f"Saved {name} values or table range differ from extracted data")
            if name != "Sources" and len(rows) <= 150:
                raise ValueError(f"Too few rows in {name}: {len(rows)}")
            for row in rows:
                if any(isinstance(value, str) and value.startswith("=") for value in row):
                    raise ValueError(f"Unexpected formula in {name}")
            if name in {"Population", "Area"}:
                for (_, value, *_) in rows:
                    valid_types = (int,) if name == "Population" else (int, float)
                    if value is not None and (type(value) not in valid_types or value < 0):
                        raise ValueError(f"Invalid number in {name}: {value!r}")
        names = {name for name, *_ in expected["Info"]}
        if len(names) != len(expected["Info"]):
            raise ValueError("Duplicate canonical country names")
        for sheet in ("Population", "Area"):
            names_in_sheet = [name for name, *_ in expected[sheet]]
            if len(set(names_in_sheet)) != len(names_in_sheet) or not set(names_in_sheet) <= names:
                raise ValueError(f"Invalid canonical names in {sheet}")
    finally:
        workbook.close()


def main():
    with ThreadPoolExecutor(max_workers=len(PAGES)) as pool:
        pages = dict(zip(PAGES, pool.map(fetch, PAGES.values())))
    population, area = parse_metrics(pages["population"][0], pages["area"][0])
    continents, capitals = parse_info(pages["continents"][0], pages["capitals"][0])
    names = sorted(population.keys() | area.keys() | continents.keys() | capitals.keys(), key=str.casefold)
    rows = {
        "Population": [(name, *population[name]) for name in names if name in population],
        "Area": [(name, *area[name]) for name in names if name in area],
        "Info": [(name, " / ".join(sorted(continents[name])) or None,
                  " | ".join(capitals[name]) or None) for name in names],
        "Sources": [(sheet, *pages[key][1:]) for sheet, key in (
            ("Population", "population"), ("Area", "area"), ("Info", "continents"), ("Info", "capitals")
        )],
    }
    output = Path(__file__).with_name("countries.xlsx")
    with NamedTemporaryFile(dir=output.parent, suffix=".tmp", delete=False) as handle:
        temporary = Path(handle.name)
    try:
        format_workbook(rows, temporary)
        validate(temporary, rows)
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)

    for name, data in rows.items():
        print(f"{name}: {len(data)} data rows")
        if name != "Sources":
            print("  Blank cells:", dict(Counter(
                SCHEMA[name][1][index] for row in data for index, value in enumerate(row) if value is None
            )))
    for sheet, url, date in rows["Sources"]:
        print(f"{sheet}: {date.isoformat()} {url}")
    print(f"Validated {output.name}")


if __name__ == "__main__":
    main()
