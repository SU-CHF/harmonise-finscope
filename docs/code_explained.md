---
layout: default
title: Code explained
nav_order: 2
description: "How the crosswalk and harmonisation pipeline produce respondent microdata and public series."
---

# Code explained

## Canonical crosswalk (`mappings/`)

All cross-wave harmonisation rules live in three CSV lookup tables under `mappings/`. Any FinScope project—including [`template-project-FinScope`](https://github.com/SU-CHF/template-project-FinScope)—can pull these files directly from GitHub:

- `mappings/harmonised_questions.csv` — one row per `(indicator_id, year)` with explicit `status` (`mapped` or `not_available`), source column/prefix specification, qualifying positive codes, aggregation (`single`, `any`, `all`), unified `missing_policy=exclude`, optional `missing_codes` (e.g., Don't know codes on housing tenure), optional `screen_field`/`screen_zero_codes` for verified structural skips, `break_flag` for known comparability breaks, and notes.
- `mappings/harmonised_demographics.csv` — one row per `(variable_id, year)` for core respondent demographics (`age`, `gender`, `province`, `urban_rural`), specifying `value_type` (`numeric`, `numeric_from_label`, or `categorical`), JSON `recode_map`, and `missing_codes`.
- `mappings/year_weights.csv` — survey-wave metadata recording `person_weight_var`, `household_weight_var` (2014 onward), and `respondent_id_var`.

## Generated outputs

### Private respondent-level microdata (CHF OneDrive only)
Written to `$FINSCOPE_ROOT/harmonised/` (never committed to Git):

- `finscope_harmonised_respondents.parquet` — pooled respondent-level dataset across harmonised waves, containing:
  - Keys: `survey_year`, `wave_row_id` (1-based row position in `FS_{year}.dta` for exact 1:1 joins back to raw waves), and native `respondent_id`.
  - Weights: `person_weight` and `household_weight` (nullable before 2014).
  - Core demographics: `age`, `gender`, `province`, `urban_rural`.
  - Harmonised binary indicators (`0` / `1` / `NA`).
- `harmonised_metadata.json` — build timestamp, git commit SHA, wave row counts, and column inventory.
- `codebook.csv` — data dictionary for every column in the Parquet file.

### Public wave-level aggregates (GitHub & docs site)
Derived directly from the same respondent-level frames so public series and private microdata stay in lockstep:

- `docs/public_data/finscope_harmonised.csv` (copied from `outputs/finscope_harmonised.csv`) — wide table with one row per survey year and person-weighted adult shares for each harmonised indicator.
- `docs/public_data/finscope_harmonised_long.csv` (copied from `outputs/finscope_harmonised_long.csv`) — long-format wave summary with both weighted and unweighted yearly shares, item response counts (`n_valid`, `n_total`, `n_missing`), and `break_flag`.
- `docs/assets/data/harmonised-summary.json` — JSON powering the interactive chart on the homepage.

## Directory overview

- `mappings/` — canonical public crosswalk CSVs.
- `scripts/` — Python pipeline (`harmonise.py`, `build_homepage_summary.py`, `summary_table.py`).
- `docs/` — Jekyll documentation site, harmonisation notes, and public aggregate data.
- `tests/` — unit tests verifying crosswalk integrity, demographic recoding, and microdata/summary consistency.

For raw-wave inspection, committed Stata codebooks (`FS_2005`–`FS_2021`), and reviewed questionnaire Markdown, see [`template-project-FinScope`](https://github.com/SU-CHF/template-project-FinScope).

## Running the pipeline locally

### Prerequisites
- Python 3.10+ with `pandas`, `numpy`, `pyreadstat`, `pyarrow`, and `python-dotenv` (`pip install -r requirements.txt`).
- Access to the FinScope Consumer South Africa survey extracts (`FS_{year}.dta`) on CHF OneDrive.

### Configure data access
Copy `.env.example` to `.env` and set `FINSCOPE_ROOT` to the folder containing `dta/`, `sav/`, `excel/`, and `questionnaires/`:

```bash
cp .env.example .env
# Edit .env:
# FINSCOPE_ROOT=/absolute/path/to/OneDrive/data/finscope
```

### Run harmonisation and tests

```bash
make harmonise   # Exports OneDrive Parquet + refreshes public CSV/JSON
make test        # Runs unit test suite
make summary     # Prints wave-level weighted shares
```
