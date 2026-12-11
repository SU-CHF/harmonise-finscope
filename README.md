# Harmonise FinScope

This repository is the **source of truth for cross-wave FinScope Consumer South Africa harmonisation** at the Centre for Household Finance (CHF). It maintains the canonical public crosswalk, produces the private respondent-level harmonised dataset on CHF OneDrive, and publishes wave-level aggregate time series and documentation.

> **Working directly with raw FinScope waves?** Use [`template-project-FinScope`](https://github.com/SU-CHF/template-project-FinScope), which houses the raw-wave R loaders, committed Stata codebooks, and reviewed questionnaire Markdown, and can pull this repository's canonical crosswalk or load the OneDrive harmonised Parquet directly.

## What this repository produces

1. **Canonical public crosswalk (`mappings/`)** — machine-readable CSV lookup tables (`harmonised_questions.csv`, `harmonised_demographics.csv`, `year_weights.csv`) that any FinScope repository can pull directly.
2. **Private respondent-level microdata (OneDrive)** — a pooled Parquet dataset (`$FINSCOPE_ROOT/harmonised/finscope_harmonised_respondents.parquet`) containing `survey_year`, `wave_row_id` (1-based raw row index for lossless joins back to `FS_{year}.dta`), `respondent_id`, `person_weight`, `household_weight`, harmonised core demographics (`age`, `gender`, `province`, `urban_rural`), and all harmonised indicators, accompanied by `harmonised_metadata.json` and `codebook.csv`. **Respondent microdata is never committed to this repository.**
3. **Public wave-level series (`docs/`)** — weighted yearly aggregate indicators published via GitHub Pages (`docs/public_data/finscope_harmonised.csv`, `docs/public_data/finscope_harmonised_long.csv` with item response counts `n_valid`/`n_total` and structural break flags, and `docs/assets/data/harmonised-summary.json`), computed directly from the same harmonised respondent frames.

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

1. Python ≥ 3.10 with dependencies in `requirements.txt` (`pandas`, `numpy`, `pyreadstat`, `pyarrow`, `python-dotenv`).
2. Copy `.env.example` to `.env` and set `FINSCOPE_ROOT` to the FinScope folder on CHF OneDrive (containing `dta/`, `sav/`, `excel/`, `questionnaires/`):

   ```text
   FINSCOPE_ROOT=/absolute/path/to/OneDrive/data/finscope
   ```

## Workflow

1. **Review or extend the crosswalk**
   - Edit `mappings/harmonised_questions.csv` for binary indicators, `mappings/harmonised_demographics.csv` for core demographics, or `mappings/year_weights.csv` for wave weights and native IDs.
   - Record questionnaire quirks and comparability decisions in `docs/harmonisation_notes.md`.

2. **Run the harmonisation pipeline**
   ```bash
   make harmonise
   ```
   This reads all mapped waves from `$FINSCOPE_ROOT/dta/FS_{year}.dta`, writes the private respondent-level Parquet + `harmonised_metadata.json` + `codebook.csv` to `$FINSCOPE_ROOT/harmonised/`, and refreshes the public wave-level CSV/JSON under `outputs/` and `docs/`.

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

All harmonised outputs are derived from the **FinScope Consumer South Africa** surveys by **FinMark Trust**. Anyone using these series or the internal harmonised microdata must acknowledge **FinMark Trust** and **FinScope** as the source of the data.
