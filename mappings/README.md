# Canonical FinScope Crosswalk

These CSV files are the single source of truth for cross-wave FinScope Consumer South Africa harmonisation rules. They contain metadata only (no respondent data) and are intended to be pulled directly by downstream repositories such as [`template-project-FinScope`](https://github.com/SU-CHF/template-project-FinScope).

## Files

- `harmonised_questions.csv`: Year-by-year mapping rules for binary harmonised indicators (`indicator_id`, `indicator_label`, `year`, `status`, `field_type`, `field`, `positive_codes`, `aggregation`, `exclude_fields`, `missing_policy`, `missing_codes`, `screen_field`, `screen_zero_codes`, `break_flag`, `notes`). All mapped indicators use `missing_policy=exclude`, with explicit `missing_codes` for item non-response (e.g., Don't know on housing tenure) and `screen_field`/`screen_zero_codes` for documented structural skips.
- `harmonised_demographics.csv`: Year-by-year mapping and recode rules for core respondent demographics (`age`, `gender`, `province`, `urban_rural`).
- `year_weights.csv`: Person weight, household weight (where available), and native respondent ID column per survey wave.

## Pulling from another repository

Pin to a tag or commit SHA for reproducible analyses, or pull from `main` for the latest rules:

```text
https://raw.githubusercontent.com/SU-CHF/harmonise-finscope/<ref>/mappings/harmonised_questions.csv
https://raw.githubusercontent.com/SU-CHF/harmonise-finscope/<ref>/mappings/harmonised_demographics.csv
https://raw.githubusercontent.com/SU-CHF/harmonise-finscope/<ref>/mappings/year_weights.csv
```
