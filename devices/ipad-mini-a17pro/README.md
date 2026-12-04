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
| `bdc/bdc-daily.csv` | <!--v:ipad-mini-a17pro:bdc_n-->1503<!--/--> daily samples, <!--v:ipad-mini-a17pro:bdc_first-->2024-11-13<!--/--> to <!--v:ipad-mini-a17pro:base_date-->2026-12-04<!--/--> |
| `bdc/sbc-hourly.csv` | 5-minute telemetry downsampled to one sample per hour |
| `bdc/charging-sessions.csv` | <!--v:ipad-mini-a17pro:bdc_sessions-->1111<!--/--> charging sessions derived from `IsCharging` |
| `bdc/vac-voltage-limit.csv` | `BDC_OBC` samples, all at <!--v:ipad-mini-a17pro:vac-->4340<!--/--> mV |

Source: a sysdiagnose captured over the LAN pairing connection
(`com.apple.coredevice.diagnosticsservice`), extracted with
`scripts/pull_bdc.sh`-equivalent steps. The raw archive is not kept.

## The curve

Current state: <!--v:ipad-mini-a17pro:base_cycle-->879<!--/--> cycles, NCC <!--v:ipad-mini-a17pro:base_ncc-->4400<!--/--> mAh
(<!--v:ipad-mini-a17pro:health_one-->87.7<!--/-->% of the <!--v:ipad-mini-a17pro:rated-->5015<!--/--> mAh design capacity), range
<!--v:ipad-mini-a17pro:ncc_lo-->4296<!--/--> – <!--v:ipad-mini-a17pro:ncc_hi-->5170<!--/--> mAh across <!--v:ipad-mini-a17pro:bdc_n-->1503<!--/--> samples. The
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

Probably yes. The field that carries the ceiling, `VacVoltageLimit`, only starts
at **cycle 477** (2025-11-15) and reads **4340 mV** in all 2,724 samples through
cycle 878. Constant inside one band is what the ladder predicts either way, so
that alone settles nothing. Three separate tests narrow it.

### 1. The arithmetic lands on a rung

4340 mV is exactly 4400 − 3×0.02, the 300–999 rung of a 4.40 V platform. On a
4.45 V platform the same rung reads 4390 mV, and 4340 mV would need the extra
−0.05 V that applies at 1000 cycles — not at 878.

### 2. The charging-voltage envelope falls by three rungs

`ChargingVoltage` is recorded every day, so it reaches back before cycle 477:

| Cycle band | Samples | Max | 95th percentile | Median |
|-----------:|--------:|----:|----------------:|-------:|
| 0–199 | 281 | 4419 | **4395** | 4330 |
| 200–249 | 54 | 4358 | 4335 | 4327 |
| 250–299 | 83 | 4363 | 4335 | 4327 |
| 300–499 | 353 | 4386 | 4348 | 4327 |
| 500–878 | 731 | 4370 | 4335 | 4323 |

The 95th percentile falls from 4395 to 4335 — about 60 mV, three rungs — between
the first band and everything after cycle 200. A flat 4340 mV ceiling from day
one could not produce 4395 mV at cycle 99. The middle rungs (4380, 4360) are not
resolvable: those two bands hold only 137 samples and most sessions end before
the constant-voltage phase.

### 3. The capacity curve cannot settle it

Smoothing NCC and looking for step drops finds **53 steps over 876 cycles**: a
median of **11 mAh**, an interquartile range of 9 to 17, one every 16.5 cycles.

The three largest are gauge recalibrations, not nodes:

| Cycle | `Qmax0` | NCC across the step |
|------:|--------:|--------------------:|
| 196 | 5251 → 5130 (−121) | 4988 → 4796 (**−192**) |
| 427 | 5126 → 4984 (−142) | 4787 → 4592 (**−195**) |
| 785 | 4918 → 4818 (−100) | 4581 → 4499 (**−82**) |

Those three account for **469 of the 761 mAh** total loss, **62%**. At the nodes
themselves the nearest steps are **14 mAh** around cycle 250 and **10 mAh**
around cycle 300 — the median step is 11, and a step landing there by chance is
about a **12%** event. The nodes cannot be read out of this curve.

If three voltage steps cost 10 to 14 mAh each, that is 30 to 42 mAh, **4 to 6%**
of the loss: real, but inside the noise of the gauge.

### What the five-minute telemetry adds

`BDC_SBC` carries terminal voltage, but only from 2025-11-26 (cycle ~500). Inside
that window it confirms the ceiling independently: on 2026-03-15 the pack sits at
4340 mV from 90% to 99% while the current tapers from 1585 to 508 mA, a textbook
constant-voltage phase.

### What would settle it

`VacVoltageLimit` from before cycle 300. Nothing in the archive can supply it —
`BDC_OBC`, `BDC_SBC` and `BDC_SmartCharging` all rotate at about 13 months and
powerlog rolls on a similar schedule, so the early ceiling is gone on this
device.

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
