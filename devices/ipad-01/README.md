# ipad-01 — iPad mini (A17 Pro)

[English](README.md) · [中文](README.zh.md)

The second device in this repository, and the first one that is not a phone.
It carries BDC only: no daily analytics import, no charging diary, no forecast.
What it adds is a two-year measured curve on the same voltage ladder, which is
the comparison `iphone-01` could never make on its own.

## What is here

| Path | Contents |
|------|----------|
| `device.json` | model, setup date, design capacity, the latest gauge reading |
| `bdc/bdc-daily.csv` | 1,501 daily samples, 2024-11-13 to 2026-12-03 |
| `bdc/sbc-hourly.csv` | 5-minute telemetry downsampled to one sample per hour |
| `bdc/charging-sessions.csv` | 1,109 charging sessions derived from `IsCharging` |
| `bdc/vac-voltage-limit.csv` | 2,724 `BDC_OBC` samples, all at 4340 mV |

Source: a sysdiagnose captured over the LAN pairing connection
(`com.apple.coredevice.diagnosticsservice`), extracted with
`scripts/pull_bdc.sh`-equivalent steps. The raw archive is not kept.

## The curve

| Month | Cycles | NCC | MaxCapacityPercent | Qmax0 | WeightedRa |
|-------|-------:|----:|-------------------:|------:|-----------:|
| 2024-11-13 | 2 | 5162 | 104 | 5284 | 60 |
| 2025-01 | 113 | 5058 | 101 | 5251 | 58 |
| 2025-05 | 287 | 4799 | 96 | 5140 | 60 |
| 2025-09 | 426 | 4776 | 95 | 5126 | 74 |
| 2026-01 | 542 | 4578 | 92 | 4918 | 76 |
| 2026-05 | 677 | 4588 | 91 | 4918 | 68 |
| 2026-09 | 805 | 4503 | 89 | 4818 | 57 |
| 2026-12-03 | 878 | 4401 | 86 | 4747 | 86 |

## Three things this device settles

1. **The capacity percent is not frozen everywhere.** On `iphone-01` the
   analytics `maximum_capacity_percent_reported` stayed at 101 across every
   snapshot; here the BDC field moves 104 → 86 and tracks `NCC` the whole way.
   The two devices are reporting different things, not disagreeing.
2. **4340 mV is the 300–999 rung of the 4.45 V platform.** All 2,724 `BDC_OBC`
   samples read 4340 mV, which is what 4.45 − 3×0.02 − 0.05 predicts. This is the
   same ladder `reference-01` sits on, now measured continuously for a year.
3. **The denominator behind the percent is not the design capacity.** Dividing
   `NCC` by `MaxCapacityPercent` gives 4873 to 5148 mAh, median 4998, against a
   reported `DesignCapacity` of 5015. Like `DailyMaxSoc` on the phone, this is
   an internal ratio whose scaling is not documented.

## Limits

- BDC only: no `AppleRawMaxCapacity`, no daily temperature aggregate, no gauge
  write time. Those stay a phone-only field set.
- The 1,109 charging sessions use the same 30-minute gap rule as
  `iphone-01`; a shorter pause splits nothing.
- `MaxCapacityPercent` is recorded but should not be converted into mAh without
  the caveat above.

## Regenerating

```sh
ish-idevice --pairing pairing/ipad-mini-a17pro.plist --host 192.168.31.149 --port 49152 \
  battery-archive --no-full-logs /var/minis/shared/ipad-battery
python3 scripts/bdc_digest.py /var/minis/shared/ipad-battery devices/ipad-01/bdc
```
