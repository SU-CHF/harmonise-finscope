---
layout: default
title: Scope & Limits
nav_order: 4
description: "Household-finance topics in FinScope that are not harmonised into cross-wave time series."
---

# Scope & Unavailable Outcomes

Not every household-finance topic in the FinScope Consumer South Africa surveys can be harmonised into a comparable cross-wave time series. This page documents key outcomes that are excluded from the harmonised dataset—either because the survey does not measure them or because the underlying questions appear only in non-comparable, wave-specific modules. Where raw modules exist, CHF members can load individual waves via [`template-project-FinScope`](https://github.com/SU-CHF/template-project-FinScope) and join them onto the internal respondent-level dataset on `(survey_year, wave_row_id)`.

## Intrahousehold asset division

FinScope does not observe how household assets are divided following divorce or inheritance. Selected waves record marital status, inheritance income, or whether a dwelling was inherited (e.g., 2011), but none identifies asset ownership shares across household members or the terms of a divorce settlement.

## Imputed rent

Owner-occupiers are not asked the market rent their dwelling could command, and housing expenditure items in later waves combine rent with rates and levies. Imputed rent therefore cannot be constructed without unsupported assumptions. (For harmonised dwelling tenure status across `2012–2014` and `2016–2021`, see [Harmonisation notes](harmonisation_notes).)

## Financial literacy

FinScope does not contain a consistent cross-wave financial-literacy measure:
- `2006–2009`: multi-item battery of self-reported familiarity with selected financial terms.
- `2010–2018`: no general financial-literacy module.
- `2019`: objective inflation and interest questions (`L9` and `L10`), asked in that wave only.
- `2021`: omits the 2019 objective questions and includes only self-assessments on understanding financial contracts and fees.

Because these modules measure different constructs and do not overlap across waves, they are kept as wave-specific items in the raw survey files.

## Multiple insurance policies

Policy counts per individual appear only in three early waves with changing scope: `2006` counts current life policies only, whereas `2008–2009` record policy counts by insurance type (with funeral-policy counts in `2008`). From `2010` onward, questionnaires record whether a product category is held rather than the number of distinct policies. Counting distinct product categories or provider channels would conflate multi-channel holding with holding multiple policies, so policy counts remain wave-specific in the raw files.

## Multiple lives covered on a single policy

The `2015–2019` surveys ask how many people in total are covered under each funeral-cover channel held in the respondent's own name (e.g., `I2` in 2019), but do not assign policy identifiers or distinguish whether a respondent holds more than one policy within a channel. The `2021` funeral module omits covered-life counts altogether. As a result, the data cannot identify multiple lives covered *per distinct policy* across waves, and `I2` remains a wave-specific module in the raw files.
