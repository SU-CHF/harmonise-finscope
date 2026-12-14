---
layout: default
title: Data Dictionary
nav_order: 5
description: "Variable schemas, indicator coverage, and known structural breaks for public wave summaries and private respondent microdata."
---

# Data Dictionary & Comparability

This page documents the public wave-level datasets published on this site and the private respondent-level Parquet dataset stored on CHF OneDrive. Both are generated from the same respondent-level frames by [`scripts/harmonise.py`](https://github.com/SU-CHF/harmonise-finscope/blob/main/scripts/harmonise.py) using the canonical crosswalk in [`mappings/`](https://github.com/SU-CHF/harmonise-finscope/tree/main/mappings).

---

## 1. Public wave-level files

| File | Description |
|---|---|
| [`finscope_harmonised.csv`](public_data/finscope_harmonised.csv) | Wide table: one row per survey wave (`2006–2019, 2021`), one column per harmonised indicator containing the person-weighted adult share (`0` to `1`). Unavailable indicator-years are blank (`NA`). |
| [`finscope_harmonised_long.csv`](public_data/finscope_harmonised_long.csv) | Long (tidy) table containing both `weighted` and `unweighted` shares, exact item response counts (`n_valid`, `n_total`, `n_missing`), and `break_flag` for every mapped indicator-year. |

### Columns in `finscope_harmonised_long.csv`

| Column | Type | Description |
|---|---|---|
| `year` | integer | FinScope Consumer South Africa survey wave (`2006–2019, 2021`). |
| `indicator_id` | string | Stable machine-readable indicator identifier matching `mappings/harmonised_questions.csv`. |
| `indicator_label` | string | Human-readable label shown in tables and charts. |
| `value` | float | Share of valid respondents with indicator = `1` (between `0` and `1`). |
| `weighting` | string | `weighted` (using wave `person_weight`) or `unweighted`. |
| `n_valid` | integer | Number of respondents with non-missing indicator (and non-missing weight for `weighted` rows). |
| `n_total` | integer | Total valid respondents in the wave after dropping completely empty raw rows (`5,000` in 2015 after removing 1,713 leading blank rows). |
| `n_missing` | integer | `n_total - n_valid`. Non-zero where explicit Don't know / Not applicable codes are excluded (`missing_codes`) or where raw item non-response occurs (e.g., 28 rows in 2019 `life_insurance`). |
| `break_flag` | string | Machine-readable structural break tag when a known instrument, scale, wording, or routing break occurs in that wave (blank otherwise). |

---

## 2. Indicator inventory (`harmonised_questions.csv`)

All mapped indicators use `missing_policy=exclude` (true item missingness excluded from denominators) and are aggregated with benchmarked adult person weights (`person_weight`). Explicit "Don't know" / "Not applicable" / unlabelled non-response codes on direct questions and exhaustive partitions are excluded via `missing_codes`, whereas product-grid *"Don't know [what this product is]"* responses remain `0` (non-holding). Structural skips where non-borrowers are routed past a follow-up question (`mashonisa_borrowing` in 2015 and 2021) are explicitly coded as `0` via `screen_field` and `screen_zero_codes`.

| `indicator_id` | Label | Mapped waves | Excluded (`not_available`) | Notes |
|---|---|---|---|---|
| `bank_account_own_name` | Bank account in own name | 2006–2019, 2021 | — | Multi-product grid (2006–2011) → direct `F1` screener (2012+). |
| `burial_society` | Burial society membership | 2006–2019, 2021 | — | Own-name holding from funeral/product grid; see 2007, 2011, 2012, 2021 breaks. |
| `credit_card` | Has credit card | 2006–2019, 2021 | — | Currently held credit card. |
| `electricity_access` | Home has electricity | 2006, 2008–2009, 2012–2019, 2021 | 2007, 2010, 2011 | 2007 (electric stove) and 2010–2011 (cooking fuel) proxies excluded. |
| `food_insecurity_often` | Often went without food due to lack of money | 2006–2010, 2012–2014, 2016–2018 | 2011, 2015, 2019, 2021 | 2011 binary yes/no item excluded; frequency item absent in 2015, 2019, 2021. |
| `funeral_insurance` | Funeral insurance coverage | 2006–2019, 2021 | — | Any funeral policy held in own name excluding burial societies. |
| `home_loan` | Has home loan | 2006–2019, 2021 | — | Current mortgage/bond; restricted to "one of the big banks" in 2008–2010. |
| `housing_tenure_owner` | Adults living in an owned home | 2012–2014, 2016–2019, 2021 | 2006–2011, 2015 | Combined `housing_owner_mortgage + housing_owner_outright`; DK excluded. |
| `housing_owner_mortgage` | Adults living in a mortgaged home | 2012–2014, 2016–2019, 2021 | 2006–2011, 2015 | Code `1`; part of exhaustive 5-category partition summing to `1.0`. |
| `housing_owner_outright` | Adults living in an outright-owned home | 2012–2014, 2016–2019, 2021 | 2006–2011, 2015 | Code `2`; part of exhaustive 5-category partition summing to `1.0`. |
| `housing_tenure_renter` | Adults living in a rented home | 2012–2014, 2016–2019, 2021 | 2006–2011, 2015 | Code `3`; part of exhaustive 5-category partition summing to `1.0`. |
| `housing_tenure_rent_free` | Adults living in a rent-free home | 2012–2014, 2016–2019, 2021 | 2006–2011, 2015 | Code `4`; part of exhaustive 5-category partition summing to `1.0`. |
| `housing_tenure_other` | Adults living in other tenure | 2012–2014, 2016–2019, 2021 | 2006–2011, 2015 | Code `5`/`96`/`996`; part of exhaustive 5-category partition summing to `1.0`. |
| `life_insurance` | Life insurance coverage | 2006–2019, 2021 | — | Own-name life cover; 28 raw NAs excluded in 2019 (`n_valid = 4,941 / 4,969`). |
| `mashonisa_borrowing` | Borrowed from mashonisa or loan shark | 2006–2019, 2021 | — | Current borrowing (2006–2011) → past 12 months (2012+); structural skips coded as `0` in 2015 & 2021. |
| `retirement_product` | Has retirement annuity, provident, or pension fund | 2006–2014, 2016–2019, 2021 | 2015 | Any of RA, provident fund, or pension fund held now. |
| `stokvel_membership` | Membership of a stokvel | 2006–2019, 2021 | — | Investment product grid (2006–2011) → social group module (2012+). |
| `vehicle_finance_current` | Current formal vehicle finance | 2006–2019, 2021 | — | Current bank or dealer vehicle loan/finance. |
| `household_vehicle_ownership` | Adults living in a household with a motor vehicle | 2006–2012, 2014, 2016–2018, 2021 | 2013, 2015, 2019 | Household LSM motor-vehicle / motor-car item (`2006–2018`) and direct household question `M8A_7` (`2021`); `2019` excluded due to LSM column-label misalignment in `FS_2019`. |
| `personal_vehicle_ownership` | Personally owns a motor vehicle | 2006, 2008–2009, 2018–2019, 2021 | 2007, 2010–2017 | Assets-owned module (`2006`, `2008–2009`) and personal asset-ownership module (`2018–2021`, `H0c_1`/`H1_1`). |

> **Household-attribute weighting:** Public series for housing tenure and `household_vehicle_ownership` (as well as `electricity_access`) are weighted by `person_weight` and therefore measure the **share of South African adults** living in households with that attribute (consistent with every other series on this site). CHF members who require household-weighted estimates for `2014–2021` can compute them directly from the OneDrive Parquet using `household_weight`.

---

## 3. Known structural breaks

Treat cross-wave comparisons spanning the flagged waves below with caution. Every break listed here is encoded in `break_flag` in `mappings/harmonised_questions.csv` and `docs/public_data/finscope_harmonised_long.csv`.

| Wave(s) | Indicators affected | `break_flag` | Cause |
|---|---|---|---|
| `2007` | `burial_society` | `wording_break` | Burial society moved to the top of the funeral block and the usual *"not AVBOB"* qualifier was omitted (`18.5% → 29.0%`). |
| `2008–2010` | `home_loan` | `wording_restriction` | Question wording narrowed to home loans *"from one of the big banks"* rather than any lender. |
| `2010` | `household_vehicle_ownership` | `wording_break` | Reworded from *"One or more motor vehicles"* (`2006–2009`) to *"There is a motor vehicle in our household"* (`22.8% → 34.4%`). |
| `2011` | `funeral_insurance`, `life_insurance`, `burial_society` | `scale_break` | Provider change (Ask Afrika) and shift to explicit *"Have it in my name"* vs *"Covered by somebody else"* response options. |
| `2012` | `bank_account_own_name` | `instrument_break` | Replaced multi-product bank usage grid (`2006–2011`) with single direct screener `F1` (`47.3% → 63.2%`). |
| `2012` | `burial_society` | `provider_break` | Survey provider moved from Ask Afrika to TNS with redesigned funeral grid (`12.1% → 24.4%`). |
| `2012` | `electricity_access` | `instrument_break` | Switched from LSM / household-item electricity checks (`2006, 2008–2009`) to direct household electricity question (`A7`/`A5`/`M10a`). |
| `2012` | `household_vehicle_ownership` | `wording_break` | LSM item narrowed from *"motor vehicle"* (`2010–2011`) to *"Motor car"* (`29.8% → 24.2%`). |
| `2012` | `mashonisa_borrowing` | `instrument_break` | Shifted from current borrowing (`2006–2011`) to borrowing in the past 12 months (`G2`/`G3`). |
| `2012` | `stokvel_membership` | `instrument_break` | Moved from investment/savings product grid (`2006–2011`) into the social-groups module (`A12`/`A7`/`C7`). |
| `2018` | `personal_vehicle_ownership` | `instrument_break` | Resumed after an 8-year gap in the redesigned personal asset-ownership module (`H0c_1`/`H1_1`: *"personally own or paying off"*). |
| `2021` | `burial_society` | `routing_break` | 2021 CAPI script autofilled `I1_10 = 3` (*Have it in my name*) for all 1,052 respondents who reported burial-society membership in `C7_3`, shifting respondents out of code `4` (*Covered by somebody else*) (`18.3% → 28.9%`). |
| `2021` | `household_vehicle_ownership` | `wording_break` | Direct household motor-vehicle item (`M8A_7`: *"car, bakkie, SUV/4x4, Minivan/Combi, van"*) replaces earlier LSM *"Motor car"* item. |
| `2021` | `mashonisa_borrowing` | `routing_break` | 2021 `G1`/`G2` debt autofill routed a much larger share of respondents into `G3` (`3,213` vs `631` in 2015); `G2_6 = 1` (*None of these*) is coded `0` and `G2_7 = 1` (*Don't know*, 312 rows) is excluded (`1.9% → 8.1%`). |

---

## 4. Private respondent-level microdata (CHF OneDrive)

Stored at `$FINSCOPE_ROOT/harmonised/finscope_harmonised_respondents.parquet` (`65,654` rows across 15 waves, `2006–2019` and `2021`, accompanied by `harmonised_metadata.json` and `codebook.csv`). Never committed to Git.

| Column | Parquet dtype | Role | Description |
|---|---|---|---|
| `survey_year` | `Int32` | Key | Survey wave year (`2006–2019, 2021`). |
| `wave_row_id` | `Int32` | Key | 1-based row position in raw `FS_{year}.dta` for exact 1:1 joins back to raw wave variables (`1714–6713` in 2015 after dropping 1,713 leading empty rows). |
| `respondent_id` | `string` | Key | Native wave respondent identifier (`year_weights.csv`). |
| `person_weight` | `float64` | Weight | Benchmarked adult (16+) person weight. |
| `household_weight` | `float64` | Weight | Household weight (`2014–2021`; `NA` prior to 2014). |
| `age` | `Int16` | Demographic | Respondent age in years (`harmonised_demographics.csv`). |
| `gender` | `string` | Demographic | Harmonised gender (`Male`, `Female`). |
| `province` | `string` | Demographic | South African province (9 standard names). |
| `urban_rural` | `string` | Demographic | `Urban` or `Rural` (StatsSA GeoType). |
| *20 indicator columns* | `Int8` | Indicator | Nullable binary (`0`, `1`, or `NA`) matching the table in Section 2. |

---

## Data source & terms of use

All datasets are derived from the **FinScope Consumer South Africa** surveys conducted by **FinMark Trust**. Users must acknowledge **FinMark Trust** and **FinScope** as the source of the data. FinMark Trust does not review manuscripts, articles, drafts, or theses, and welcomes receiving copies of published work produced using FinScope data.
