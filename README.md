# Harmonise FinScope

This repository contains the code and survey-wave mappings used to harmonise FinScope Consumer South Africa indicators. The [project website](https://su-chf.github.io/harmonise-finscope/) provides downloadable wave-level estimates, an interactive chart, and notes on comparability across waves.

For R tools, survey codebooks, and questionnaires, see [`template-project-FinScope`](https://github.com/SU-CHF/template-project-FinScope).

## What this repository produces

1. **Crosswalk (`mappings/`)** — CSVs that define how to recode indicators and demographics and which survey weights to use in each wave.
2. **Public wave-level series (`docs/`)** — the wide CSV provides weighted yearly estimates. The long CSV also includes unweighted estimates, item response counts, and flags for changes in survey wording or design. The homepage chart uses the summary JSON.
3. **Respondent-level export** — users with access to the source extracts can generate a Parquet file with harmonised indicators, demographics, survey weights, and row identifiers, plus a metadata JSON and codebook. Keep respondent-level data out of the repository and website.

## Project layout

```text
mappings/        # Canonical public crosswalk CSVs (indicators, demographics, weights/IDs)
scripts/         # Harmonisation pipeline and public summary builders
docs/            # GitHub Pages documentation site and public aggregate CSV/JSON
outputs/         # Local wave-level summary CSVs (gitignored)
tests/           # Unit tests for crosswalk rules, demographics, and Parquet export
utils.py         # FINSCOPE_ROOT path helpers and Stata/SPSS loaders
```

## Prerequisites

1. Python ≥ 3.10. Install dependencies with `python -m pip install -r requirements.txt`.
2. Access to the FinScope Consumer South Africa Stata extracts (`dta/FS_{year}.dta`). Copy `.env.example` to `.env` and set `FINSCOPE_ROOT` to the directory containing `dta/`.

   ```text
   FINSCOPE_ROOT=/path/to/finscope
   ```

## Workflow

1. **Review or extend the crosswalk**
   - Edit `mappings/harmonised_questions.csv` for binary indicators, `mappings/harmonised_demographics.csv` for core demographics, or `mappings/year_weights.csv` for wave weights and native IDs.
   - Record questionnaire quirks and comparability decisions in `docs/harmonisation_notes.md`.

2. **Run the harmonisation pipeline**
   ```bash
   make harmonise
   ```
   This refreshes the wave-level CSVs in `outputs/` and `docs/public_data/`, and the chart JSON in `docs/assets/data/`. The default location for the respondent-level export (`finscope_harmonised_respondents.parquet`, `harmonised_metadata.json`, and `codebook.csv`) is `$FINSCOPE_ROOT/harmonised/`. Set `FINSCOPE_HARMONISED_ROOT` in `.env` to use a different directory.

3. **Run tests and inspect summaries**
   ```bash
   make test
   make summary
   ```

## Pulling the crosswalk from another repository

Other FinScope projects (such as `template-project-FinScope`) can fetch the canonical CSVs directly from GitHub, pinning a tag or commit SHA for reproducible analyses:

```text
https://raw.githubusercontent.com/SU-CHF/harmonise-finscope/<ref>/mappings/harmonised_questions.csv
https://raw.githubusercontent.com/SU-CHF/harmonise-finscope/<ref>/mappings/harmonised_demographics.csv
https://raw.githubusercontent.com/SU-CHF/harmonise-finscope/<ref>/mappings/year_weights.csv
```

## Data source and terms of use

All harmonised outputs are derived from the **FinScope Consumer South Africa** surveys by **FinMark Trust**. Acknowledge **FinMark Trust** and **FinScope** as the source when reusing the data.
