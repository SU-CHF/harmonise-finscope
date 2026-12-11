---
layout: default
title: Feasibility & Limits
nav_order: 4
description: "Why some requested household-finance outcomes cannot be represented as continuous cross-wave FinScope time series."
---

# Feasibility & Scope Limits

These notes record why several household-finance outcomes investigated during the FinScope Consumer South Africa harmonisation expansion cannot be represented as complete, comparable cross-wave time series, and where partial or wave-specific modules exist in the raw survey files (see [`template-project-FinScope`](https://github.com/SU-CHF/template-project-FinScope) for year-specific codebooks and questionnaires).

## Intrahousehold asset division

The FinScope surveys do not observe how household assets are divided following divorce or inheritance. Selected waves record marital status, inheritance income, or whether a dwelling was inherited (e.g., 2011), but none identifies the assets allocated to each household member, ownership shares before and after a transition, or the terms of a divorce settlement. These fields therefore cannot support an intrahousehold asset-division series.

## Housing tenure and imputed rent

Housing tenure is harmonised on the clean, strictly comparable subset of waves (`2012–2014` and `2016–2021`) as an exhaustive five-category partition of adults' dwelling tenure (`housing_owner_mortgage`, `housing_owner_outright`, `housing_tenure_renter`, `housing_tenure_rent_free`, `housing_tenure_other`, plus combined `housing_tenure_owner`). Earlier waves (`2006–2009`) lack mortgage/outright/rent-free categories; `2010–2011` reword ownership as *"Bought..."* and split out RDP, government-subsidised, tribal-land, and inherited housing; and `2015` splits out RDP and extended-RDP codes (`7–8`), pulling ~12 percentage points out of outright ownership relative to adjacent waves. Those waves are marked `not_available` rather than silently pooled across incompatible instruments.

**Imputed rent** is not available in FinScope: owner-occupiers are not asked the market rent their dwelling could command, and expenditure items in later waves combine rent with rates and levies. Those amounts cannot be treated as either pure rent or imputed rent without unsupported assumptions.

## Vehicle ownership

Personal vehicle ownership is observed directly only in sparse waves (`2006`, `2008–2009`, `2018–2019`, and `2021` via `H1_1`). Intervening waves contain household-level motor-vehicle items (LSM amenities) or lifestyle questions about pre-owned/exotic vehicles. Because these differ in unit of observation (household vs individual) and coverage, they are not combined into a single continuous ownership series. **Current formal bank or dealer vehicle finance** (`vehicle_finance_current`) is observed consistently across `2006–2021` and is harmonised instead. Researchers needing wave-specific personal or household vehicle items can extract them from the raw waves using `template-project-FinScope`.

## Financial literacy

FinScope does not contain a consistent cross-wave financial-literacy measure:
- `2006–2009` ask respondents whether they understand selected financial terms (self-reported knowledge).
- `2010–2018` contain no comparable general financial-literacy module.
- `2019` introduces objective inflation and interest questions (`L9` and `L10`).
- `2021` omits the 2019 objective questions and includes only self-assessments about understanding financial contracts and fees.

Because self-reported familiarity and objective test items measure different constructs and appear in non-overlapping waves, they cannot form a continuous financial-literacy time series.

## Multiple insurance policies

Policy counts per individual are available only in selected early modules: `2006` counts current life policies, and `2008–2009` record policy counts by insurance type (with funeral-policy counts in `2008`). From `2010` onward, waves record whether each product category is held, not the number of distinct policies held by the respondent. Counting distinct product categories or provider channels would conflate multi-channel holding with multiple policies and is therefore not used as a substitute.

## Multiple lives covered on a single policy

The `2015–2019` surveys ask how many people in total are covered under each type of funeral cover held in the respondent's own name (e.g., `I2` in 2019), but they do not assign policy identifiers or distinguish whether a respondent holds more than one policy within a channel. The `2021` funeral module retains product holding and provider questions but omits the number of people covered. As a result, the data cannot establish multi-life coverage per distinct policy or support a full `2006–2021` time series. The harmonised funeral, burial-society, and life-insurance series track own-name holding across waves.
