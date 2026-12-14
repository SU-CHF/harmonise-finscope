---
layout: default
title: Notes
nav_order: 3
description: "Notes on harmonisation across waves."
---

# Harmonisation notes

Living document capturing contextual checks, questionnaire quirks, and modelling decisions made while harmonising FinScope Consumer South Africa survey waves (`2006–2019` and `2021`). See also the [Data Dictionary](data_dictionary) for the full indicator inventory and structural-break table, and [Scope & Limits](feasibility_notes) for outcomes that are not harmonised across waves.

## General Notes

- **Canonical crosswalk:** Variable names, response scales, and skip patterns shift across waves, so every indicator rule is declared year by year in `mappings/harmonised_questions.csv` and reused across both `harmonise-finscope` (Python) and `template-project-FinScope` (R).
- **Weights:** Weighted outputs use the wave-specific benchmarked adult person weight (`person_weight_var` in `mappings/year_weights.csv`). The 2005 wave lacks benchmark weights and is excluded from the harmonised weighted series. Household weights (`household_weight_var`) are retained in the private OneDrive Parquet from `2014` onward.
- **Survey providers:** Provider changes introduce known instrument breaks—Research Surveys (`2006`), Ask Afrika (`2011`, weight renamed `WEIGHT`), and TNS (`2012`). Known breaks are tagged in `break_flag` in both the crosswalk and `docs/public_data/finscope_harmonised_long.csv`.
- **2015 empty rows:** `FS_2015.dta` contains `6,713` raw rows of which the first `1,713` rows (rows `1–1713`) are completely empty across every variable (`0` non-NA cells). `scripts/harmonise.py` drops all completely empty rows before computing microdata and summary statistics—leaving exactly `5,000` valid respondents—while preserving the original 1-based `wave_row_id` (`1714–6713`) for lossless joins back to `FS_2015.dta`.
- **Missing-value policy:** All mapped indicators use `missing_policy=exclude`, excluding true item non-response from denominators. Explicit *"Don't know"* / *"Not applicable"* codes on direct questions and exhaustive partitions are also excluded via `missing_codes` in `mappings/harmonised_questions.csv`. On multi-product financial usage grids (`QP1`, `QB1`, `B1`, `Q25`, `F7`, `I1`, `H1`/`H3a`, `J1`), grid *"Don't know [what this product is]"* responses are treated as `0` (non-holding), matching FinScope reporting conventions so unfamiliarity with a financial product does not remove respondents from the denominator. Where a follow-up item is structurally skipped for screened-out respondents (`mashonisa_borrowing` in `2015` and `2021`), `screen_field` and `screen_zero_codes` code screened-out respondents as `0` while genuine non-response remains `NA`. Exact response counts (`n_valid`, `n_total`, `n_missing`) are published in `docs/public_data/finscope_harmonised_long.csv`.

## Measures

### Funeral Insurance (`funeral_insurance`)
- Treated as any funeral policy currently held in the respondent's own name (excluding burial societies), consolidating multiple funeral product channels within each wave.
- `2008` adds *"don't know what the product is"* response options; these are treated as non-ownership across the product grid.
- `2009` precedes the product table with a direct question on funeral coverage and payer before reverting to the grid in later waves.
- `2010` uses a four-point response scale where code `4` indicates *"Have now"*.
- `2011` (`break_flag = scale_break`): Ask Afrika shifts to explicit *"Have it in my name"* (`2`) vs *"Covered by somebody else"*.
- `2019` and `2021` use the `i1_`/`I1_` grid (`3 = Have it in my name`, `4 = Covered by somebody else` excluded).

### Burial Society Membership (`burial_society`)
- `2007` (`break_flag = wording_break`): Places burial society at the top of the funeral block and omits the usual *"not AVBOB"* qualifier (`18.5% → 29.0%`).
- `2011` (`break_flag = scale_break`) and `2012` (`break_flag = provider_break`): Reflect the Ask Afrika scale change and TNS redesign (`12.1% → 24.4%`).
- `2019` presents both `C7_3` (social-group membership) and `i1_10` (funeral product grid); `i1_10 = 3` (*Have it in my name*) is used to stay aligned with the funeral block.
- `2021` (`break_flag = routing_break`): The 2021 CAPI script adds an autofill rule setting `I1_10 = 3` (*Have it in my name*) whenever a respondent belongs to a burial society in `C7_3`. All `1,052` respondents with `C7_3 = 1` are coded `I1_10 = 3` (whereas in 2019, many `C7_3 = 1` respondents answered `4 = Covered by somebody else` or `1 = Never had`). This raises own-name membership from `18.3%` to `28.9%` while *"Covered by somebody else"* drops from `18.2%` to `4.6%` (total coverage remains ~34–36%).

### Life Insurance (`life_insurance`)
- `2006` stores life and funeral insurance in a single product block; `2007` dedicates a separate section to life products.
- `2010` relies on `Q151_M`, which omits the *"covered by somebody else"* option.
- `2011` (`break_flag = scale_break`): Introduces explicit own-name vs covered-by-someone-else response options.
- `2019` has `28` raw `NA` values in `H3a_13`, which are excluded under `missing_policy=exclude` (`n_valid = 4,941 / 4,969`). `2021` retains the 2019 own-name definition (`H3a_13 = 3`).

### Bank Account In Own Name (`bank_account_own_name`)
- `2006–2011`: No single ownership screener; combines *"Have now"* across bank product items (`QP1`/`QB1`/`B1`/`Q25`). `2010` uses a five-point scale (`4 = Have now`).
- `2012+` (`break_flag = instrument_break`): Switches to a single direct binary question (`Q174_`/`F1 = 1`), producing a visible level jump (`47.3% → 63.2%`). Explicit *"Don't know"* codes (`3` in `2012–2018`, `99` in `2019`, `999` in `2021`) are excluded via `missing_codes`.

### Home Has Electricity (`electricity_access`)
- Direct household electricity questions appear from `2012` onward (`Q106_`, `A5`, `M10A`/`M10a`; `break_flag = instrument_break` in `2012`).
- Earlier retained observations use LSM / household-item electricity indicators (`2006`, `2008–2009`).
- `2007` (electric stove ownership `Q204_M`), `2010` (primary cooking fuel `Q333_`), and `2011` (primary cooking fuel `Q89_`) are marked `not_available` because cooking fuel and appliance ownership do not measure electricity access.

### Housing Tenure (`housing_tenure_*`, `housing_owner_*`)
- Published on the strictly comparable subset of waves (`2012–2014` and `2016–2021`) using the identical six-code household tenure question (`Q103_`, `A2a`, `M11`):
  1. `housing_owner_mortgage` (*Adults living in a mortgaged home*, code `1`)
  2. `housing_owner_outright` (*Adults living in an outright-owned home*, code `2`)
  3. `housing_tenure_renter` (*Adults living in a rented home*, code `3`)
  4. `housing_tenure_rent_free` (*Adults living in a rent-free home*, code `4`)
  5. `housing_tenure_other` (*Adults living in other tenure*, code `5` in `2012–2018`, `96` in `2019`, `996` in `2021`)
  - Plus `housing_tenure_owner` (*Adults living in an owned home*, codes `1|2`, strictly equal to `housing_owner_mortgage + housing_owner_outright`).
- **"Don't know" handling:** DK codes (`6` in `2012–2014, 2016, 2018`; `21` in `2017`; `99` in `2019`; `999` in `2021`) are excluded via `missing_codes` so the five mutually exclusive substantive categories sum to `100.0%` in every mapped wave (`n_valid` is reported in `finscope_harmonised_long.csv`).
- **Excluded waves:** `2006–2009` lack mortgage/outright/rent-free categories; `2010–2011` reword ownership as *"Bought..."* and split out RDP, government-subsidised, tribal-land, and inherited housing; and `2015` (`A2`) adds separate RDP (`7`, `10.5%`) and extended-RDP (`8`, `1.7%`) categories that pull ~12 percentage points out of outright ownership relative to adjacent waves. All of `2006–2011` and `2015` are therefore marked `not_available`.
- **Weighting & labelling:** Public series use `person_weight` and are labelled as shares of **adults** living in each dwelling tenure type (see `household_weight` in the OneDrive Parquet for `2014–2021` household-level estimates).
- **2019 → 2021 shift:** `M11` wording is identical between `2019` and `2021`, yet rent-free occupancy falls from `26.8%` to `14.9%` while outright ownership rises from `52.3%` to `61.1%` and `Other` rises from `0.5%` to `3.1%`; interpret the two-year pandemic gap with caution.

### Stokvel Membership (`stokvel_membership`)
- `2006–2011` classify stokvels in the investment/savings product grid (`Q67BT`, `Q162_F`, `Q193_G`, `Q202_I`, `Q65_15`).
- `2012+` (`break_flag = instrument_break`) move stokvels into the social-group membership module (`Q114_D`, `A7_2`/`A7_4`, `C7_2`).

### Credit Card (`credit_card`)
- Ownership uses the staged bank product grids; in `2010` code `4` indicates *"Have now"* while other waves use code `3`.

### Home Loan (`home_loan`)
- `2006–2007` split purchase and renovation home-loan questions; both are combined with `any`.
- `2008–2010` (`break_flag = wording_restriction`): Question wording is restricted to home loans *"from one of the big banks"*.

### Borrowed From Mashonisa / Loan Shark (`mashonisa_borrowing`)
- `2006–2010` product grids ask about current borrowing (*"Borrowing now"* = `3`); `2011` uses binary yes/no (`Q36_4 = 1`).
- `2012+` (`break_flag = instrument_break`) switch to past-12-months borrowing (`Q192_D`, `G3_04`/`G3_4`/`G3_6 = 1`).
- **Structural skip handling:** In `2015` (`G3_04`) and `2021` (`G3_6`), respondents screened out by the borrowing-status screener have `NA` in `G3`; cross-checks against the screener confirm exact alignment:
  - `2015`: all `4,369` `G3_04` NAs correspond to `G1_5 = 1` (*None of these*) → coded `0` via `screen_field=G1_5, screen_zero_codes=1` (`n_valid = 5,000 / 5,000`).
  - `2021` (`break_flag = routing_break`): `2,139` of `2,451` `G3_6` NAs correspond to `G2_6 = 1` (*None of these*) → coded `0` via `screen_field=G2_6, screen_zero_codes=1`, while the remaining `312` correspond to `G2_7 = 1` (*Don't know*) and remain `NA` (`n_valid = 5,352 / 5,664`). Additionally, the `2021` `G1`/`G2` debt autofill routed `3,213` respondents into `G3` (vs `631` in `2015`), contributing alongside potential COVID-era borrowing shifts to the `1.9% → 8.1%` jump.

### Retirement Annuity / Provident / Pension (`retirement_product`)
- Combines the three product types via `any` across `2006–2014` and `2016–2021` (`2015` marked `not_available`).
- `2006–2010` use code `3 = Have now`; `2011+` use code `2 = Have now`.

### Food Insecurity (“Often Went Without Food”, `food_insecurity_often`)
- Afrobarometer frequency scale (`1 = Often`) in `2006–2010`, `2012–2014`, and `2016–2018`.
- `2011` (`Q112_1`) replaces the frequency scale with a binary yes/no item and is marked `not_available`. The comparable frequency item is also absent in `2015`, `2019`, and `2021` (`not_available`).

### Current Formal Vehicle Finance (`vehicle_finance_current`)
- Current formal bank or dealer vehicle loan/finance (`code 3 = Have now / Borrowing now`) across all 15 waves (`2006–2019` and `2021`).

### Household Motor Vehicle Ownership (`household_vehicle_ownership`)
- Measures the **share of South African adults living in a household with a motor vehicle** (weighted by `person_weight`; `household_weight` is available in the OneDrive Parquet from `2014` onward).
- `2006–2009`: LSM household items (*"One or more motor vehicles"*, `Q196AF`, `Q204_AD`, `Q221_AF`, `Q229_AG`).
- `2010–2011` (`break_flag = wording_break` in `2010`): Reworded to *"There is a motor vehicle in our household"* (`Q229_AK`, `Q123_24`; four unlabelled `0`s in `2010` excluded via `missing_codes`).
- `2012`, `2014`, `2016–2018` (`break_flag = wording_break` in `2012`): LSM item narrowed to *"Motor car"* (`Q301_Y`, `M5_25`). `2013` and `2015` omit the LSM source item (`not_available`).
- `2019` (`not_available`): In the 2019 microdata (`FS_2019.dta`/`.sav`), `LSM_25` (labelled *"Motor car"*) appears shifted by one column relative to the questionnaire items—yielding `9.2%` and diverging from the `H1_1` consistency check, whereas `LSM_24` (labelled *"Dishwashing machine"*) aligns with `H1_1` (`27.3%`). Because of this column-label misalignment, `2019` is marked `not_available`.
- `2021` (`break_flag = wording_break`): Direct household item `M8A_7` (*"Do you or anyone who lives in this household have a motor vehicle/s i.e. car, bakkie, SUV/4x4, Minivan/Combi, van"*).

### Personal Motor Vehicle Ownership (`personal_vehicle_ownership`)
- Sparse series covering the six waves where personal vehicle ownership is directly asked (`2006`, `2008–2009`, `2018–2019`, and `2021`; `2007` and `2010–2017` marked `not_available`).
- `2006` (`Q123B`) and `2008–2009` (`Q159_B`, `Q172_B`): *"Assets owned / currently have — Vehicle or car"* (`12.9%–14.2%`).
- `2018–2021` (`break_flag = instrument_break` in `2018`): Personal asset-ownership module asking whether respondents *"personally own or are personally paying off"* a motor car (`2018 H0c_1`, `10.8%`) or motor vehicle (`2019`/`2021 H1_1`, `7.5%–7.8%`).
