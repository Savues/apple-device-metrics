<div align="center">

# apple-device-metrics

**English** · [中文](README.zh.md) · [Website](https://savues.github.io/apple-device-metrics/)

[![verify](https://github.com/Savues/apple-device-metrics/actions/workflows/verify.yml/badge.svg)](https://github.com/Savues/apple-device-metrics/actions/workflows/verify.yml)
[![pages](https://github.com/Savues/apple-device-metrics/actions/workflows/pages.yml/badge.svg)](https://savues.github.io/apple-device-metrics/)
[![license: CC0-1.0](https://img.shields.io/badge/license-CC0--1.0-blue.svg)](LICENSE)
![device: iPhone 17](https://img.shields.io/badge/device-iPhone%2017-30a46c.svg)

</div>

Battery measurements from two devices — an iPhone 17 and an iPad mini (A17 Pro)
— plus three single-snapshot references, published de-identified. Every number
comes from the devices themselves: `BatteryBDC` archives, and the daily
analytics snapshots where the phone still has them. Nothing here is inferred
from marketing material or from a second-hand voltage table.

Start with [`docs/devices.md`](docs/devices.md) for the measured picture: both
devices side by side, the charging record, and the app-usage data.
The documents that reasoned from a transcribed diary or a fitted ageing curve
are marked deprecated at the top of each file.

### iPhone 17 at a glance (latest gauge read <!--v:base_date-->2026-12-04<!--/-->)

| Cycles | NCC | NCC ÷ 3692 | Apple displayed | Voltage target | Usage |
|:-:|:-:|:-:|:-:|:-:|:-:|
| **<!--v:base_cycle-->232<!--/-->** | **<!--v:base_ncc-->3661<!--/--> mAh** | **<!--v:base_health_two-->99.16<!--/-->%** | **<!--v:apple-->101<!--/-->%** | **<!--v:vac-->4480<!--/--> mV** | **<!--v:rate-->1.27<!--/--> cycles/day** |

Next node: 250 cycles → 4460 mV, point estimate ~<!--v:date_next-->2026-12-18<!--/-->, i.e.
<!--v:date_next_lo-->2026-12-16<!--/--> … <!--v:date_next_hi-->2026-12-20<!--/--> across the usage windows present in the data
(pre-registered in [`docs/predictions.json`](docs/predictions.json)). The 1000-cycle row is
<!--v:date_kilo-->2028-07-30<!--/--> by the same arithmetic and spreads just as widely,
<!--v:date_kilo_lo-->2028-05-16<!--/--> … <!--v:date_kilo_hi-->2028-11-20<!--/-->; treat the single date as a point estimate, not a
promise ([`docs/iphone17-forecast.md`](docs/iphone17-forecast.md)).

<p align="center"><img src="docs/iphone17-forecast.svg" alt="Measured iPhone 17 and iPad mini curves, plus the iPhone 17 forecast" width="760"></p>

*Both measured curves, each as a share of its own design capacity; the forecast
is iPhone 17 only. `ipad-mini-a17pro` has no forecast — it is BDC-only.*

> Charge Limit on this phone is set to 80% as a fallback, but sessions end
> before 80% almost every time, so the calibration full charge iOS occasionally runs
> never got a chance during these <!--v:span_days-->153<!--/--> days. Findings that depend on cycle count
> (the voltage steps, the forecast) are unaffected. The gauge-derived capacity
> and the displayed SOC carry a bias that cannot be quantified here. Details in
> [`docs/shallow-charging-accuracy.md`](docs/shallow-charging-accuracy.md).

---

## Devices

| Device | Platform | Data | Coverage |
|--------|----------|------|----------|
| [**iPhone 17**](devices/iphone-17/) | iOS 26.4.2, 3.887V / 3692mAh / 4.50V limit | <!--v:snap_n-->25<!--/--> analytics snapshots + <!--v:export_n-->6<!--/-->-row health export, <!--v:sessions-->503<!--/--> charge sessions, 1 voltage reading | BDC record since 2026-07-05, <!--v:span_days-->153<!--/--> days |
| [**iPad mini (A17 Pro)**](devices/ipad-mini-a17pro/) | iPadOS 18.7.3, 5015 mAh design, 4.34 V target | 1,501 BDC daily samples + 1,109 charging sessions, no analytics import | 2024-11-13 → 2026-12-03 |
| [reference-01](devices/reference-01/) | model not identified, iOS 17.6.1, 1420 cycles, 3.83V / 2815mAh / 4.45V | single analytics snapshot, reference only | 2026-11-15 |
| [reference-02](devices/reference-02/) | model not identified, iOS 15.1, 3.83V / 3110mAh / 4.45V | nameplate + one gauge snapshot (2919 cycles, 67%); no `VacVoltageLimit` | 2026-11-15 |
| [reference-03](devices/reference-03/) | another **iPhone 17**, iOS 26.7.1, 3.887V / 3692mAh / 4.50V — same nameplate as the primary | one gauge snapshot at 201 cycles, 4480 mV | 2026-12-01 |

The first two reference phones are older machines with irregular usage. They serve to
check the voltage-node ladder, the two ways of measuring health, and the
nameplate energy arithmetic. `reference-03` is the same model as the primary iPhone 17, so it
is the only comparison here where the hardware cancels out and only device history
remains — at matching cycles both sit on the same 4480 mV rung. They never enter the primary device's statistics or its forecast. The one
place they show up as data is the cross-device anchors in
[`docs/lifetime-projection.md`](docs/lifetime-projection.md), where they are
labelled as reference points.

More devices can be added as sibling directories under `devices/`.

---

## What the data shows

1. There are two different "battery health" numbers. `nominal_health_pct`
   (<!--v:base_health_two-->99.16<!--/-->%) is `NominalChargeCapacity / 3692`, a ratio the export tool computes
   against the fixed nameplate. Apple's own `MaximumCapacityPercent` reads 101
   and did not move across the 200-cycle step. Every decay figure below is the
   NCC ratio, not what iOS displays. See
   [`ANALYTICS-EVIDENCE.md`](devices/iphone-17/ANALYTICS-EVIDENCE.md) §6.

2. Degradation is stepwise, not linear. Flat stretches of ~0.004%/day, which is
   real chemical ageing, with two one-off drops: ~−0.41pp at 126→152 cycles and
   ~−0.43pp at 194→208.

3. The 194→208 drop straddles cycle 200. That matches a widely reported
   (non-official) mechanism where iOS lowers the software charge-voltage target
   at cycle nodes, 0.02V per step at 200 / 250 / 300 and 0.05V at 1000. The
   4.50V nameplate is the cell ceiling; the software target sits below it. See
   [`docs/voltage-nodes.md`](docs/voltage-nodes.md).

4. The step lands at cycle 198.5. `VacVoltageLimit` goes from 4500 mV to
   4480 mV inside a ten-minute window (2026-11-06 19:42), and analytics already
   read 4480 by cycle 200. A second phone with a 4.45V nameplate and 1420
   cycles sits at 4340 mV, which is what the same table predicts:
   4.45 − 0.02×3 − 0.05 = 4.34 V. Two nameplates, two iOS versions, one ladder.

5. Part of that loss is reversible. An A/B test on the same 4.50V platform
   shows the voltage limit going 4500→4390 mV removing 8.0 pp of reported
   capacity while Qmax stays unchanged, so roughly 40% of Apple's "80% at 1000
   cycles" is lock-in rather than wear. Dropping the target is protective.
   Full curve in [`docs/lifetime-projection.md`](docs/lifetime-projection.md).

6. Charging behaviour: <!--v:sessions-->503<!--/--> sessions over <!--v:span_days-->153<!--/--> days, <!--v:efc-->140.73<!--/--> equivalent full
   cycles, mean rate <!--v:rate_mean-->1.24<!--/-->%/min (<!--v:rate_mean_clean-->1.24<!--/-->%/min with anomalies excluded).
   <!--v:zero_sessions-->0<!--/--> sessions (<!--v:zero_pct-->0.0<!--/-->%) gained nothing, one lost SOC while plugged in,
   <!--v:anom_sessions-->0<!--/--> rows are flagged in total (<!--v:anom_pct-->0.0<!--/-->%).

7. `Raw Capacity` is a drifting estimate, and two consecutive snapshots show it:
   on 11-14 → 11-15 it moved 3683→3692 mAh while `NominalChargeCapacity` and the
   health figure stayed put. Its landing exactly on the 3692 nameplate was a
   coincidence.

8. The −0.43 pp cliff is 16× the daily noise. <!--v:snap_word_cap-->Twenty-five<!--/--> consecutive snapshots give
   NCC <!--v:ncc_range-->3658–3661<!--/--> mAh (0.027 pp of jitter, rebounds included), while
   `AppleRawMaxCapacity` swings <!--v:raw_range-->47<!--/--> mAh (<!--v:raw_ratio-->47<!--/-->× noisier). That brackets the step to
   cycles 194→200 at 1.50 cycles/day. 11-09 already shows 4480 mV at cycle 200,
   so the step had already happened; BatteryBDC pins it to 2026-11-06 19:42,
   cycle 198.5, and the 2026-11-08 17:08 local `UpdateTime` is only when the
   gauge wrote it down. 11-12 is a stale re-report of
   11-11, not a new observation.

The full analysis is in [`docs/findings.md`](docs/findings.md), and
[`docs/corrections.md`](docs/corrections.md) lists the errors found along the
way, with their current status.

---

## Data & privacy

The charging sessions carry wall-clock timestamps in `bdc/`, which is why that
directory stays outside the repository's privacy surface for raw files: a
published row here has only `session_id`, `day_offset` (days since the first
record, no calendar date), `duration_sec`, `soc_start`, `soc_end`,
`charged_pct`, `rate_pct_per_min` and `anomaly`. Publishing the raw timestamps
would show sleep and travel patterns, so `scripts/derive_charging_sessions.py`
drops them when it builds this table from BDC
time.

Two published fields do carry behaviour, so both are named here: `gauge_update_time_utc` in each analytics snapshot
(second resolution; it is what separates a stale re-report from a new gauge
write) and the daily `daily_min_soc_pct` / `daily_max_soc_pct` envelope.
Health-export rows keep their dates, <!--v:export_word-->six<!--/--> of them, with no behavioural detail.
Serial numbers, UDIDs, the exact model variant and the analytics file names are
excluded. The model family (`iPhone 17`) is published; the variant is not.

---

## Reproduce

```sh
# Import new analytics files, regenerate the forecast and run every check
scripts/update.sh /path/Analytics-A.ips /path/Analytics-B.ips

# Or only re-run the checks (also confirms the committed forecast equals a
# fresh regeneration, and scores pre-registered predictions)
python3 scripts/verify.py
python3 scripts/check_links.py

# Rebuild the de-identified charging table from the BDC archive
python3 scripts/derive_charging_sessions.py
```

| Path | Contents |
|------|----------|
| [`devices/iphone-17/health-samples.csv`](devices/iphone-17/health-samples.csv) | <!--v:export_n-->6<!--/-->-row third-party health export, separate from the analytics snapshots |
| [`devices/iphone-17/charging-sessions.csv`](devices/iphone-17/charging-sessions.csv) | <!--v:sessions-->503<!--/--> de-identified sessions |
| [`devices/iphone-17/device.json`](devices/iphone-17/device.json) | nameplate parameters |
| [`devices/iphone-17/voltage-reading.md`](devices/iphone-17/voltage-reading.md) | one 4.04V @ 70% reading with the OCV check |
| [`docs/findings.md`](docs/findings.md) | full analysis |
| [`docs/lifetime-projection.md`](docs/lifetime-projection.md) | lifetime reasoning across devices; not the iPhone 17 forecast |
| [`docs/iphone17-forecast.md`](docs/iphone17-forecast.md) | iPhone 17-only curve at current usage (<!--v:rate-->1.27<!--/--> cycles/day = <!--v:mah_day-->4689<!--/--> mAh/day) |
| `docs/iphone17-forecast.csv` / `.json` / `.svg` | forecast data and chart |
| [`docs/voltage-capacity-experiment.json`](docs/voltage-capacity-experiment.json) | A/B measurement: voltage limit vs reported capacity |
| [`scripts/forecast.py`](scripts/forecast.py) | regenerates the iPhone 17-only forecast |
| [`scripts/params.py`](scripts/params.py) | derives every forecast parameter from the published data |
| [`scripts/update.sh`](scripts/update.sh) | import → timeline → forecast → doc sync → verify |
| [`scripts/sync_docs.py`](scripts/sync_docs.py) | refills the marked numbers in the docs (`<!--v:KEY-->…<!--/-->`, `<!--b:KEY-->…<!--/b-->`); `--check` runs inside `verify.py` |
| [`scripts/check_links.py`](scripts/check_links.py) | fails on broken relative Markdown links |
| [`scripts/check_i18n.py`](scripts/check_i18n.py) | fails when a `.zh.md` drifts from its English original |
| [`docs/predictions.json`](docs/predictions.json) | pre-registered 250-node predictions, scored by `verify.py` |
| [`docs/voltage-nodes.md`](docs/voltage-nodes.md) | cycle-node voltage table and where it comes from |
| [`docs/methodology.md`](docs/methodology.md) | field definitions, units, known limitations |
| [`docs/shallow-charging-accuracy.md`](docs/shallow-charging-accuracy.md) | why the calibration full charge never runs, and what that affects |
| [`docs/corrections.md`](docs/corrections.md) | errors found during the analysis, with their current status |
| [`devices/iphone-17/ANALYTICS-EVIDENCE.md`](devices/iphone-17/ANALYTICS-EVIDENCE.md) | raw analytics fields and the confirmed voltage step |
| [`devices/iphone-17/usage/README.md`](devices/iphone-17/usage/README.md) | per-application usage reports read off the device |
| [`devices/iphone-17/bdc/README.md`](devices/iphone-17/bdc/README.md) | BatteryBDC daily/5-minute history from a sysdiagnose, back to the flash date |
| [`docs/bdc-findings.md`](docs/bdc-findings.md) | what the BatteryBDC archive settles: the 4500 mV ceiling, the Qmax recalibrations, the true usage rate |
| [`docs/adding-a-device.md`](docs/adding-a-device.md) | the two tiers for adding a device, and which code has to become device-aware |
| `devices/iphone-17/analytics/YYYY-MM-DD.json` | whitelisted extraction, one file per date |
| [`devices/iphone-17/analytics-timeline.csv`](devices/iphone-17/analytics-timeline.csv) | date / cycle / voltage / health, one row per snapshot |
| [`docs/charging-summary.json`](docs/charging-summary.json) | computed aggregates |
| [`scripts/verify.py`](scripts/verify.py) | consistency checks |
| [`scripts/derive_charging_sessions.py`](scripts/derive_charging_sessions.py) | de-identified charging table and summary, from BDC |
| [`scripts/extract_analytics.py`](scripts/extract_analytics.py) | analytics `.ips` parser / de-identifier |
| [`scripts/ingest_analytics.py`](scripts/ingest_analytics.py) | append plain-text health-table exports |

## Where the table comes from

The cycle-node voltage table is third-party reverse engineering, not Apple
documentation. What Apple publishes is "80% capacity at 1000 cycles" plus its
performance-management and optimised-charging behaviour, and nothing about a
step-down ladder, so every derived claim here is labelled as inference.

The 200-cycle step is confirmed on this phone: `VacVoltageLimit = 4480 mV` at
exactly `CycleCount = 200` in the 2026-11-09 analytics, and <!--v:further_word-->twenty-four<!--/--> more
snapshots between <!--v:further_range-->202–229<!--/--> cycles all read 4480 mV. See
[`devices/iphone-17/ANALYTICS-EVIDENCE.md`](devices/iphone-17/ANALYTICS-EVIDENCE.md).
iOS keeps only about 7–8 days of analytics, so the analytics window cannot
reach a 4500 mV snapshot. `BDC_OBC` can: it holds 1,154 samples at 4500 mV from
2026-07-05 to 2026-11-06 19:32, then 4480 mV from 19:42 — the switch itself,
bracketed to ten minutes. The lifetime peak `MaximumPackVoltage = 4496 mV`
belongs to that 4.50 V period, and it cannot be refreshed now that charging
stops at <!--v:soc_end_max-->96<!--/-->% SOC. See
[`docs/bdc-findings.md`](docs/bdc-findings.md).

## Importing new analytics files

A `.ips` / `.ips.ca.synced` daily analytics file is NDJSON: a header line
plus named aggregate records. One file per date; any number can be imported
at once.

```sh
python3 scripts/extract_analytics.py --archive /path/Analytics-A.ips /path/Analytics-B.ips
```

`scripts/update.sh` does the same and then regenerates the forecast and runs
the checks. With [`ish-idevice`](https://github.com/Savues/ish-idevice) set up,
`scripts/pull_device.sh` reads the device directly: `--list` prints the dates it
still holds, and a plain run imports whatever the archive is missing. iOS keeps
only about a week under `/Retired`, so this fills recent days, never history.

`scripts/daily_pull.sh` runs the whole cycle from a working copy kept at
`/var/minis/shared/apple-device-metrics`: refresh, pull, import, verify, push —
and print `no new data` when there is nothing to do. It is meant to be started
from a shell (or from an agent that has one). A Shortcuts automation cannot
reach this shell on iOS: Shortcuts has no action that executes commands inside
the emulated Linux, and the Minis "Send Prompt" action does not count on as a
scheduler.

`scripts/pull_usage.sh` does the same for the per-application reports: App Store
launch and foreground telemetry, plus the two microstackshot families, copied
into `devices/iphone-17/usage/`. Same 7-day device limit; that directory's
README says what the fields do and do not mean.

`sync_docs.py` refills the marked numbers (base, rates, node dates,
snapshot counts, timeline tables) and leaves unmarked prose alone, so new
findings still need writing by hand.

Each file is written to `devices/iphone-17/analytics/<header-date>.json`,
`analytics-timeline.csv` is rebuilt, and every snapshot is checked against the
node table (4500 / 4480 / 4460 / 4440 / 4390 mV); a mismatch prints `??`
instead of passing silently. Re-importing the same date updates it in place.
GitHub Actions runs `verify.py`, the link check and a raw-file / identifier
scan on every push.

Only a whitelist of numeric battery fields is emitted. The raw file contains
deviceId, UUIDs, carrier/country and incident IDs and never goes in.
Snapshots from before cycle 200 would be especially valuable. For the
plain-text health-table export, use `scripts/ingest_analytics.py`.

## License

Data and scripts: CC0-1.0. See [`LICENSE`](LICENSE).
