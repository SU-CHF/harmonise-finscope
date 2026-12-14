import json
import unittest
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
WIDE_CSV = REPO_ROOT / "docs" / "public_data" / "finscope_harmonised.csv"
LONG_CSV = REPO_ROOT / "docs" / "public_data" / "finscope_harmonised_long.csv"
SUMMARY_JSON = REPO_ROOT / "docs" / "assets" / "data" / "harmonised-summary.json"
QUESTIONS_CSV = REPO_ROOT / "mappings" / "harmonised_questions.csv"

TENURE_PARTITION = [
    "housing_owner_mortgage",
    "housing_owner_outright",
    "housing_tenure_renter",
    "housing_tenure_rent_free",
    "housing_tenure_other",
]
TENURE_ALL = ["housing_tenure_owner"] + TENURE_PARTITION
CLEAN_TENURE_YEARS = {2012, 2013, 2014, 2016, 2017, 2018, 2019, 2021}


class PublishedOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wide = pd.read_csv(WIDE_CSV).set_index("year")
        cls.long = pd.read_csv(LONG_CSV)
        cls.questions = pd.read_csv(QUESTIONS_CSV)
        cls.summary = json.loads(SUMMARY_JSON.read_text(encoding="utf-8"))

    def test_all_published_shares_lie_in_unit_interval(self):
        for col in self.wide.columns:
            vals = self.wide[col].dropna()
            self.assertTrue((vals >= 0.0).all() and (vals <= 1.0).all(), f"Out-of-range share in {col}")

        long_vals = self.long["value"].dropna()
        self.assertTrue((long_vals >= 0.0).all() and (long_vals <= 1.0).all())

    def test_housing_tenure_partition_sums_to_one_in_every_clean_wave(self):
        for year in self.wide.index:
            row = self.wide.loc[year]
            if year in CLEAN_TENURE_YEARS:
                for col in TENURE_ALL:
                    self.assertFalse(pd.isna(row[col]), f"Expected non-NA {col} in {year}")
                part_sum = sum(float(row[col]) for col in TENURE_PARTITION)
                self.assertAlmostEqual(
                    part_sum,
                    1.0,
                    places=6,
                    msg=f"Housing tenure partition does not sum to 1.0 in {year}: {part_sum}",
                )
                self.assertAlmostEqual(
                    float(row["housing_tenure_owner"]),
                    float(row["housing_owner_mortgage"]) + float(row["housing_owner_outright"]),
                    places=6,
                    msg=f"housing_tenure_owner != mortgage + outright in {year}",
                )
            else:
                for col in TENURE_ALL:
                    self.assertTrue(pd.isna(row[col]), f"Expected NA {col} in excluded year {year}")

    def test_known_excluded_cells_are_missing(self):
        for year in (2007, 2010, 2011):
            self.assertTrue(pd.isna(self.wide.loc[year, "electricity_access"]))
        for year in (2011, 2015, 2019, 2021):
            self.assertTrue(pd.isna(self.wide.loc[year, "food_insecurity_often"]))
        self.assertTrue(pd.isna(self.wide.loc[2015, "retirement_product"]))
        for year in (2013, 2015, 2019):
            self.assertTrue(pd.isna(self.wide.loc[year, "household_vehicle_ownership"]))
        for year in (2007, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017):
            self.assertTrue(pd.isna(self.wide.loc[year, "personal_vehicle_ownership"]))

    def test_item_response_counts_and_2015_empty_row_filter(self):
        required = {"year", "indicator_id", "value", "weighting", "n_valid", "n_total", "n_missing", "break_flag"}
        self.assertTrue(required.issubset(self.long.columns))

        self.assertTrue((self.long["n_valid"] > 0).all())
        self.assertTrue((self.long["n_valid"] <= self.long["n_total"]).all())
        self.assertTrue((self.long["n_missing"] == self.long["n_total"] - self.long["n_valid"]).all())

        # FS_2015.dta has 6,713 raw rows with 1,713 leading all-empty rows -> 5,000 valid respondents.
        n_total_2015 = set(self.long.loc[self.long["year"] == 2015, "n_total"])
        self.assertEqual(n_total_2015, {5000})

    def test_large_wave_to_wave_jumps_require_documented_break_flag(self):
        threshold = 0.12  # 12 percentage points
        weighted = self.long.loc[self.long["weighting"] == "weighted"].copy()
        weighted["break_flag"] = weighted["break_flag"].fillna("").astype(str).str.strip()

        undocumented = []
        for ind, grp in weighted.groupby("indicator_id"):
            grp = grp.sort_values("year").reset_index(drop=True)
            for idx in range(1, len(grp)):
                prev_row = grp.iloc[idx - 1]
                curr_row = grp.iloc[idx]
                diff = abs(float(curr_row["value"]) - float(prev_row["value"]))
                if diff > threshold and not curr_row["break_flag"]:
                    undocumented.append(
                        f"{ind} {int(prev_row['year'])}->{int(curr_row['year'])} "
                        f"({prev_row['value']:.3f}->{curr_row['value']:.3f}, diff={diff:.3f})"
                    )
        self.assertEqual(
            undocumented,
            [],
            f"Undocumented wave-to-wave jumps > {threshold:.0%}: {undocumented}",
        )

    def test_homepage_summary_json_matches_wide_csv(self):
        series = self.summary["series"]
        self.assertEqual([entry["year"] for entry in series], self.wide.index.tolist())
        expected_cols = list(self.wide.columns)
        self.assertEqual(set(self.summary["indicator_labels"].keys()), set(expected_cols))

        for entry in series:
            year = entry["year"]
            for col in expected_cols:
                csv_val = self.wide.loc[year, col]
                json_val = entry[col]
                if pd.isna(csv_val):
                    self.assertIsNone(json_val, f"Expected null JSON for {col} in {year}")
                else:
                    self.assertAlmostEqual(
                        json_val,
                        round(float(csv_val) * 100, 1),
                        places=6,
                        msg=f"JSON/CSV mismatch for {col} in {year}",
                    )

        # Verify homepage JSON break_flags match long CSV break_flag rows
        self.assertIn("break_flags", self.summary)
        weighted = self.long.loc[self.long["weighting"] == "weighted"].copy()
        weighted["break_flag"] = weighted["break_flag"].fillna("").astype(str).str.strip()
        expected_breaks = {}
        for _, row in weighted.loc[weighted["break_flag"] != ""].iterrows():
            expected_breaks.setdefault(row["indicator_id"], {})[str(int(row["year"]))] = row["break_flag"]
        actual_breaks = {
            ind: {yr: info["flag"] for yr, info in yr_map.items()}
            for ind, yr_map in self.summary["break_flags"].items()
        }
        self.assertEqual(actual_breaks, expected_breaks)


if __name__ == "__main__":
    unittest.main()
