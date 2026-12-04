# Adding a device

[English](adding-a-device.md) · [中文](adding-a-device.zh.md)

Two very different jobs hide behind one question. A **reference snapshot** is a
handful of fields from one `.ips` file; a **longitudinal device** is a second
copy of the whole pipeline — daily analytics, BDC, a charging diary, its own
forecast and its own charts. Pick the tier before writing any code, because
only the second one needs a refactor.

## Tier 1 — reference snapshot (about 30 minutes)

This is how `reference-01`, `reference-02` and `reference-03` are stored. No
script changes are required; three files and two table rows.

1. Create `devices/<id>/` with:

   | File | Contents |
   |------|----------|
   | `README.md` / `README.zh.md` | what the device is, what the snapshot shows, what it is used for |
   | `reference.json` | whitelisted fields only, same shape as the existing ones |

2. Add a row to the device table in `README.md` and `README.zh.md`. The row's
   numbers must match between the two files or `check_i18n.py` fails.

3. Add the device to `forecast.py`'s `not_used` list, so the forecast keeps
   saying which devices it does not fit.

4. Add assertions to `verify.py`: the nameplate arithmetic, the cycle-matched
   comparison, and the fact that the device stays out of `not_used`'s inverse.
   `reference-03` is the model to copy — 10 assertions, all numeric.

Nothing enters `devices/iphone-17/` and no marker changes. This is the tier to use
for a phone you only have one dump from.

## Tier 2 — longitudinal device (2 to 4 days)

A device with its own daily imports, BDC archive and forecast. The repository is
single-device in five places, and each one has to become device-aware.

| Blocker | Where | What it assumes |
|---------|-------|-----------------|
| Device root | `scripts/params.py` `DEV` | one hard-coded `devices/iphone-17` |
| Forecast scope | `scripts/forecast.py` | `iphone-17`-only text, fixed output filenames, `base`/`rates` globals imported from `params` |
| Marker namespace | `scripts/sync_docs.py` `values()` | every `<!--v:key-->` is global, so a second device cannot have its own `base_cycle` |
| Checks | `scripts/verify.py` | 19 hard-coded `devices/iphone-17` paths plus device-specific assertions |
| Site | `scripts/build_site.py`, `site/app.js` | one fixed `DATA` list and one global `D.tl` / `D.bdc` |

**Status (2026-12-04).** The registry, `derive(device)`, the per-device marker
namespace (`<!--v:<device>:<key>-->`) and the site's device blocks are in place,
with `iphone-17` and `ipad-mini-a17pro` as the two live devices. What stays
single-device on purpose: the forecast, which is a deprecated fitted model, and
the prose pages, which need a human.

### The shape that works

```
devices/<id>/
  device.json          nameplate, flash date, charging regime
  analytics/*.json     one whitelisted extraction per date
  analytics-timeline.csv
  health-samples.csv   optional, only if a health export exists
  charging-sessions.csv optional, only if there is a diary
  bdc/*.csv            bdc-daily, sbc-hourly, charging-sessions, vac-voltage-limit
```

Then:

1. **Registry.** Add `params.DEVICES = {"iphone-17": {...}, "<id>": {...}}` and
   turn `derive()` into `derive(device_id)`. Every global in `forecast.py`
   (`BASE_CYCLE`, `RATED`, `CYCLES_PER_DAY`, …) becomes an argument. This is the
   mechanical part and the least risky.
2. **Outputs.** `forecast.py --device <id>` writes
   `docs/<id>-forecast.{json,csv,svg}`. The prose document
   `docs/<id>-forecast.md` cannot be generated — it carries findings that were
   written by hand — so it needs a template with the marked numbers and a
   device-specific opening.
3. **Markers.** Namespace them: `<!--v:<id>:base_cycle-->`. `sync_docs.py` then
   builds one value map per device and rewrites each document with its own.
   Without this step the second device silently overwrites the first device's
   numbers across all 17 documents.
4. **Checks.** `verify.py` grows a loop over `DEVICES`; the device-specific
   assertions (nameplate, cliff, reference comparisons) become functions of the
   device. Keep the single-device checks as the `iphone-17` instance.
5. **Site.** A device selector; `D.tl`, `D.bdc`, `D.ss` become `D[device].tl`
   and friends; `build_site.py` copies `data/<id>/…`. The narrative sections
   ("what the data shows") are `iphone-17` prose and should stay attached to
   that device rather than being duplicated.

### What does not need changing

- `extract_analytics.py`, `bdc_digest.py` and `derive_charging_sessions.py` are
  already input/output driven; they need a path argument, not a rewrite.
- The CI jobs iterate nothing, so they keep working as long as `verify.py`
  covers the new device.
- Privacy rules are unchanged: whitelisted fields only, raw `.ips`, raw
  `BatteryBDC` CSVs and the raw diary stay outside the repository. `verify.py`
  already asserts that no raw report reached `devices/`, and the workflow greps
  for identifier-like keys.

## Tier 1.5 — the compromise worth considering

If the second device will be tracked but does not need its own forecast, do
this instead:

1. Tier 1 for the narrative and the snapshot.
2. Add `devices/<id>/bdc/bdc-daily.csv` and nothing else. `scripts/pull_bdc.sh`
   takes `--out`, `--pairing`, `--host` and `--port`, so the same script
   refreshes a phone on the loopback connection and a tablet over the LAN.
3. Add one entry to the manifest in `scripts/build_site.py`; the history chart
   already draws one line per device, each against its own `device.json`
   design capacity. `scripts/forecast.py` walks the same two device
   directories for the README chart, so both images pick the device up
   together. `ipad-mini-a17pro` is the worked example.
4. Skip `params.py`, `forecast.py`, `sync_docs.py` and the marker namespace
   entirely.

You get the measured curves side by side — which is the interesting part when
comparing two phones — without a second set of forecast documents to maintain.

## Decision table

| You have | Tier | Cost |
|----------|------|------|
| One `.ips` dump, no history | 1 | 30 minutes |
| BDC archive but no daily imports | 1.5 | half a day |
| Daily analytics, BDC, a diary, and you want a forecast | 2 | 2 to 4 days |

The single most expensive item in tier 2 is not the code but the prose: each
device's findings document has to be written by hand, because `sync_docs.py`
only refills numbers that are already there.
