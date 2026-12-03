# What the BatteryBDC archive adds

The `BatteryBDC` files in a sysdiagnose reach back to the flash date
(2026-07-05), four and a half months before the oldest analytics snapshot.
They turn several inferences in [`findings.md`](findings.md) into direct
observations, and they show one thing the diary could not.

Data lives in [`../devices/iphone-17/bdc/`](../devices/iphone-17/bdc/), 304
daily samples at about 01:10 and 13:10, plus 5-minute telemetry.

## 1. The 4500 mV ceiling is directly observed

[`voltage-nodes.md`](voltage-nodes.md) called a 4500 mV reading "unobtainable"
and leaned on `MaximumPackVoltage = 4496 mV` as indirect proof that a higher
ceiling once applied. `BDC_OBC` records `VacVoltageLimit` itself:

| Reading | Samples | Period |
|---------|--------:|--------|
| 4500 mV | 1,154 | 2026-07-05 → 2026-11-06 19:32 |
| 4480 mV | 175 | 2026-11-06 19:42 → 2026-12-03 |

The transition is bracketed to **ten minutes**: 4500 at 19:32:50, 4480 at
19:42:51 on 2026-11-06. Interpolating the cycle counter between the samples at
13:13 (cycle 198) and 01:13 (cycle 199) puts the step at cycle **198.5**.

So the step is not "already active at the node itself"; it fires about one and
a half cycles *before* cycle 200. The 4.50 V nameplate is confirmed — the
software target sat exactly 0.020 V below it for four months.

## 2. Qmax recalibration is visible, twice

`BDC_Daily` carries `Qmax0`, the gauge's chemical capacity for cell 0:

| Date | Cycle | Qmax0 | NCC that day |
|------|------:|------:|-------------:|
| 2026-08-23 01:10 | 87 | 3865 → 3849 | 3720 → 3715 |
| 2026-08-24 01:11 | 87 | 3849 → 3839 | 3715 → 3709 |
| 2026-10-01 01:13 | 139 | 3839 → 3824 | 3694 → 3689 |

The second one is the update the analytics snapshot reports as
`CycleCountLastQmax = 138`, which [`findings.md`](findings.md) called
unobtainable. It lands inside the 126 → 152 cycle cliff, and the numbers line
up: `Qmax0` drops **15 mAh** at cycle 139 and `NCC` drops **15 mAh** over the
following six days (3694 → 3679).

The August update is a second instance, previously unknown, and it behaves the
same way: `Qmax0` gives up **26 mAh** and `NCC` slides **20 mAh** over four
days (3720 → 3700).

Two cases, same shape. The first cliff is a gauge recalibration, not
chemistry — and it happens in a staircase across several days rather than as a
single step, which is why it looked like a smooth decline.

## 3. The 200-node cliff is the voltage step

`NCC` falls from **3676 mAh** at cycle 198 to **3657 mAh** at cycle 199, a
**19 mAh** drop between 2026-11-06 13:13 and 2026-11-07 01:13. The voltage
step above sits inside that window, ten hours earlier. Two independent records
of the same event, and the observed drop is close to the −15.9 mAh the node
model predicted.

## 4. The usage rate is falling

| Window ending 2026-12-03 | Cycles/day |
|--------------------------|-----------:|
| last 14 days | 1.14 |
| last 30 days | 1.27 |
| last 60 days | 1.45 |
| 94 days (the diary window) | 1.43 |
| 151 days, since the flash | 1.42 |

Monthly, on the gauge: July 2.00, August 1.47, September 1.38, October 1.63,
November 1.31.

The forecast uses **1.26** cycles/day, taken from the charging diary. That
number happens to sit between the true 30-day (1.27) and 14-day (1.14) rates,
so it remains a defensible forward estimate — but for a reason nobody had
checked. The 94-day true rate is 1.43, not 1.26.

## 5. The diary records 89% of the gauge's throughput

Over the same 94 days the diary sums to **118.08** equivalent cycles while the
gauge advances **133**. Integrating `BDC_SBC` gives **1844 Wh** of discharge,
which at 14.13 Wh per cycle is **130.4** cycles — within 2% of the gauge, so
the gauge is right and the diary is missing about a ninth of its throughput.

The 3.3 sessions/day the BDC finds against the diary's 4.05 also shows the two
count sessions differently: the 30-minute rule merges short top-ups that the
diary records separately, so a session count is not a throughput measure.

## 6. Charging behaviour, measured rather than transcribed

501 sessions over 151 days: 21.9 minutes on average, 10,946 minutes in total
(182.4 hours), peak power **24.74 W**, hottest session **49.29 °C**.

| Month | Sessions | Mean peak W | Mean max °C |
|-------|---------:|------------:|------------:|
| July | 93 | 16.82 | 41.8 |
| August | 104 | 19.63 | 44.4 |
| September | 89 | 20.64 | 45.4 |
| October | 122 | 19.58 | 44.4 |
| November | 86 | 20.22 | 40.4 |

Charger negotiation splits 1,281 samples at 20 W against 907 at 40 W. State of
charge never exceeded **97%** in 151 days and never reached 100%, which is
consistent with a limit that stops sessions before full.

## 7. `TotalOperatingTime` is offset by storage

At the flash the battery already reported **1772 h** of operating time against
16 cycles, so the lifetime average of 23.6 h/cycle mostly measures how long the
cell sat powered in inventory. The marginal rate is **16 to 19 h/cycle**
through the record. The comparison in [`voltage-nodes.md`](voltage-nodes.md)
between `iphone-17` (23.9 h/cycle) and `reference-03` (19.1 h/cycle) is
therefore probably a difference in storage time, not in use.

## 8. Can the repository run on BDC alone?

Mostly, but not entirely. The two sources measure the same gauge from different
angles, and a few fields exist only on one side.

| Quantity | Analytics snapshot | BatteryBDC | Relationship |
|----------|--------------------|------------|--------------|
| Sampling | 1 per day, generated 08:00, carries the gauge write time | 2 per day, about 01:10 and 13:10 | denser, but no write time |
| History | 25 days | 304 samples over 151 days | BDC only |
| `CycleCount` | 0 to 2 behind | read live | same field, different moment |
| NCC | 22 of 25 shared dates identical, 3 differ by 1 mAh | same field | interchangeable |
| Capacity percent | `maximum_capacity_percent_reported` 101 | `MaxCapacityPercent` 103 → 102 → 101 | **different fields, not interchangeable** |
| `VacVoltageLimit` | one value per day | 10-minute resolution plus plug state | BDC finer |
| Charging sessions | none | 501 runs with power and temperature | BDC only |
| `AppleRawMaxCapacity` | yes | none | analytics only |
| `average_temperature_c` | yes, e.g. 28 °C on 12-02 | hourly mean 26.24 °C | different aggregation, cannot be reproduced |
| `gauge_update_time_utc` | yes | none | needed to spot a stale re-report |
| `TotalOperatingTime` | daily | weekly (`BDC_Weekly`) | same field, coarser |
| `Qmax` / `WeightedRa` | daily | daily (`Qmax0`, `WeightedRa`) | same field |

On the 25 dates both sources cover, the cycle difference is 0 on 6 dates, +1 on
16 and +2 on 3 — BDC is never behind, because it reads the gauge when it is
sampled while the analytics file records the last gauge write.

**What it would cost to switch.** BDC needs a sysdiagnose: about 3 minutes, an
unlocked device and a 324 MB download. Analytics arrives as one small file per
day from a 7-day window. A daily BDC capture is therefore not a replacement for
the daily import — it is the weekly history pass. The workable split is BDC as
the history and curve source, analytics as the daily anchor that carries the
fields BDC does not have.

## What this does not settle

- `TimeAtHighSoc` is a 10-value blob whose buckets are not documented; it moves
  at cycles 75 and 87 and nothing here depends on it.
- `BDC_OBC` samples on plug events rather than on a clock, so the 4500 mV
  period is bounded by 1,154 samples but not uniformly in time.
- `BDC_SBC` samples every five minutes; anything shorter is invisible.
- The per-application Powerlog is in the same archive but its daily energy
  totals do not reconcile (see [`corrections.md`](corrections.md) §14), so
  nothing here uses it.
