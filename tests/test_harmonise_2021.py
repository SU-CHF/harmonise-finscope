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
        self.assertEqual(mapped_2021, mapped_2019)
        self.assertNotIn("food_insecurity_often", mapped_2021)
        food_row = wave_mapping.loc[wave_mapping.indicator_id.eq("food_insecurity_often")]
        self.assertEqual(food_row["status"].tolist(), ["not_available"])

        # Distinct person and household weights expose a mistaken weight choice.
        # The final respondent has no answers; legacy and exclude policies must
        # retain their different denominators. Unknown codes also stay negative.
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
                "G3_6": [1, 0, None, 0, 0, None],
                "J1_1": [2, 1, 1, 3, 2, None],
                "J1_2": [1, 2, 1, 3, 2, None],
                "J1_3": [1, 1, 1, 3, 2, None],
                "C7_2": [0, 1, 0, 0, 0, None],
                "M11": [1, 2, 3, 4, 999, None],
            }
        )
        expected = {
            "bank_account_own_name": (6 / 21, 2 / 6),
            "burial_society": (1 / 21, 1 / 6),
            "credit_card": (1 / 21, 1 / 6),
            "electricity_access": (9 / 21, 3 / 6),
            "funeral_insurance": (7 / 21, 2 / 6),
            "home_loan": (2 / 21, 1 / 6),
            "life_insurance": (1 / 21, 1 / 6),
            "mashonisa_borrowing": (1 / 21, 1 / 6),
            "retirement_product": (8 / 21, 3 / 6),
            "stokvel_membership": (2 / 21, 1 / 6),
            "housing_owner_mortgage": (1 / 15, 1 / 5),
            "housing_tenure_rent_free": (4 / 15, 1 / 5),
            "housing_tenure_renter": (3 / 15, 1 / 5),
            "vehicle_finance_current": (3 / 15, 1 / 5),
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
        self.assertEqual(micro["urban_rural"].tolist(), ["Urban", "Rural", "Rural", "Urban", "Rural", "Rural"])
        for indicator, (weighted, unweighted) in expected.items():
            with self.subTest(indicator=indicator):
                self.assertAlmostEqual(wide.loc[2021, indicator], weighted)
                self.assertAlmostEqual(long.loc[(indicator, "weighted"), "value"], weighted)
                self.assertAlmostEqual(long.loc[(indicator, "unweighted"), "value"], unweighted)


if __name__ == "__main__":
    unittest.main()
