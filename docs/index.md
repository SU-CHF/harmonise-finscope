---
layout: default
title: Home
nav_order: 1
description: "Overview of the Harmonise FinScope documentation."
permalink: /
---

# FinScope Harmonisation
{: .fs-9 }

This dataset provides consistent time series assembled from the FinScope Consumer South Africa surveys. Variable definitions and weighting have been harmonized across survey waves to enable reliable time-series analysis of financial behaviors among South African adults. Both code and data are available for reuse.
{: .fs-5 .fw-300 }

[Download the data](public_data/finscope_harmonised.csv){: .btn .btn-primary .fs-5 .mb-4 .mb-md-0 .mr-2 } [Explore the code](https://github.com/SU-CHF/harmonise-finscope){: .btn .fs-5 .mb-4 .mb-md-0 }

---

<div class="chart-panel">
  <div class="chart-controls">
    <strong class="chart-controls__title">The data includes:</strong>
    <div id="measure-selector" class="chart-controls__options"></div>
  </div>
  <div class="chart-visual">
    <p id="chart-status" class="chart-status" role="status"></p>
    <canvas id="harmonised-chart" data-source="{{ '/assets/data/harmonised-summary.json' | relative_url }}"></canvas>
  </div>
  <p class="chart-footnote">Dashed segments and hollow diamond markers indicate documented survey breaks or wording restrictions (hover for details; see <a href="data_dictionary">Data Dictionary</a>).</p>
</div>

<style>
.chart-panel {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  margin-top: 1.5rem;
}
.chart-controls {
  border: 1px solid var(--nav-border-color);
  border-radius: 0.375rem;
  padding: 1rem;
  width: 100%;
}
.chart-controls__title {
  display: block;
  margin-bottom: 0.75rem;
}
.chart-controls__options {
  display: grid;
  gap: 0.5rem;
  grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr));
}
.measure-option {
  display: flex;
  align-items: flex-start;
  gap: 0.5rem;
  font-size: 0.9rem;
}
.measure-option input[type="checkbox"] {
  margin-top: 0.15rem;
}
.chart-visual {
  position: relative;
  border: 1px solid var(--nav-border-color);
  border-radius: 0.375rem;
  padding: 1rem;
  min-height: 20rem;
  height: clamp(20rem, 50vw, 28rem);
}
.chart-status {
  position: absolute;
  top: 1rem;
  left: 1rem;
  margin: 0;
  font-size: 0.9rem;
  color: var(--color-text-muted);
  background-color: var(--body-background-color, #fff);
  padding: 0.25rem 0.5rem;
  border-radius: 0.25rem;
  opacity: 0;
  transition: opacity 0.2s ease-in-out;
  pointer-events: none;
}
.chart-status.is-active {
  opacity: 1;
}
#harmonised-chart {
  width: 100% !important;
  height: 100% !important;
}
.chart-footnote {
  margin: 0;
  font-size: 0.85rem;
  color: var(--color-text-muted);
}
</style>

<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js"></script>
<script src="{{ '/assets/js/harmonised-chart.js' | relative_url }}"></script>

---

## Data source & terms of use

All series on this site are constructed from the **FinScope Consumer South Africa** surveys conducted by **FinMark Trust**.

- **Attribution:** Any publication, presentation, or reuse of these series or derived datasets must acknowledge **FinMark Trust** and **FinScope** as the source of the data.

