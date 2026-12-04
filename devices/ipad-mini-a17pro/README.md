# ipad-mini-a17pro — iPad mini (A17 Pro)

[English](README.md) · [中文](README.zh.md)

The second device in this repository, and the first one that is not a phone.
It carries BDC only: no daily analytics import, no charging diary, no forecast.
What it adds is a two-year measured curve on the same voltage ladder, which is
the comparison `iphone-17` could never make on its own.

## What is here

| Path | Contents |
|------|----------|
| `device.json` | model, setup date, design capacity, the latest gauge reading |
| `bdc/bdc-daily.csv` | <!--v:ipad-mini-a17pro:bdc_n-->1502<!--/--> daily samples, <!--v:ipad-mini-a17pro:bdc_first-->2024-11-13<!--/--> to <!--v:ipad-mini-a17pro:base_date-->2026-12-04<!--/--> |
| `bdc/sbc-hourly.csv` | 5-minute telemetry downsampled to one sample per hour |
| `bdc/charging-sessions.csv` | <!--v:ipad-mini-a17pro:bdc_sessions-->1109<!--/--> charging sessions derived from `IsCharging` |
| `bdc/vac-voltage-limit.csv` | `BDC_OBC` samples, all at <!--v:ipad-mini-a17pro:vac-->4340<!--/--> mV |

Source: a sysdiagnose captured over the LAN pairing connection
(`com.apple.coredevice.diagnosticsservice`), extracted with
`scripts/pull_bdc.sh`-equivalent steps. The raw archive is not kept.

## The curve

Current state: <!--v:ipad-mini-a17pro:base_cycle-->878<!--/--> cycles, NCC <!--v:ipad-mini-a17pro:base_ncc-->4401<!--/--> mAh
(<!--v:ipad-mini-a17pro:health_one-->87.8<!--/-->% of the <!--v:ipad-mini-a17pro:rated-->5015<!--/--> mAh design capacity), range
<!--v:ipad-mini-a17pro:ncc_lo-->4296<!--/--> – <!--v:ipad-mini-a17pro:ncc_hi-->5170<!--/--> mAh across <!--v:ipad-mini-a17pro:bdc_n-->1502<!--/--> samples. The
month-by-month table this replaces is in git history; the live numbers are in
[`docs/devices.md`](../../docs/devices.md).

## Three things this device settles

1. **The capacity percent is not frozen everywhere.** On `iphone-17` the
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

## Did this device step its voltage down?

Probably yes, but this archive cannot show the transitions. `VacVoltageLimit`
is the only field that carries the ceiling, and the 2,724 `BDC_OBC` samples that
hold it start at **cycle 477** (2025-11-15) and run to cycle 878. Every one reads
**4340 mV**. A constant value across 400 cycles inside a single band is what the
ladder predicts whether or not the device stepped earlier, so the observation
neither confirms nor refutes a step-down.

Two indirect arguments point at "it stepped":

1. **The arithmetic lands on a rung.** 4340 mV is exactly 4400 − 3×0.02, the
   300–999 rung of a 4.40 V platform. On a 4.45 V platform the same rung would
   read 4390 mV, and 4340 mV would require the extra −0.05 V that only applies at
   1000 cycles — not at 878.
2. **The charging voltage envelope falls.** The daily maximum of
   `ChargingVoltage` is 4419 mV over cycles 0–99, 4381 mV over 100–199, 4363 mV
   over 200–299 and at or below 4340 mV after cycle 500. Every one of the seven
   samples above 4400 mV sits below cycle 100. That is the shape of a few 20 mV
   steps, though `ChargingVoltage` is a sampled target, not the ceiling itself.

**What the five-minute telemetry adds**: the SBC family does carry terminal
voltage, but only from 2025-11-26 (cycle ~500). Inside that window it confirms
the ceiling independently — on 2026-03-15 the pack sits at 4340 mV from 90% to
99% while the current tapers from 1585 to 508 mA, a textbook constant-voltage
phase. Outside that window there is no cell-voltage record at all.

**What would settle it**: `VacVoltageLimit` from before cycle 300, and nothing
in the archive can supply it — `BDC_OBC`, `BDC_SBC` and `BDC_SmartCharging` all
rotate at about 13 months, and powerlog rolls on a similar schedule, so the
early ceiling is gone on this device. The arithmetic above is the strongest
evidence that will ever exist here.

## Limits

- BDC only: no `AppleRawMaxCapacity`, no daily temperature aggregate, no gauge
  write time. Those stay a phone-only field set.
- The 1,109 charging sessions use the same 30-minute gap rule as
  `iphone-17`; a shorter pause splits nothing.
- `MaxCapacityPercent` is recorded but should not be converted into mAh without
  the caveat above.

## Regenerating

```sh
ish-idevice --pairing pairing/ipad-mini-a17pro.plist --host 192.168.31.149 --port 49152 \
  battery-archive --no-full-logs /var/minis/shared/ipad-battery
python3 scripts/bdc_digest.py /var/minis/shared/ipad-battery devices/ipad-mini-a17pro/bdc
```
