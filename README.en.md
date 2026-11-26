<div align="center">

# Kairo · Japan JEPX Day-Ahead Price Forecasting

**From regional price curves to traceable model evaluation**

[简体中文](README.md) · [English](README.en.md) · [日本語](README.ja.md)

[Live website](https://atabey404.github.io/JEPX-Price-Forecasting/) · [Source code](https://github.com/atabey404/JEPX-Price-Forecasting) · [Run locally](#run-the-platform)

JEPX · Day-ahead electricity prices · Time series · Power market research

</div>

## Overview

Kairo is a day-ahead electricity price research platform for Tokyo, Kansai and Kyushu, with 48 half-hour delivery intervals per area and day. It brings retained forecasts, published prices, simple baselines, error evaluation and exports into one workspace, from the daily outlook down to an individual interval.

The website is **publicly hosted on GitHub Pages and requires no login**. Its interface supports Japanese and English; Chinese, English and Japanese READMEs are maintained separately. Complete data snapshots and research code are public in this repository.

## Interface and walkthroughs

### Workspace overview

![Kairo workspace with area, date and candidate controls, 48-slot curves and regional comparison](docs/media/overview.png)

Choose an area and delivery date, inspect average, peak and minimum forecast prices, then compare the full curve and regional outlooks. Dates without a retained published result stay pending and receive no accuracy score.

> These GIFs use screenshot frames from actual interactions with the public site and its **retained research data**, not simulated prices. Media were captured on 26 November 2026; the displayed dataset remains the 10 November snapshot. The walkthroughs demonstrate functionality, not live prices, automatic refresh or validated model stability.

### Introduction and platform workflow

![Kairo introduction: regional preview, scroll-driven focus and data-to-evaluation workflow](docs/media/platform-introduction.gif)

The dark introduction combines a regional preview with the market data → price forecast → verification workflow. The entrance at the bottom opens the workspace.

### Areas, dates and forecast curves

![Kairo forecast navigation across Tokyo, Kansai, Kyushu, delivery dates and model candidates](docs/media/forecast-navigation.gif)

Price cards and curves update together when the area, delivery date or candidate changes. Where results are available, compare published prices with the forecast and previous-day baseline. Original and research-variant records remain separate.

### Model evidence and interface languages

![Kairo evaluation: prospective versus historical evidence, area selection and English/Japanese switching](docs/media/model-evaluation.gif)

Compare MAE, RMSE, bias and baseline differences on a consistent scope. Historical research remains separate from forecasts issued before the auction. Switching between English and Japanese preserves the current view.

## Four workspace pages

| Page | Purpose | Suggested action |
| --- | --- | --- |
| Overview | Daily price outlook and regional comparison | Select area, delivery date and candidate; check result status |
| Forecast explorer | Inspect 48 half-hour prices and errors | Explore curves, open interval details and export CSV |
| Model evaluation | Compare models and simple baselines on common samples | Choose historical/prospective scope and dates; check coverage |
| Data & exports | Trace sources, inspect records and add published outcomes | Review provenance and import a template into browser-local storage |

[Complete original data](https://github.com/atabey404/JEPX-Price-Forecasting/releases/tag/v0.2.0-data-20261105) · [All artifact checksums](docs/ARTIFACTS.json)

## Current evidence — 10 November 2026

The core candidate uses historical prices and calendar features, with an 84-day rolling HGB residual model and 12 inputs. Weather was explored separately; the current core model is not a weather/supply/price integrated production system. Retained published prices cover delivery through 11 November and forecasts through 12 November. These are delivery dates, not the snapshot's wall-clock date.

On the 106-day shared historical comparison (29 July–11 November), core MAE is 3.686 / 4.162 / 3.454 JPY/kWh for Tokyo / Kansai / Kyushu. The previous-day baseline is 4.157 / 4.797 / 3.762. Conservative half-correction and adaptive 28-day variants did not improve the overall result, so the core candidate remains unchanged.

**The core candidate has only one scored prospective delivery day (11 November).** Its MAE was 5.311 / 3.700 / 5.526, against previous-day baseline 4.843 / 3.718 / 4.042. New variants have zero scored prospective days. The historical comparison is exploratory and does not establish future stability. All 12 November outcomes remain pending.

## Repository and data

| Path | Contents |
| --- | --- |
| `platform/` | Current React/Vinext source, Japanese/English UI, retained `public/data/market.json` |
| `artifacts/` | Five complete subsequent archives: master table/baselines and experiments 01–04, including data, scripts, audits, metrics and figures |
| `research/` | Directly browsable scripts, specifications and verification records from those archives |
| `JEPX_Project/`, `JEPX_Step2/`, `JEPX_Step3/` | Original data preparation code and selected validation outputs |
| `docs/ARTIFACTS.json` | All eight archive locations, byte sizes and SHA256 hashes |

The three large original price, supply/generation and weather datasets remain downloadable in the public release linked above. They are not missing from this update. Download those three and extract the five archives in `artifacts/` into the same directory, retaining their top-level names. This preserves the complete snapshot and stage dependencies. Original archive contents and source-language notes are preserved byte-for-byte.

Initial retained data include 22 fiscal-year JEPX price files, 148 supply/generation files, nine weather reference locations, run-specific GFS forecasts and a TSO publication audit. See [data notes](docs/DATA_NOTES.md), [sources](docs/SOURCES.md), and each archive's README for coverage, processing and assumptions. Verify downloaded files with the manifest before reproduction.

## Run the platform

```sh
cd platform
npm ci
npm run build:pages
npx vite preview --config vite.pages.config.mjs
```

Node 22.13+ is required. See [hosting notes](platform/HOSTING.md) for creating your own deployment. The original deployment identity, credentials, runtime state and dependencies are excluded from this public source copy. Python research uses each archive's requirements and scripts; extract dependencies before running them.

## Platform scope and next step

Kairo has a dark introductory site with smooth scroll-driven focus, Japanese/English switching and a bottom workspace entrance. The workspace supports area/day/model selection, 48-slot curves, historical versus prospective evaluation, source inspection, CSV export and browser-local actual-price imports. Imports do not overwrite retained predictions.

This version serves a retained research dataset: 135 delivery dates and 405 area-days. Live fetching, automatic model execution and cloud-persistent uploads are not connected. Historical first-publication timestamps are not fully reconstructed; retrospective actuals and reanalysis are not assumed available before bidding. Continue collecting unchanged, timestamped pre-auction forecasts and score every retained variant against simple baselines, targeting at least 28 prospective days before considering promotion.
