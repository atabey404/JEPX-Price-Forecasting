# Prospective continuation — 3 December 2026

## Scope

Continue `hgb_core_84d_floor001_v1` for Tokyo, Kansai and Kyushu only.
The frozen 84-day rolling HGB specification, 12 features, previous-day residual
offset, 0.01 JPY/kWh guard and parameter values are unchanged. Routine fitting
on the newly available 84-day window is not a replacement model. No website,
platform dataset, dashboard, README presentation or historical forecast was edited.

## Prior record audit

- Last original-candidate issuance before this continuation:
  `forward_20261112_20261110T022030Z`, issued **2026-11-10 11:20:30 JST**,
  delivery **2026-11-12**, cutoff **2026-11-11 10:00 JST**.
- Last issuance including additional research variants was the separate Stability04
  shadow batch at **2026-11-10 15:51:23 JST**, also for 12 November. It does not
  replace or extend the original-candidate series.
- Last existing score was made **2026-11-10 11:20:02 JST**, for the original
  forecast of **2026-11-11**. Its forecast hash and score were preserved, and it
  was excluded from new scoring. The historical `evaluated: false` registry flags
  are not rewritten: append-only score sidecars establish scoring status.
- Original forecast CSVs were restored byte-for-byte from the already-public
  Experiment03 archive to their original `data/processed/` paths. This restores
  accessibility; it does not create new historical forecasts or issuance times.
- All repository registry/score records and the existing experiment archives were
  checked. No later retained original-candidate batch or score was found.

## One new eligible batch

Forecast: `forward_20261205_20261203T084006Z`

| Field | Retained value |
| --- | --- |
| Delivery day | 2026-12-05 |
| Issued, JST | 2026-12-03T17:40:06.083043+09:00 |
| Auction cutoff, JST | 2026-12-04 10:00:00+09:00 |
| Data received / known-as-of, JST | 2026-12-03T17:38:26.343441+09:00 |
| Latest published price delivery day in input | 2026-12-04 |
| Training delivery days | 2026-09-12–2026-12-04 |
| Training samples | 4,032 per area |
| Forecast rows | 144 total; 48 unique half-hour slots per area |
| Frozen specification SHA256 | `55e854bac3174743b4559d627088e9dd40a4dae3506a1f2c0cb29f744c2efabb` |
| Forecast CSV SHA256 | `892d654bbc4f49464c0bc97797a158bd1e985f9341c65fca76747b2ce077e754` |
| Target outcome | Absent from the issued-data snapshot |

The source CSV was downloaded from the same official JEPX fiscal-year endpoint
as before, using the same POST form. Its HTTP receipt and raw bytes are retained.
Prices labelled for 4 December were already published when downloaded on
3 December: these are day-ahead auction prices, not future physical-meter actuals.
Thus the latest input delivery day and the observed receipt timestamp have
different meanings and are retained separately.

The CSV contains issued JST/UTC timestamps, data-as-of JST, model version,
original frozen-spec hash, raw/guarded predictions, the retained D-1 same-slot
baseline and seven-day median for every slot. The exact feature frame and three
fitted model artifacts are retained without overwriting earlier model files.

At the execution check (**2026-12-03 after 10:00 JST**), the 4 December auction
had already closed. Delivery days **2026-11-13–2026-12-04** have no issued batch
and remain gaps: no backfilled forecasts or retrospective scores were inserted
into the prospective sequence. Issuance guards require the earliest still-open
auction, a complete D-1 source, absent target outcomes and an unissued delivery day.

## Newly scored old record: delivery 12 November

The **unchanged** pre-auction forecast was paired with newly retrieved official
prices. The candidate and baseline use the identical 48 slot keys per area.
Positive reduction below means lower MAE than the previous-day baseline.

| Area | Paired slots | Candidate MAE | Previous-day MAE | MAE reduction |
| --- | ---: | ---: | ---: | ---: |
| Tokyo | 48 | 2.508184 | 2.512292 | 0.004108 |
| Kansai | 48 | 4.525807 | 5.716875 | 1.191068 |
| Kyushu | 48 | 4.345604 | 5.322917 | 0.977312 |

Units: JPY/kWh. The existing 11 November score was not recalculated. Original
candidate scoring now covers **two delivery days**, not the intervening missing
days. This is insufficient to establish model stability. The current official
file was also compared against the older retained price snapshot; regional
revision counts are recorded in the verification JSON.

The two already-issued Stability04 shadow rules were scored separately in their
original Stability04 `data/` directory, together with all retained comparators.
No new shadow forecast was generated, no version was selected after seeing its
outcome, and no candidate was promoted.

## Waiting for the new result

Delivery **2026-12-05** remains pending. Only after JEPX publishes this auction
result, fetch a new official snapshot and score the retained, hash-verified CSV.
Do not refit or reissue its predictions. Run from the repository root:

```sh
python research/JEPX_Model_Experiment_03/scripts/resume_prospective.py --fetch --score-pending
```

This command never trains or issues a new model. It checks existing score
sidecars and skips previously scored forecast IDs. A retry before publication
leaves the new forecast pending. Every receipt, score table and paired row output
uses a new timestamp; forecast files and previous scores stay unchanged.

Dependencies are in the original Experiment03 `requirements.txt`. Source and
frozen configuration, issued-model reload, a fresh fit restricted to pre-delivery
prices, exact D-1 baseline alignment, paired-sample MAE, all old file hashes and
retry idempotence were checked. See `prospective_verification_20261203.json`.
