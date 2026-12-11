#!/usr/bin/env python3
"""
Harmonise FinScope Consumer South Africa waves using the canonical CSV crosswalk.

Produces:
1. Private respondent-level microdata (Parquet + metadata JSON + codebook CSV)
   written directly to OneDrive under $FINSCOPE_ROOT/harmonised/ (never committed).
2. Public wave-level summary CSVs (wide and long) derived from the exact same
   respondent-level frames.

Usage:
    python scripts/harmonise.py
    python scripts/harmonise.py --skip-microdata --output outputs/finscope_harmonised.csv
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import numpy as np
import pandas as pd

# Allow importing project-level utilities when running the script directly
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from utils import get_harmonised_dir, load_finscope_data  # noqa: E402

DEFAULT_MICRODATA_FILENAME = "finscope_harmonised_respondents.parquet"


def parse_codes(raw: Any) -> List:
    """Split a pipe- or semicolon-delimited list of codes and cast numerics when possible."""
    if pd.isna(raw) or str(raw).strip() == "":
        return []
    codes = []
    for chunk in str(raw).replace(";", "|").split("|"):
        item = chunk.strip()
        if item == "":
            continue
        try:
            casted = pd.to_numeric(item)
            codes.append(casted)
            codes.append(item)
        except (ValueError, TypeError):
            codes.append(item)
    seen = set()
    ordered_codes = []
    for code in codes:
        if code in seen:
            continue
        seen.add(code)
        ordered_codes.append(code)
    return ordered_codes


def normalize_code_string(value: Any) -> Optional[str]:
    """Normalize observed scalar codes so numeric 1.0 and '1' match the same key."""
    if pd.isna(value):
        return None
    text = str(value).strip()
    if text == "":
        return None
    try:
        num = float(text)
        if np.isfinite(num) and num.is_integer():
            return str(int(num))
    except (ValueError, TypeError):
        pass
    return text


def resolve_columns(df: pd.DataFrame, row: pd.Series) -> List[str]:
    """Return a list of columns described by a mapping row."""
    field_type = row["field_type"]
    field = row["field"]
    exclude_raw = row.get("exclude_fields", "")
    exclude: Iterable[str] = []
    if isinstance(exclude_raw, str) and exclude_raw.strip():
        exclude = [col.strip() for col in exclude_raw.replace(";", "|").split("|") if col.strip()]

    if field_type == "column":
        columns = [col.strip() for col in str(field).split(";") if col.strip()]
    elif field_type == "prefix":
        prefix = str(field)
        columns = [col for col in df.columns if col.startswith(prefix)]
    else:
        raise ValueError(f"Unsupported field_type '{field_type}' in mapping row:\n{row}")

    columns = [col for col in columns if col not in exclude]
    if not columns:
        raise KeyError(f"No columns matched for mapping row:\n{row}")
    missing = [col for col in columns if col not in df.columns]
    if missing:
        raise KeyError(f"Missing columns {missing} in wave data for mapping row:\n{row}")
    return columns


def build_indicator(df: pd.DataFrame, row: pd.Series) -> pd.Series:
    """Create a binary indicator Series from mapping instructions."""
    status = row.get("status", "mapped")
    if pd.isna(status) or str(status).strip() == "":
        status = "mapped"
    if status == "not_available":
        return pd.Series(pd.NA, index=df.index, dtype="Int64")
    if status != "mapped":
        raise ValueError(f"Unsupported status '{status}' in mapping row:\n{row}")

    columns = resolve_columns(df, row)
    codes = parse_codes(row["positive_codes"])
    missing_codes = parse_codes(row.get("missing_codes", ""))
    aggregation = row.get("aggregation", "single")
    missing_policy = row.get("missing_policy", "exclude")
    if pd.isna(missing_policy) or str(missing_policy).strip() == "":
        missing_policy = "exclude"

    if missing_policy not in {"legacy", "exclude"}:
        raise ValueError(
            f"Unsupported missing_policy '{missing_policy}' in mapping row:\n{row}"
        )

    frame = df[columns]
    if missing_codes:
        frame = frame.mask(frame.isin(missing_codes))

    if aggregation == "single":
        if len(columns) != 1:
            raise ValueError(
                f"'single' aggregation expects exactly one column, got {columns} for mapping row:\n{row}"
            )
        series = frame.iloc[:, 0].isin(codes)
    elif aggregation == "any":
        if codes:
            series = frame.isin(codes).any(axis=1)
        else:
            series = frame.any(axis=1)
    elif aggregation == "all":
        if codes:
            series = frame.isin(codes).all(axis=1)
        else:
            series = frame.all(axis=1)
    else:
        raise ValueError(f"Unsupported aggregation '{aggregation}' in mapping row:\n{row}")

    if missing_policy == "exclude":
        all_missing = frame.isna().all(axis=1)
        nullable = series.astype("Int64").mask(all_missing)

        screen_field_raw = row.get("screen_field", "")
        screen_field = "" if pd.isna(screen_field_raw) else str(screen_field_raw).strip()
        screen_zero_codes = parse_codes(row.get("screen_zero_codes", ""))
        if screen_field:
            if screen_field not in df.columns:
                raise KeyError(
                    f"Missing screen_field '{screen_field}' in wave data for mapping row:\n{row}"
                )
            if not screen_zero_codes:
                raise ValueError(
                    f"screen_field '{screen_field}' requires non-empty screen_zero_codes in mapping row:\n{row}"
                )
            screened_out = all_missing & df[screen_field].isin(screen_zero_codes)
            nullable = nullable.mask(screened_out, 0)

        return nullable

    return series.astype(int)


def build_demographic(
    df: pd.DataFrame,
    row: pd.Series,
    metadata: Any = None,
) -> pd.Series:
    """Create a harmonised demographic Series (numeric or categorical) from mapping instructions."""
    status = str(row.get("status", "mapped")).strip()
    value_type = str(row.get("value_type", "")).strip()

    if status == "not_available":
        dtype = "Int16" if value_type in {"numeric", "numeric_from_label"} else "string"
        return pd.Series(pd.NA, index=df.index, dtype=dtype)
    if status != "mapped":
        raise ValueError(f"Unsupported demographic status '{status}' in row:\n{row}")

    field = str(row["field"]).strip()
    if field not in df.columns:
        raise KeyError(f"Demographic column '{field}' not found for row:\n{row}")

    missing_tokens = {
        normalize_code_string(code)
        for code in parse_codes(row.get("missing_codes", ""))
    }
    missing_tokens.discard(None)

    raw_series = df[field]

    if value_type == "numeric":
        numeric = pd.to_numeric(raw_series, errors="coerce")
        if missing_tokens:
            norm = raw_series.map(normalize_code_string)
            numeric = numeric.mask(norm.isin(missing_tokens))
        return numeric.round().astype("Int16")

    if value_type == "numeric_from_label":
        if metadata is None or not getattr(metadata, "variable_value_labels", None):
            raise ValueError(
                f"value_type='numeric_from_label' requires Stata value labels for '{field}'."
            )
        val_labels = metadata.variable_value_labels.get(field)
        if not val_labels:
            raise ValueError(f"No Stata value labels found for '{field}'.")
        label_lookup = {
            normalize_code_string(k): str(v).strip()
            for k, v in val_labels.items()
        }
        mapped_labels = raw_series.map(
            lambda x: label_lookup.get(normalize_code_string(x))
        )
        numeric = pd.to_numeric(mapped_labels, errors="coerce")
        if missing_tokens:
            norm = raw_series.map(normalize_code_string)
            numeric = numeric.mask(norm.isin(missing_tokens))
        return numeric.round().astype("Int16")

    if value_type == "categorical":
        recode_raw = row.get("recode_map", "")
        if pd.isna(recode_raw) or not str(recode_raw).strip():
            raise ValueError(f"Categorical demographic row requires recode_map:\n{row}")
        parsed = json.loads(str(recode_raw))
        recode_lookup = {
            normalize_code_string(k): str(v)
            for k, v in parsed.items()
        }

        def map_cat(val: Any) -> Any:
            key = normalize_code_string(val)
            if key is None or key in missing_tokens:
                return pd.NA
            return recode_lookup.get(key, pd.NA)

        return raw_series.map(map_cat).astype("string")

    raise ValueError(f"Unsupported demographic value_type '{value_type}' in row:\n{row}")


def load_weights(weights_path: Path) -> Dict[int, Dict[str, str]]:
    """Read the year-to-weights-and-ID mapping CSV."""
    weights = pd.read_csv(weights_path, dtype=str).fillna("")
    if "year" not in weights:
        raise ValueError("Weight metadata must include a 'year' column.")
    if "person_weight_var" not in weights and "weight_var" not in weights:
        raise ValueError("Weight metadata must include 'person_weight_var' (or 'weight_var').")

    weight_col = "person_weight_var" if "person_weight_var" in weights else "weight_var"
    weight_map: Dict[int, Dict[str, str]] = {}
    for entry in weights.itertuples(index=False):
        year = int(entry.year)
        weight_map[year] = {
            "person_weight_var": str(getattr(entry, weight_col, "")).strip(),
            "household_weight_var": str(getattr(entry, "household_weight_var", "")).strip(),
            "respondent_id_var": str(getattr(entry, "respondent_id_var", "")).strip(),
        }
    return weight_map


def weighted_mean(series: pd.Series, weights: pd.Series) -> float:
    """Return a weighted mean handling missing values gracefully."""
    aligned = pd.concat([series, weights], axis=1).dropna()
    if aligned.empty:
        return float("nan")
    weight_values = aligned.iloc[:, 1]
    total_weight = weight_values.sum()
    if total_weight == 0:
        return float("nan")
    return float(np.average(aligned.iloc[:, 0], weights=weight_values))


def _git_commit_sha() -> Optional[str]:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return out.strip()
    except Exception:
        return None


def _build_codebook_rows(
    respondents: pd.DataFrame,
    indicator_labels: Dict[str, str],
    demographic_labels: Dict[str, str],
) -> List[Dict[str, str]]:
    core_meta = {
        "survey_year": ("key", "FinScope survey wave year", "year_weights.csv"),
        "wave_row_id": ("key", "1-based row position in raw FS_{year}.dta for lossless joins", "generated"),
        "respondent_id": ("key", "Native wave respondent identifier where available", "year_weights.csv"),
        "person_weight": ("weight", "Benchmarked adult person weight", "year_weights.csv"),
        "household_weight": ("weight", "Household weight where available (2014 onward)", "year_weights.csv"),
    }
    rows = []
    for col in respondents.columns:
        dtype = str(respondents[col].dtype)
        if col in core_meta:
            role, label, source = core_meta[col]
        elif col in demographic_labels:
            role, label, source = "demographic", demographic_labels[col], "harmonised_demographics.csv"
        elif col in indicator_labels:
            role, label, source = "indicator", indicator_labels[col], "harmonised_questions.csv"
        else:
            role, label, source = "other", col, ""
        rows.append(
            {
                "column": col,
                "dtype": dtype,
                "role": role,
                "label": label,
                "source_crosswalk": source,
            }
        )
    return rows


def export_microdata(
    respondents: pd.DataFrame,
    microdata_path: Path,
    indicator_labels: Dict[str, str],
    demographic_labels: Dict[str, str],
) -> None:
    """Write the private respondent-level Parquet, metadata JSON, and codebook CSV."""
    try:
        microdata_path.parent.mkdir(parents=True, exist_ok=True)
        respondents.to_parquet(microdata_path, engine="pyarrow", index=False)
    except PermissionError as exc:
        raise PermissionError(
            f"Cannot write harmonised microdata to '{microdata_path.parent}' (folder may be "
            "read-only on SharePoint/OneDrive). Set FINSCOPE_HARMONISED_ROOT in .env or pass "
            "--microdata-output to stage the export in a writable directory before uploading "
            "to data/finscope/harmonised/."
        ) from exc

    wave_counts = {
        str(int(yr)): int(cnt)
        for yr, cnt in respondents.groupby("survey_year").size().items()
    }
    metadata_doc = {
        "file": microdata_path.name,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "harmonise_finscope_commit": _git_commit_sha(),
        "total_rows": int(len(respondents)),
        "waves": sorted(int(yr) for yr in wave_counts),
        "rows_by_wave": wave_counts,
        "columns": list(respondents.columns),
        "crosswalk_files": [
            "mappings/harmonised_questions.csv",
            "mappings/harmonised_demographics.csv",
            "mappings/year_weights.csv",
        ],
    }
    metadata_path = microdata_path.parent / "harmonised_metadata.json"
    metadata_path.write_text(json.dumps(metadata_doc, indent=2) + "\n", encoding="utf-8")

    codebook_df = pd.DataFrame(
        _build_codebook_rows(respondents, indicator_labels, demographic_labels)
    )
    codebook_path = microdata_path.parent / "codebook.csv"
    codebook_df.to_csv(codebook_path, index=False)

    print(f"Wrote respondent-level Parquet ({len(respondents):,} rows) to {microdata_path}")
    print(f"Wrote microdata metadata to {metadata_path}")
    print(f"Wrote microdata codebook to {codebook_path}")


def harmonise(
    mapping_path: Path,
    weights_path: Path,
    output_path: Path,
    long_output_path: Optional[Path] = None,
    demographics_path: Optional[Path] = None,
    microdata_output_path: Optional[Path] = None,
) -> pd.DataFrame:
    """Create harmonised respondent-level microdata and wave-level summary outputs."""
    mapping = pd.read_csv(mapping_path)
    weight_map = load_weights(weights_path)

    required_cols = {"indicator_id", "indicator_label", "year", "field_type", "field", "positive_codes"}
    missing = required_cols - set(mapping.columns)
    if missing:
        raise ValueError(f"Mapping file is missing required columns: {', '.join(sorted(missing))}")

    if "status" not in mapping.columns:
        mapping["status"] = "mapped"
    else:
        mapping["status"] = mapping["status"].fillna("mapped").astype(str).str.strip()

    if mapping.duplicated(subset=["indicator_id", "year"]).any():
        dups = mapping.loc[mapping.duplicated(subset=["indicator_id", "year"], keep=False), ["indicator_id", "year"]]
        raise ValueError(f"Duplicate indicator/year rows in mapping:\n{dups}")

    demographics: Optional[pd.DataFrame] = None
    demographic_ids: List[str] = []
    demographic_labels: Dict[str, str] = {}
    if demographics_path is not None and demographics_path.exists():
        demographics = pd.read_csv(demographics_path)
        req_demo = {"variable_id", "variable_label", "year", "status", "field", "value_type"}
        missing_demo = req_demo - set(demographics.columns)
        if missing_demo:
            raise ValueError(
                f"Demographics mapping is missing required columns: {', '.join(sorted(missing_demo))}"
            )
        if demographics.duplicated(subset=["variable_id", "year"]).any():
            raise ValueError("Duplicate variable_id/year rows in demographics mapping.")
        demographic_ids = list(dict.fromkeys(demographics["variable_id"].astype(str)))
        demographic_labels = (
            demographics.drop_duplicates(subset=["variable_id"])
            .set_index("variable_id")["variable_label"]
            .to_dict()
        )

    indicator_ids = list(dict.fromkeys(mapping["indicator_id"].astype(str)))
    indicator_labels = (
        mapping.drop_duplicates(subset=["indicator_id"])
        .set_index("indicator_id")["indicator_label"]
        .to_dict()
    )

    output_records = []
    long_records = []
    respondent_frames: List[pd.DataFrame] = []

    for year, year_mapping in mapping.groupby("year"):
        year = int(year)
        mapped_rows = year_mapping.loc[year_mapping["status"] == "mapped"]
        if mapped_rows.empty:
            continue

        print(f"Harmonising {year}…")
        df, metadata = load_finscope_data(year)

        # Preserve 1-based raw Stata row positions before dropping completely empty rows
        # (notably the 1,713 leading all-NA rows in FS_2015.dta).
        raw_row_ids = pd.Series(np.arange(1, len(df) + 1), index=df.index, dtype="Int32")
        probe_cols = df.columns[: min(20, df.shape[1])]
        candidate_blank = df[probe_cols].isna().all(axis=1)
        if candidate_blank.any():
            all_blank = candidate_blank.copy()
            all_blank.loc[candidate_blank] = df.loc[candidate_blank].isna().all(axis=1)
            non_empty_mask = ~all_blank
        else:
            non_empty_mask = pd.Series(True, index=df.index)
        n_dropped_blank = int((~non_empty_mask).sum())
        if n_dropped_blank > 0:
            print(f"  Dropped {n_dropped_blank:,} completely empty raw rows in {year}.")
            df = df.loc[non_empty_mask]
            raw_row_ids = raw_row_ids.loc[non_empty_mask]

        wave_info = weight_map.get(year, {})
        person_w_var = wave_info.get("person_weight_var", "")
        hh_w_var = wave_info.get("household_weight_var", "")
        resp_id_var = wave_info.get("respondent_id_var", "")

        wave_frame: Dict[str, Any] = {
            "survey_year": pd.Series(year, index=df.index, dtype="Int32"),
            "wave_row_id": raw_row_ids,
        }

        if resp_id_var and resp_id_var in df.columns:
            wave_frame["respondent_id"] = df[resp_id_var].map(normalize_code_string).astype("string")
        else:
            wave_frame["respondent_id"] = pd.Series(pd.NA, index=df.index, dtype="string")

        if person_w_var and person_w_var in df.columns:
            person_weights = pd.to_numeric(df[person_w_var], errors="coerce").astype("float64")
        else:
            person_weights = pd.Series(np.nan, index=df.index, dtype="float64")
        wave_frame["person_weight"] = person_weights

        if hh_w_var and hh_w_var in df.columns:
            wave_frame["household_weight"] = pd.to_numeric(df[hh_w_var], errors="coerce").astype("float64")
        else:
            wave_frame["household_weight"] = pd.Series(np.nan, index=df.index, dtype="float64")

        # Core demographics
        if demographics is not None:
            year_demo = demographics.loc[demographics["year"] == year]
            demo_by_id = {
                str(r["variable_id"]): r
                for _, r in year_demo.iterrows()
            }
            for var_id in demographic_ids:
                if var_id in demo_by_id:
                    wave_frame[var_id] = build_demographic(df, demo_by_id[var_id], metadata=metadata)
                else:
                    wave_frame[var_id] = pd.Series(pd.NA, index=df.index, dtype="string")

        # Binary indicators
        year_record: Dict[str, Any] = {"year": year}
        has_person_weights = bool(person_w_var and person_w_var in df.columns)
        row_by_ind = {
            str(r["indicator_id"]): r
            for _, r in year_mapping.iterrows()
        }

        n_total = int(len(df))
        for indicator_id in indicator_ids:
            row_series = row_by_ind.get(indicator_id)
            if row_series is None or row_series["status"] != "mapped":
                wave_frame[indicator_id] = pd.Series(pd.NA, index=df.index, dtype="Int8")
                continue

            indicator_series = build_indicator(df, row_series)
            wave_frame[indicator_id] = indicator_series.astype("Int8")

            break_flag_raw = row_series.get("break_flag", "")
            break_flag = "" if pd.isna(break_flag_raw) else str(break_flag_raw).strip()

            numeric_indicator = indicator_series.astype("float64")
            n_valid_unweighted = int(numeric_indicator.notna().sum())
            unweighted_val = float(numeric_indicator.mean())
            long_records.append(
                {
                    "year": year,
                    "indicator_id": indicator_id,
                    "indicator_label": indicator_labels[indicator_id],
                    "value": unweighted_val,
                    "weighting": "unweighted",
                    "n_valid": n_valid_unweighted,
                    "n_total": n_total,
                    "n_missing": n_total - n_valid_unweighted,
                    "break_flag": break_flag,
                }
            )

            if has_person_weights:
                valid_weighted_mask = numeric_indicator.notna() & person_weights.notna()
                n_valid_weighted = int(valid_weighted_mask.sum())
                weighted_val = weighted_mean(numeric_indicator, person_weights)
                long_records.append(
                    {
                        "year": year,
                        "indicator_id": indicator_id,
                        "indicator_label": indicator_labels[indicator_id],
                        "value": weighted_val,
                        "weighting": "weighted",
                        "n_valid": n_valid_weighted,
                        "n_total": n_total,
                        "n_missing": n_total - n_valid_weighted,
                        "break_flag": break_flag,
                    }
                )
                year_record[indicator_id] = weighted_val
            else:
                year_record[indicator_id] = unweighted_val

        respondent_frames.append(pd.DataFrame(wave_frame))
        output_records.append(year_record)

    if microdata_output_path is not None and respondent_frames:
        # Concatenate column-by-column so all-NA waves preserve their declared nullable dtypes
        # without pandas FutureWarning.
        cols = list(respondent_frames[0].columns)
        respondents = pd.DataFrame(
            {
                col: pd.concat([frame[col] for frame in respondent_frames], ignore_index=True)
                for col in cols
            }
        )
        export_microdata(
            respondents=respondents,
            microdata_path=microdata_output_path,
            indicator_labels=indicator_labels,
            demographic_labels=demographic_labels,
        )

    wide = pd.DataFrame(output_records).sort_values("year").reset_index(drop=True)
    # Keep deterministic column order: year followed by indicator_ids present
    ordered_cols = ["year"] + [ind for ind in indicator_ids if ind in wide.columns]
    wide = wide[ordered_cols]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wide.to_csv(output_path, index=False)
    try:
        rel_output = output_path.resolve().relative_to(REPO_ROOT)
    except ValueError:
        rel_output = output_path
    print(f"Wrote wide harmonised table to {rel_output}")

    if long_output_path:
        long_df = pd.DataFrame(long_records)
        long_output_path.parent.mkdir(parents=True, exist_ok=True)
        long_df.to_csv(long_output_path, index=False)
        try:
            rel_long = long_output_path.resolve().relative_to(REPO_ROOT)
        except ValueError:
            rel_long = long_output_path
        print(f"Wrote long harmonised table to {rel_long}")

    return wide


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate harmonised FinScope respondent Parquet (OneDrive) and wave summaries."
    )
    parser.add_argument(
        "--mapping-file",
        default=REPO_ROOT / "mappings" / "harmonised_questions.csv",
        type=Path,
        help="CSV with per-year indicator mapping instructions.",
    )
    parser.add_argument(
        "--demographics-file",
        default=REPO_ROOT / "mappings" / "harmonised_demographics.csv",
        type=Path,
        help="CSV with per-year core demographic mapping instructions.",
    )
    parser.add_argument(
        "--weights-file",
        default=REPO_ROOT / "mappings" / "year_weights.csv",
        type=Path,
        help="CSV mapping survey year to person/household weight and ID variables.",
    )
    parser.add_argument(
        "--output",
        default=REPO_ROOT / "outputs" / "finscope_harmonised.csv",
        type=Path,
        help="Path for the wide wave-level harmonised summary CSV.",
    )
    parser.add_argument(
        "--long-output",
        type=Path,
        default=None,
        help="Optional path for a long-format wave summary CSV.",
    )
    parser.add_argument(
        "--microdata-output",
        type=Path,
        default=None,
        help=(
            "Destination Parquet path for private respondent-level microdata. "
            "Defaults to $FINSCOPE_ROOT/harmonised/finscope_harmonised_respondents.parquet."
        ),
    )
    parser.add_argument(
        "--skip-microdata",
        action="store_true",
        help="Skip exporting the respondent-level Parquet file (e.g. for dry runs).",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    microdata_path: Optional[Path] = None
    if not args.skip_microdata:
        microdata_path = (
            args.microdata_output
            if args.microdata_output is not None
            else get_harmonised_dir() / DEFAULT_MICRODATA_FILENAME
        )

    harmonise(
        mapping_path=args.mapping_file,
        weights_path=args.weights_file,
        output_path=args.output,
        long_output_path=args.long_output,
        demographics_path=args.demographics_file,
        microdata_output_path=microdata_path,
    )


if __name__ == "__main__":
    main()
