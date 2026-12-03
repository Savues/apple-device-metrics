# BatteryBDC — 2026-07-05 → 2026-12-03

[English](README.md) · [中文](README.zh.md)

Apple's battery data collector runs inside the device and keeps its archive
until the phone is flashed. `scripts/pull_bdc.sh` asks for a sysdiagnose with
`collectFullLogs=false` and stops reading as soon as the battery directories are
past: they sit inside the first ~53 MB of a ~324 MB archive, so the capture
costs about **56 MB and 114 s** instead of 324 MB and 198 s. The device still
builds the whole archive; only the transfer shrinks.

## Files

| Path | Rows | Contents |
|------|-----:|----------|
| `bdc-daily.csv` | 304 | one row per `BDC_Daily` sample, `TimeStamp` deduplicated |
| `sbc-hourly.csv` | 3,548 | `BDC_SBC` 5-minute telemetry, last sample of each hour |
| `charging-sessions.csv` | 501 | one row per charging session found in `BDC_SBC` |
| `vac-voltage-limit.csv` | 1,329 | `BDC_OBC` samples: the charge voltage ceiling, 4500 mV then 4480 mV |

`bdc-daily.csv` columns: `TimeStamp`, `CycleCount`, `NominalChargeCapacity`,
`MaxCapacityPercent`, `Qmax0`, `WeightedRa`, `ChargingVoltage`.
`sbc-hourly.csv` columns: `TimeStamp`, `Voltage`, `Amperage`,
`InstantAmperage`, `Temperature`, `StateOfCharge`, `IsCharging`, `PresentDOD0`.

Sampling is twice a day, at about 01:10 and 13:10. The first row of a flashed
device is a reset placeholder: `CycleCount` 0 on `2026-07-05 01:10`, while the
same evening already reports 16. Those 16 cycles predate the flash, so the real
baseline is 16, not 0.

The analysis that uses these tables is in
[`docs/bdc-findings.md`](../../../docs/bdc-findings.md).

## Charging sessions

`BDC_SBC` carries `IsCharging` plus voltage, current and temperature every five
minutes, which is enough to cut the whole record into charging sessions: runs
of charging samples, split when the gap reaches 30 minutes, duration measured
to the last sample plus one 5-minute step, power taken as `V x I`.

| Measure | Value |
|---|---|
| Sessions | 501 over 151 days, 3.3 a day |
| Average duration | 21.9 minutes; longest 75 |
| Total time on the charger | 10946 minutes (182.4 hours) |
| Peak power | 24.74 W |
| Hottest session | 49.29 °C |

This is an independent record from the screenshot diary in
`devices/iphone-17/charging-sessions.csv`: the diary covers 382 sessions over 94
days and has no power or temperature, while the BDC record runs from the flash
date and is read from the device. The two are kept separate rather than merged.

## Three differences from the daily analytics snapshot

1. **Cycle count**: BDC reads the gauge live and runs 1 to 2 cycles ahead of the
   analytics file, which records the last gauge write rather than the moment it
   was collected. Same date, different number — not a conflict.
2. **Capacity percent**: BDC reports `MaxCapacityPercent` 103 then 102, while
   analytics reports `maximum_capacity_percent_reported` 101 throughout. Two
   different fields; never overwrite one with the other.
3. **Coverage**: analytics starts on the day the archive started; BDC starts on
   the flash date, four and a half months earlier.

## Powerlog

The same archive carries `logs/powerlogs/*.PLSQL` (about 90 MB, 635 tables) with
per-application energy for a rolling 30-day window. It is not published here:
the daily totals (11.4 Wh) do not reconcile with the measured discharge from
`sbc-hourly.csv` (17.0 Wh), and their correlation is weak, so the bucket's
meaning is still open. See `docs/corrections.md` for the numbers.

## Regenerating

```sh
sh scripts/pull_bdc.sh                                # capture and rebuild
sh scripts/pull_bdc.sh --archive /path/sysdiagnose.tar.gz
python3 scripts/bdc_digest.py /var/minis/shared/battery-cache devices/iphone-17/bdc
```
