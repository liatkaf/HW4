"""Read-only independent reference check for the pinned combined research result."""

import json
from fractions import Fraction
from pathlib import Path
import unittest

from openpyxl import load_workbook

from research import A_WORKBOOK, B_WORKBOOK, direct_research, graph_research

PROJECT = Path(__file__).resolve().parent.parent


def reference_rank(include_territories):
    with_country_population = {}
    countries = load_workbook(PROJECT / A_WORKBOOK, read_only=True, data_only=True)
    try:
        for row, (country, population, date) in enumerate(countries["Population"].values, 1):
            if row > 1:
                with_country_population[country] = (row, population, date)
    finally:
        countries.close()
    excluded = {"Russia/USSR", "Yugoslavia", "Tibet"}
    if not include_territories:
        excluded |= {"Faroe Islands", "Hong Kong"}
    prizes = load_workbook(PROJECT / B_WORKBOOK, read_only=True, data_only=True)
    try:
        eligible = []
        for sheet_row, (country, laureates) in enumerate(prizes["ByCountry"].values, 1):
            if sheet_row == 1 or country in excluded or laureates is None:
                continue
            population_row, population, date = with_country_population[country]
            eligible.append((Fraction(laureates * 1_000_000, population), country, laureates,
                             population, date, sheet_row, population_row))
    finally:
        prizes.close()
    return sorted(eligible, key=lambda row: (-row[0], row[1].casefold()))


class CombinedResearchTests(unittest.TestCase):
    def check_reference(self, output, include_territories):
        verified = reference_rank(include_territories)
        self.assertEqual(len(output["ranking"]), len(verified))
        for observed, expected in zip(output["ranking"], verified):
            rate, country, laureates, population, date, sheet_row, population_row = expected
            self.assertEqual(
                (observed["canonical_country"], observed["laureate_count"], observed["population"],
                 observed["population_reference_date"]),
                (country, laureates, population, date),
            )
            self.assertTrue(observed["nobel_source"].startswith(f"kg-b/nobel.xlsx:ByCountry!B{sheet_row} | "))
            self.assertEqual(observed["population_source"]["row"], population_row)
            self.assertLessEqual(abs(Fraction(observed["laureates_per_million"]) - rate), Fraction(1, 2 * 10**12))
            self.assertEqual(observed["rank"], 1 + sum(other[0] > rate for other in verified))

    def test_exact_primary_ranking_from_both_artifact_paths(self):
        direct, graph = direct_research(PROJECT), graph_research(PROJECT)
        self.assertEqual(direct, graph)
        self.assertEqual(len(direct["ranking"]), 77)
        self.assertEqual(direct["source_coverage"], {"nobel_rows": 83, "population_rows": 239})
        self.assertEqual({row["entity"] for row in direct["excluded"]},
                         {"Faroe Islands", "Hong Kong", "Taiwan", "Russia/USSR", "Tibet", "Yugoslavia"})
        self.check_reference(graph, include_territories=False)

    def test_published_territory_sensitivity_matches_independent_reference(self):
        snapshot = json.loads((PROJECT / "integration/results/combined-ranking.json").read_bytes())
        observed = snapshot["territory_sensitivity"]
        self.assertEqual(len(observed["ranking"]), 79)
        self.assertEqual(observed["ranking"][0]["canonical_country"], "Faroe Islands")
        self.assertEqual(observed["unmatched"][0]["entity"], "Tibet")
        self.check_reference(observed, include_territories=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
