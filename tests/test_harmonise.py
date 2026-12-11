import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

from scripts.harmonise import (
    REPO_ROOT,
    build_demographic,
    build_indicator,
    harmonise,
    weighted_mean,
)


def mapping_row(**overrides):
    values = {
        "indicator_id": "example",
        "indicator_label": "Example",
        "year": 2019,
        "status": "mapped",
        "field_type": "column",
        "field": "answer",
        "positive_codes": "1",
        "aggregation": "single",
        "exclude_fields": "",
        "missing_policy": "exclude",
        "missing_codes": "",
        "screen_field": "",
        "screen_zero_codes": "",
        "break_flag": "",
    }
    values.update(overrides)
    return pd.Series(values)


class BuildIndicatorTests(unittest.TestCase):
    def test_legacy_policy_treats_missing_as_negative(self):
        frame = pd.DataFrame({"answer": [1, 2, None]})
        result = build_indicator(frame, mapping_row(missing_policy="legacy"))
        self.assertEqual(result.tolist(), [1, 0, 0])
        self.assertEqual(str(result.dtype), "int64")

    def test_exclude_policy_preserves_single_field_missing_values(self):
        frame = pd.DataFrame({"answer": [1, 2, None]})
        result = build_indicator(frame, mapping_row(missing_policy="exclude"))
        self.assertEqual(result.iloc[:2].tolist(), [1, 0])
        self.assertTrue(pd.isna(result.iloc[2]))
        self.assertEqual(str(result.dtype), "Int64")

    def test_exclude_policy_only_excludes_rows_where_all_fields_are_missing(self):
        frame = pd.DataFrame({"first": [1, None, None], "second": [None, 2, None]})
        row = mapping_row(field="first;second", aggregation="any", missing_policy="exclude")
        result = build_indicator(frame, row)
        self.assertEqual(result.iloc[:2].tolist(), [1, 0])
        self.assertTrue(pd.isna(result.iloc[2]))

    def test_missing_codes_are_excluded_before_evaluation(self):
        frame = pd.DataFrame({"answer": [1, 2, 999, None]})
        result = build_indicator(frame, mapping_row(missing_codes="999"))
        self.assertEqual(result.iloc[:2].tolist(), [1, 0])
        self.assertTrue(pd.isna(result.iloc[2]))
        self.assertTrue(pd.isna(result.iloc[3]))

    def test_structural_skip_screener_codes_screened_out_rows_as_zero(self):
        frame = pd.DataFrame(
            {
                "answer": [1, 0, None, None],
                "screener": [2, 2, 1, 2],
            }
        )
        row = mapping_row(screen_field="screener", screen_zero_codes="1")
        result = build_indicator(frame, row)
        self.assertEqual(result.iloc[:3].tolist(), [1, 0, 0])
        self.assertTrue(pd.isna(result.iloc[3]))

    def test_missing_screen_field_raises_key_error(self):
        frame = pd.DataFrame({"answer": [1, None]})
        with self.assertRaises(KeyError):
            build_indicator(frame, mapping_row(screen_field="absent", screen_zero_codes="1"))

    def test_not_available_status_returns_all_na(self):
        frame = pd.DataFrame({"answer": [1, 2, 3]})
        result = build_indicator(frame, mapping_row(status="not_available"))
        self.assertTrue(result.isna().all())

    def test_unknown_missing_policy_is_rejected(self):
        frame = pd.DataFrame({"answer": [1]})
        with self.assertRaisesRegex(ValueError, "Unsupported missing_policy"):
            build_indicator(frame, mapping_row(missing_policy="unknown"))


class BuildDemographicTests(unittest.TestCase):
    def test_numeric_demographic_handles_missing_codes(self):
        frame = pd.DataFrame({"Q2001": [16.0, 42.0, 99.0, None]})
        row = pd.Series(
            {
                "variable_id": "age",
                "status": "mapped",
                "field": "Q2001",
                "value_type": "numeric",
                "recode_map": "",
                "missing_codes": "99",
            }
        )
        result = build_demographic(frame, row)
        self.assertEqual(result.iloc[0], 16)
        self.assertEqual(result.iloc[1], 42)
        self.assertTrue(pd.isna(result.iloc[2]))
        self.assertTrue(pd.isna(result.iloc[3]))

    def test_numeric_from_label_maps_stata_value_labels(self):
        frame = pd.DataFrame({"Age_Actual": [1.0, 73.0, None]})
        meta = SimpleNamespace(variable_value_labels={"Age_Actual": {1: "16", 73: "90"}})
        row = pd.Series(
            {
                "variable_id": "age",
                "status": "mapped",
                "field": "Age_Actual",
                "value_type": "numeric_from_label",
                "recode_map": "",
                "missing_codes": "",
            }
        )
        result = build_demographic(frame, row, metadata=meta)
        self.assertEqual(result.iloc[0], 16)
        self.assertEqual(result.iloc[1], 90)
        self.assertTrue(pd.isna(result.iloc[2]))

    def test_categorical_demographic_normalizes_float_and_string_codes(self):
        frame = pd.DataFrame({"Area": ["1", "4", "6", None], "Gender": [2.0, 3.0, 9.0, None]})
        area_row = pd.Series(
            {
                "variable_id": "urban_rural",
                "status": "mapped",
                "field": "Area",
                "value_type": "categorical",
                "recode_map": json.dumps({"1": "Urban", "4": "Urban", "6": "Rural"}),
                "missing_codes": "",
            }
        )
        gender_row = pd.Series(
            {
                "variable_id": "gender",
                "status": "mapped",
                "field": "Gender",
                "value_type": "categorical",
                "recode_map": json.dumps({"2": "Male", "3": "Female"}),
                "missing_codes": "",
            }
        )
        area_res = build_demographic(frame, area_row)
        self.assertEqual(area_res.iloc[:3].tolist(), ["Urban", "Urban", "Rural"])
        self.assertTrue(pd.isna(area_res.iloc[3]))

        gender_res = build_demographic(frame, gender_row)
        self.assertEqual(gender_res.iloc[:2].tolist(), ["Male", "Female"])
        self.assertTrue(pd.isna(gender_res.iloc[2]))
        self.assertTrue(pd.isna(gender_res.iloc[3]))


class CrosswalkAndParquetExportTests(unittest.TestCase):
    def test_canonical_crosswalk_files_have_valid_schemas(self):
        questions = pd.read_csv(REPO_ROOT / "mappings" / "harmonised_questions.csv")
        demographics = pd.read_csv(REPO_ROOT / "mappings" / "harmonised_demographics.csv")
        weights = pd.read_csv(REPO_ROOT / "mappings" / "year_weights.csv")

        self.assertTrue(
            {
                "indicator_id",
                "indicator_label",
                "year",
                "status",
                "field_type",
                "field",
                "positive_codes",
                "aggregation",
                "exclude_fields",
                "missing_policy",
                "missing_codes",
                "screen_field",
                "screen_zero_codes",
                "break_flag",
                "notes",
            }.issubset(questions.columns)
        )
        self.assertFalse(questions.duplicated(subset=["indicator_id", "year"]).any())
        self.assertTrue(set(questions["status"]).issubset({"mapped", "not_available"}))
        mapped_policies = set(
            questions.loc[questions["status"] == "mapped", "missing_policy"].dropna()
        )
        self.assertEqual(mapped_policies, {"exclude"})

        self.assertFalse(demographics.duplicated(subset=["variable_id", "year"]).any())
        self.assertEqual(
            set(demographics["variable_id"]),
            {"age", "gender", "province", "urban_rural"},
        )
        self.assertTrue(set(demographics["status"]).issubset({"mapped", "not_available"}))

        self.assertTrue(
            {"year", "person_weight_var", "household_weight_var", "respondent_id_var"}.issubset(
                weights.columns
            )
        )
        self.assertFalse(weights["year"].duplicated().any())

    def test_microdata_parquet_matches_public_wide_summary(self):
        # First row is completely blank (mimicking FS_2015.dta leading empty rows)
        # and must be dropped while preserving 1-based raw wave_row_id (2..5).
        frame = pd.DataFrame(
            {
                "QID": [None, 101.0, 102.0, 103.0, 104.0],
                "BENCHWGT_PP": [None, 1.0, 2.0, 3.0, 4.0],
                "HH_WEIGHT16": [None, 4.0, 3.0, 2.0, 1.0],
                "Resp_Age": [None, 20.0, 35.0, 50.0, None],
                "Res_Gender": [None, 2.0, 3.0, 3.0, 2.0],
                "Province": [None, 1.0, 7.0, 5.0, 2.0],
                "Area_classification": [None, "1", "4", "6", "5"],
                "F1": [None, 1.0, 2.0, 1.0, None],
            }
        )

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            q_path = root / "questions.csv"
            d_path = root / "demographics.csv"
            w_path = root / "weights.csv"
            wide_path = root / "wide.csv"
            long_path = root / "long.csv"
            parquet_path = root / "harmonised" / "finscope_harmonised_respondents.parquet"

            pd.DataFrame(
                [
                    {
                        "indicator_id": "bank_account_own_name",
                        "indicator_label": "Bank account in own name",
                        "year": 2021,
                        "status": "mapped",
                        "field_type": "column",
                        "field": "F1",
                        "positive_codes": "1",
                        "aggregation": "single",
                        "exclude_fields": "",
                        "missing_policy": "exclude",
                        "notes": "",
                    },
                    {
                        "indicator_id": "food_insecurity_often",
                        "indicator_label": "Often went without food",
                        "year": 2021,
                        "status": "not_available",
                        "field_type": "",
                        "field": "",
                        "positive_codes": "",
                        "aggregation": "",
                        "exclude_fields": "",
                        "missing_policy": "",
                        "notes": "Unavailable in 2021",
                    },
                ]
            ).to_csv(q_path, index=False)

            demo = pd.read_csv(REPO_ROOT / "mappings" / "harmonised_demographics.csv")
            demo.loc[demo["year"] == 2021].to_csv(d_path, index=False)

            weights = pd.read_csv(REPO_ROOT / "mappings" / "year_weights.csv")
            weights.loc[weights["year"] == 2021].to_csv(w_path, index=False)

            with patch("scripts.harmonise.load_finscope_data", return_value=(frame, None)):
                wide = harmonise(
                    mapping_path=q_path,
                    weights_path=w_path,
                    output_path=wide_path,
                    long_output_path=long_path,
                    demographics_path=d_path,
                    microdata_output_path=parquet_path,
                )

            self.assertTrue(parquet_path.exists())
            self.assertTrue((parquet_path.parent / "harmonised_metadata.json").exists())
            self.assertTrue((parquet_path.parent / "codebook.csv").exists())

            micro = pd.read_parquet(parquet_path)
            self.assertEqual(len(micro), 4)
            self.assertEqual(micro["wave_row_id"].tolist(), [2, 3, 4, 5])
            self.assertEqual(micro["respondent_id"].tolist(), ["101", "102", "103", "104"])
            self.assertEqual(micro["gender"].tolist(), ["Male", "Female", "Female", "Male"])
            self.assertEqual(
                micro["province"].tolist(),
                ["Western Cape", "Gauteng", "KwaZulu-Natal", "Eastern Cape"],
            )
            self.assertEqual(
                micro["urban_rural"].tolist(), ["Urban", "Urban", "Rural", "Rural"]
            )
            self.assertTrue(micro["food_insecurity_often"].isna().all())

            # Weighted mean recomputed from Parquet must exactly match public wide CSV
            recomputed = weighted_mean(
                micro["bank_account_own_name"].astype(float), micro["person_weight"]
            )
            self.assertAlmostEqual(recomputed, wide.loc[0, "bank_account_own_name"])

            # Long summary carries item response counts (n_valid / n_total / n_missing)
            long_df = pd.read_csv(long_path)
            w_row = long_df.loc[long_df["weighting"] == "weighted"].iloc[0]
            self.assertEqual(int(w_row["n_valid"]), 3)
            self.assertEqual(int(w_row["n_total"]), 4)
            self.assertEqual(int(w_row["n_missing"]), 1)


if __name__ == "__main__":
    unittest.main()
