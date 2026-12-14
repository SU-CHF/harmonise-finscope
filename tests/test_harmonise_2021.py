import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from scripts.harmonise import REPO_ROOT, harmonise


class Harmonise2021Tests(unittest.TestCase):
    def test_2021_mappings_produce_expected_weighted_and_unweighted_shares(self):
        mapping = pd.read_csv(REPO_ROOT / "mappings/harmonised_questions.csv")
        wave_mapping = mapping.loc[mapping.year.eq(2021)]
        self.assertFalse(wave_mapping.indicator_id.duplicated().any())

        mapped_2021 = set(wave_mapping.loc[wave_mapping.status.eq("mapped"), "indicator_id"])
        mapped_2019 = set(
            mapping.loc[mapping.year.eq(2019) & mapping.status.eq("mapped"), "indicator_id"]
        )
        # household_vehicle_ownership is excluded in 2019 due to the upstream FS_2019 LSM column shift.
        self.assertEqual(mapped_2021 - {"household_vehicle_ownership"}, mapped_2019)
        self.assertIn("household_vehicle_ownership", mapped_2021)
        self.assertNotIn("household_vehicle_ownership", mapped_2019)
        self.assertNotIn("food_insecurity_often", mapped_2021)
        food_row = wave_mapping.loc[wave_mapping.indicator_id.eq("food_insecurity_often")]
        self.assertEqual(food_row["status"].tolist(), ["not_available"])

        # Distinct person and household weights expose a mistaken weight choice.
        # Row 6 has NA across all indicators (excluded uniformly under missing_policy=exclude).
        # Row 5 has M11=999 (DK), excluded from all housing tenure indicators via missing_codes.
        # Row 3 has G3_6=NA with G2_6=1 (structurally skipped non-borrower -> 0);
        # Row 6 has G3_6=NA with G2_6=2 (true missing / DK -> NA).
        frame = pd.DataFrame(
            {
                "QID": [1, 2, 3, 4, 5, 6],
                "BENCHWGT_PP": [1, 2, 3, 4, 5, 6],
                "HH_WEIGHT16": [6, 5, 4, 3, 2, 1],
                "Resp_Age": [20, 30, 40, 50, 60, 70],
                "Res_Gender": [2, 3, 2, 3, 2, 3],
                "Province": [1, 2, 3, 4, 5, 7],
                "Area_classification": ["1", "2", "3", "4", "5", "6"],
                "F1": [1, 2, 999, 2, 1, None],
                "F7_3": [1, 2, 3, 4, 1, None],
                "F7_4": [3, 2, 1, 4, 1, None],
                "F7_7": [1, 3, 2, 4, 1, None],
                "M10a": [1, 2, 1, 2, 1, None],
                "I1_1": [1, 3, 4, 5, 1, None],
                "I1_2": [1, 1, 4, 5, 1, None],
                "I1_4": [1, 1, 4, 5, 1, None],
                "I1_5": [1, 3, 4, 5, 1, None],
                "I1_6": [1, 1, 4, 5, 1, None],
                "I1_7": [1, 1, 4, 5, 1, None],
                "I1_8": [1, 1, 4, 5, 1, None],
                "I1_9": [1, 1, 4, 5, 3, None],
                "I1_10": [3, 1, 4, 5, 1, None],
                "H3a_13": [3, 1, 4, 99, 2, None],
                "G2_6": [2, 2, 1, 2, 2, 2],
                "G3_6": [1, 0, None, 0, 0, None],
                "J1_1": [2, 1, 1, 3, 2, None],
                "J1_2": [1, 2, 1, 3, 2, None],
                "J1_3": [1, 1, 1, 3, 2, None],
                "C7_2": [0, 1, 0, 0, 0, None],
                "M11": [1, 2, 3, 4, 999, 996],
                "M8A_7": [1, 2, 1, 2, 2, None],
                "H1_1": [1, 0, 0, 1, 0, None],
            }
        )
        # Rows 1..5 have weights 1+2+3+4+5 = 15 (n=5).
        # F1: row 3 is DK=999 (excluded via missing_codes), so rows 1,2,4,5 valid -> weights 1+2+4+5 = 12 (n=4).
        # Housing tenure: rows 1,2,3,4,6 valid (row 5 is DK=999), weights 1+2+3+4+6 = 16 (n=5).
        expected = {
            "bank_account_own_name": (6 / 12, 2 / 4, 4),
            "burial_society": (1 / 15, 1 / 5, 5),
            "credit_card": (1 / 15, 1 / 5, 5),
            "electricity_access": (9 / 15, 3 / 5, 5),
            "funeral_insurance": (7 / 15, 2 / 5, 5),
            "home_loan": (2 / 15, 1 / 5, 5),
            "life_insurance": (1 / 15, 1 / 5, 5),
            "mashonisa_borrowing": (1 / 15, 1 / 5, 5),
            "retirement_product": (8 / 15, 3 / 5, 5),
            "stokvel_membership": (2 / 15, 1 / 5, 5),
            "housing_tenure_owner": (3 / 16, 2 / 5, 5),
            "housing_owner_mortgage": (1 / 16, 1 / 5, 5),
            "housing_owner_outright": (2 / 16, 1 / 5, 5),
            "housing_tenure_renter": (3 / 16, 1 / 5, 5),
            "housing_tenure_rent_free": (4 / 16, 1 / 5, 5),
            "housing_tenure_other": (6 / 16, 1 / 5, 5),
            "vehicle_finance_current": (3 / 15, 1 / 5, 5),
            "household_vehicle_ownership": (4 / 15, 2 / 5, 5),
            "personal_vehicle_ownership": (5 / 15, 2 / 5, 5),
        }

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            mapping_path = root / "mapping.csv"
            wide_path = root / "wide.csv"
            long_path = root / "long.csv"
            parquet_path = root / "respondents.parquet"
            wave_mapping.to_csv(mapping_path, index=False)
            with patch(
                "scripts.harmonise.load_finscope_data", return_value=(frame, None)
            ) as load_data:
                harmonise(
                    mapping_path=mapping_path,
                    weights_path=REPO_ROOT / "mappings/year_weights.csv",
                    output_path=wide_path,
                    long_output_path=long_path,
                    demographics_path=REPO_ROOT / "mappings/harmonised_demographics.csv",
                    microdata_output_path=parquet_path,
                )
            load_data.assert_called_once_with(2021)
            wide = pd.read_csv(wide_path).set_index("year")
            long = pd.read_csv(long_path).set_index(["indicator_id", "weighting"])
            micro = pd.read_parquet(parquet_path)

        self.assertEqual(wide.index.tolist(), [2021])
        self.assertEqual(set(wide.columns), set(expected))
        self.assertEqual(len(long), 2 * len(expected))
        self.assertEqual(len(micro), 6)
        self.assertEqual(micro["household_weight"].tolist(), [6.0, 5.0, 4.0, 3.0, 2.0, 1.0])
        self.assertEqual(
            micro["urban_rural"].tolist(),
            ["Urban", "Rural", "Rural", "Urban", "Rural", "Rural"],
        )
        for indicator, (weighted, unweighted, n_valid) in expected.items():
            with self.subTest(indicator=indicator):
                self.assertAlmostEqual(wide.loc[2021, indicator], weighted)
                self.assertAlmostEqual(long.loc[(indicator, "weighted"), "value"], weighted)
                self.assertAlmostEqual(long.loc[(indicator, "unweighted"), "value"], unweighted)
                self.assertEqual(int(long.loc[(indicator, "weighted"), "n_valid"]), n_valid)
                self.assertEqual(int(long.loc[(indicator, "weighted"), "n_total"]), 6)


if __name__ == "__main__":
    unittest.main()
