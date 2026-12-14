---
layout: default
title: Code explained
nav_order: 2
description: "How the crosswalk and harmonisation pipeline produce the published wave-level series."
---

# Code explained

## Canonical crosswalk (`mappings/`)

All cross-wave harmonisation rules live in three CSV lookup tables under `mappings/`. Any FinScope project—including [`template-project-FinScope`](https://github.com/SU-CHF/template-project-FinScope)—can pull these files directly from GitHub:

- `mappings/harmonised_questions.csv` — one row per `(indicator_id, year)` with explicit `status` (`mapped` or `not_available`), source column/prefix specification, qualifying positive codes, aggregation (`single`, `any`, `all`), unified `missing_policy=exclude`, optional `missing_codes` (e.g., Don't know codes on housing tenure), optional `screen_field`/`screen_zero_codes` for verified structural skips, `break_flag` for known comparability breaks, and notes.
- `mappings/harmonised_demographics.csv` — one row per `(variable_id, year)` for core respondent demographics (`age`, `gender`, `province`, `urban_rural`), specifying `value_type` (`numeric`, `numeric_from_label`, or `categorical`), JSON `recode_map`, and `missing_codes`.
- `mappings/year_weights.csv` — survey-wave metadata recording `person_weight_var`, `household_weight_var` (2014 onward), and `respondent_id_var`.

## Public wave-level files

The pipeline recodes survey responses using the crosswalk, then computes wave-level estimates from those recoded responses.

- `docs/public_data/finscope_harmonised.csv` (copied from `outputs/finscope_harmonised.csv`) — wide table with one row per survey year and person-weighted adult shares for each harmonised indicator.
- `docs/public_data/finscope_harmonised_long.csv` (copied from `outputs/finscope_harmonised_long.csv`) — long-format wave summary with both weighted and unweighted yearly shares, item response counts (`n_valid`, `n_total`, `n_missing`), and `break_flag`.
- `docs/assets/data/harmonised-summary.json` — JSON powering the interactive chart on the homepage.

## Directory overview

- `mappings/` — canonical public crosswalk CSVs.
- `scripts/` — Python pipeline (`harmonise.py`, `build_homepage_summary.py`, `summary_table.py`).
- `docs/` — Jekyll documentation site, harmonisation notes, and public aggregate data.
- `tests/` — unit tests covering crosswalk rules, demographic recoding, and published summaries.

For R tools, survey codebooks, and questionnaires, see [`template-project-FinScope`](https://github.com/SU-CHF/template-project-FinScope).

## Running the pipeline locally

To reproduce the estimates, you need access to the FinScope Consumer South Africa Stata extracts. The [repository README](https://github.com/SU-CHF/harmonise-finscope#prerequisites) covers setup, configuration, and the commands to run the pipeline and tests.
