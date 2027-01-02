# Analytics evidence — 2026-11-15 snapshot

Source: iOS daily analytics file (`bug_type 211`, NDJSON, generated 08:00
local). 863 records. Parsed with
[`scripts/extract_analytics.py`](../../scripts/extract_analytics.py) into
[`analytics/2026-11-15.json`](analytics/2026-11-15.json).

The raw `.ips` file is **not** published: it contains `deviceId`, UUIDs,
`incident_id`, carrier/country, SKU and other identifiers. Only a whitelist
of numeric battery fields is emitted.

---

## 1. The 200-cycle voltage step is CONFIRMED

| Field | Value | Meaning |
|-------|-------|---------|
| `last_value_VacVoltageLimit` | **4480 mV = 4.480 V** | currently effective charge-voltage ceiling |
| `last_value_CycleCount` | **200** (11-09 file) | the step is active at the node itself |
| `last_value_MaximumPackVoltage` | 4496 mV = 4.496 V | **lifetime** peak pack voltage |

The nameplate hardware ceiling is 4.50 V. The **live** software target is
**4.48 V**, exactly the −0.02 V step predicted for the 200-cycle node in
[`voltage-nodes.md`](../../docs/voltage-nodes.md). The 11-09 file shows this at
`CycleCount = 200` exactly, not 201 or later.

This resolves the open question in `docs/findings.md`: the pending
"charge to 100% and read the voltage" experiment is no longer needed. The
analytics file reports the configured limit directly.

### 1.1 The pre-200 voltage, without a pre-200 file

iOS retains only ~7–8 days of analytics, so no *analytics* snapshot with
`CycleCount < 200` is obtainable. The BatteryBDC archive is not bound by that
window: `BDC_OBC` holds 1,154 samples at **4500 mV** up to 2026-11-06 19:32 and
4480 mV from 19:42, which dates the step to cycle **198.5** — see
[`docs/bdc-findings.md`](../../docs/bdc-findings.md) §1. The physical argument
below was written before that archive was read, and it reaches the same
conclusion:

| Quantity | Value | Relation |
|----------|-------|----------|
| `MaximumPackVoltage` (lifetime peak) | **4496 mV** | 16 mV **above** the current 4480 mV target |
| Nameplate / 1–199 band | 4500 mV | only 4 mV above the peak |
| Current software target | 4480 mV | cannot produce a 4496 mV pack voltage |

`MaximumPackVoltage` is a lifetime maximum (paired with
`MinimumPackVoltage = 2765`), constant across all <!--v:snap_word-->fifty-five<!--/--> archived snapshots.
A pack cannot reach 4496 mV while the charge target is 4480 mV, so the peak
was necessarily recorded **before** the step, under the ~4.50 V target.

**When was that peak recorded?** The <!--v:span_days-->153<!--/-->-day charging diary (from 09-01)
never exceeds **<!--v:soc_end_max-->96<!--/-->% SOC** — <!--v:ge80_n-->5<!--/--> sessions reach ≥80%
(<!--v:ge80_list-->80/80/91/95/96<!--/-->), one of them above an 80% limit — and the
termination SOC piles up at <!--v:top_a-->77<!--/-->% (<!--v:top_a_n-->31<!--/--> sessions) and <!--v:top_b-->72<!--/-->% (<!--v:top_b_n-->29<!--/--> sessions),
consistent with **unplugging before the 80% Charge Limit** (enabled as a
safety net, as reported). A
near-full charge is required to reach ~4.50 V, so no session inside the log
window could have produced 4496 mV.

Back-projecting the cycle counter: the diary's 09-01…09-18 equivalent full
cycles are 21.26, and the 09-19 export reads `CycleCount = 122`, giving
**≈101 cycles on 09-01** (the 09-19→11-05 rate is 1.53/day). `DOFU =
2026-03-05`, so there are ~180 days before the diary starts. Conclusion:

> The 4496 mV peak was left by a **full charge before 09-01**, at roughly
> 100 cycles or fewer — well inside the 1–199 band (4500 mV). It is a
> fossil from the pre-limit era, not a recent event.

This is indirect evidence (the peak is a measured pack voltage, not a
configured target), but it closes the qualitative gap: the device did once
run at a voltage ceiling above 4.48 V, consistent with 4.50 → 4.48. It also
means a later full charge, including an iOS calibration charge, would not
refresh this peak under the current 4480 mV target.

**What the analytics alone cannot recover**: the 4500 mV reading and the
moment of the step. The BDC archive supplies both — 4500 mV until 2026-11-06
19:32, 4480 mV from 19:42 — so this section's physical argument is now a
corroboration rather than the only evidence.

---

## 2. The health-table columns are now identified exactly

| Published column | Actual analytics field | Value |
|------------------|------------------------|-------|
| `Cycl.` | `CycleCount` | 208 |
| `Raw Capacity` | `AppleRawMaxCapacity` | 3692 |
| `Nominal Capacity` | `NominalChargeCapacity` | 3659 |
| `Nominal Health` | derived: `NCC / 3692 × 100` | 99.106% |
| `Min Soc` | **`DailyMinSoc`** | 39 |
| `iOS` | header `os_version` | 26.4.2 |
| `Hrs Soc` | no matching field found | 0 in export |

`Min Soc` = **minimum SOC of that day**, not the SOC at read time — now
confirmed, not inferred. `Hrs Soc` remains unexplained; no field in the file
obviously corresponds to it.

Two corrections to earlier notes:

- `Raw Capacity` is `AppleRawMaxCapacity`, a gauge estimate that happened to
  equal the nameplate 3692 at this snapshot. It is **not** the health
  denominator; the denominator is the fixed nameplate rated capacity.
- `MaximumCapacityPercent` in the analytics is **101**, which does **not**
  equal the exported `Nominal Health` 99.11%. See **§6** for the full
  distinction — these are different quantities and the gap matters.

---

## 6. Two different "battery health" numbers

There are **two** percentages in this dataset. conflating them is wrong.

| | `Nominal Health` (export) | `MaximumCapacityPercent` (analytics) |
|---|---|---|
| Source | third-party export tool | Apple's own gauge field (`last_value_MaximumCapacityPercent`) |
| Formula | `NominalChargeCapacity / 3692 × 100` (verified ≤0.005 pp over 6 rows) | Apple internal algorithm, uses its own design-capacity / calibration baseline — **not** a simple division by 3692 |
| <!--v:base_md-->01-01<!--/--> value | **<!--v:base_health_two-->96.94<!--/-->%** | **<!--v:apple-->98<!--/-->** (integer) |
| <!--v:first_md-->11-09<!--/--> … <!--v:base_md-->01-01<!--/--> | 99.079 → <!--v:base_health-->96.939<!--/--> (and 99.54 → 99.11 across the 6-row export) | **101 on all <!--v:snap_word-->fifty-five<!--/--> days, unchanged** |
| Granularity | 0.01 pp, derived from mAh | coarse integer, only moves on recalibration |
| What it is | a ratio of two published numbers | the value Apple's battery-health feature uses (per multiple iOS analytics references) |

**Why the 1.89 pp gap?** With the nameplate 3692 as denominator, NCC 3659
gives 99.11%. Apple's 101 implies a different baseline (roughly
3659/1.01 ≈ 3623 mAh), i.e. its internal design capacity / calibration
reference is lower than the nameplate rated capacity. `QmaxCell0 = 3824`
and `MaximumFCC = 3837` are yet other quantities (cell chemical capacity and
full-charge-capacity extremes), neither of which is that baseline. We do
**not** know Apple's exact formula and do not guess one.

A second, 1420-cycle device makes this unmistakable. With its 2815 mAh
nameplate: `NCC / rated = 57.66%` but Apple reports **73** — a **15.34 pp**
gap, versus only 1.89 pp on `iphone-17`. Two devices show the gap is not a
fixed offset or rounding; Apple uses its own calibrated baseline. See
[`devices/reference-01/README.md`](../reference-01/README.md).
**Third device — sign reversal, unexplained.** `reference-02` (2919
cycles, **original battery**, confirmed on the device) gives `NCC/nameplate =
71.13%` vs Apple **67**, a **−4.13 pp** gap. So the "gap grows with age"
statement above does **not** generalise — with three devices the gap is
clearly device-dependent. Apple's implied baseline there is 3301 mAh,
**6% above** the 3110 mAh nameplate, whereas it is below the nameplate on
the other two devices. We do not know why and do not guess. See
[`devices/reference-02/README.md`](../reference-02/README.md) §2. What
remains firm: `MaximumCapacityPercent` is not `NCC / nameplate`.

**Consequence for this repo's conclusions**: the −0.43 pp "cliff", the
stepwise-decay model and the 16×-noise argument all describe the **export
tool's NCC-derived ratio**, not `MaximumCapacityPercent`. Apple's own
health field stayed at 101 throughout the 200-cycle step — so the step is
**not visible in Apple's displayed battery health**. It is visible in the
gauge's `NominalChargeCapacity` (3675 → 3658 mAh) and in
`VacVoltageLimit` (4500 → 4480 mV).

Which is "accurate"? Both are internally consistent for their own
definitions. `Nominal Health` is exactly reproducible from published mAh,
which makes it the better **measurement signal** for this analysis;
`MaximumCapacityPercent` is what the OS reports to the user. Neither is a
direct laboratory measurement of cell capacity. Both are exposed in
[`analytics-timeline.csv`](analytics-timeline.csv) side by side.

### References for field semantics

- [How to check Battery Health on iPadOS/macOS (DEV)](https://dev.to/tetra2000/how-to-check-battery-health-on-ipadosmacos-154) — `last_value_MaximumCapacityPercent` "seems to be 'Battery Health' which [is] available on iPhone"; `NominalChargeCapacity` is the normalized value used to calculate it.
- [iPad Battery Health (Lei Mao)](https://leimao.github.io/blog/iPad-Battery-Health/) — uses `MaximumCapacityPercent` to obtain battery health on iPad, where Settings has no such page.
- [Apple StackExchange: interpreting iPhone analytics battery data](https://apple.stackexchange.com/questions/458960/how-to-interpret-the-very-rich-iphone-analytics-data-about-battery-use-health) — discussion showing `MaximumCapacityPercent` can exceed 100 (e.g. 103 after a battery swap), confirming it is a calibrated relative figure, not a simple mAh ratio.


---

## 3. The first cliff (126→152 cycles) has a candidate cause

`CycleCountLastQmax = 138` — the last Qmax (gauge chemical-capacity)
recalibration happened at cycle **138**, which falls *inside* the 126→152
interval where the first −0.41 pp step occurred.

Supporting gauge state at 208 cycles:

| Field | Value |
|-------|-------|
| `QmaxCell0` | 3824 mAh |
| `MaximumQmax` / `MinimumQmax` | 3901 / 3824 mAh |
| `NCCMax` / `NCCMin` | 3780 / 3657 mAh |
| `MaximumFCC` / `MinimumFCC` | 3837 / 3543 mAh |
| `CycleCountLastQmax` | 138 |

So the two cliffs plausibly have **different** causes:

| Interval | Cycles | Δ health | Likely cause |
|----------|--------|----------|--------------|
| 09-23 → 10-13 | 126→152, contains **138** | −0.41 pp | Qmax / gauge recalibration |
| 11-05 → 11-09 | 194→200, ends at the **200** node | −0.43 pp | `VacVoltageLimit` 4500→4480 |

This is a hypothesis, not yet proven: the <!--v:snap_word-->fifty-five<!--/--> analytics files available all
sit at <!--v:cycle_range-->200–282<!--/--> cycles, i.e. at or after the step. An analytics snapshot from
**before 200 cycles** (and ideally one from around 138) would show whether
`VacVoltageLimit` was 4500 mV and
whether the Qmax update coincides with the first drop.

---

## 4. Other useful state

| Field | Value | Note |
|-------|-------|------|
| `AverageTemperature` | 29 | gauge-reported average |
| `BatteryHealthMetric` | 77 | opaque |
| `WeightedRa` / `ChemicalWeightedRa` | 75 / 75 | resistance metric |
| `TotalOperatingTime` | 4928 h | ≈205 days |
| `DailyMaxSoc` / `DailyMinSoc` | 63 / 39 | undocumented gauge counters |
| `SlowChargingReason` | 0 | no slow-charge flag that day |
| `BatteryCellDisconnectCount` | 0 | no disconnect |
`DailyMaxSoc` / `DailyMinSoc` are **not** the day's SOC range: no 24-hour
window reproduces them against the charging diary (see
[`../../docs/corrections.md`](../../docs/corrections.md) §13). Treat them as
undocumented gauge counters.

| `DOFU` | 2026-03-05 | first-use date (not published in CSV) |

`BatteryTimeAtHighSocLast` bins 0–9: `[21, 12, 7, 0, 0, 18, 10, 7, 1, 0]`
— time spent in high-SOC bands, consistent with the log's shallow charging
pattern.

---

## 5. What to send next

Any `.ips.ca.synced` / `.ips` daily analytics file works, **one per date**.
The parser reads the first header line plus two named records
(`BatteryConfigValueHistogramFinal_V2`, `VacVoltageLimit`), so partial or
aggregated files are fine as long as those records are present. The header
timestamp determines the archive filename — no manual naming needed.

**Retention limit**: iOS keeps only about 7 days of analytics. The <!--v:snap_word-->fifty-five<!--/-->
files archived here (<!--v:first_md-->11-09<!--/--> … <!--v:base_md-->01-01<!--/-->) are the complete obtainable *analytics*
window. No pre-200 analytics snapshot exists, and none near cycle 138 either;
both gaps are covered by the BatteryBDC archive instead (`BDC_OBC` for the
4500 mV period, `BDC_Daily` for the `Qmax0` step at cycle 139). See §1.1 and
[`docs/bdc-findings.md`](../../docs/bdc-findings.md).

Still worth sending as new files appear:

1. **Cycle 250 (~2026-12-12)** — expect `VacVoltageLimit = 4460 mV`; this is
   fully observable with the rolling 7-day window and would confirm the
   node table's next step.
2. **Cycle 300 (~2027-01-14)** — expect 4440 mV.
3. Any intermediate dates — to keep the health/cycle timeline continuous.

Import any number at once; the timeline CSV is rebuilt from the full archive:

```sh
python3 scripts/extract_analytics.py --archive \
    /path/Analytics-2026-09-19.ips /path/Analytics-2026-10-13.ips
python3 scripts/verify.py
```

### Current timeline

<!--b:timeline_en-->

| Date (file) | Gauge `UpdateTime` (UTC) | Cycles | `VacVoltageLimit` | Band | `AppleRawMaxCapacity` | NCC | Health | DailyMinSoc |
|-------------|--------------------------|--------|-------------------|------|------------------------|-----|--------|-------------|
| 2026-11-09 | 11-08 09:08:37 | **200** | 4480 mV (4.48V) | 200–249 ✓ | 3707 | 3658 | 99.079% | 33 |
| 2026-11-10 | 11-09 13:58:20 | 202 | 4480 mV (4.48V) | 200–249 ✓ | 3708 | 3658 | 99.079% | 17 |
| 2026-11-11 | 11-10 14:03:43 | 203 | 4480 mV (4.48V) | 200–249 ✓ | 3678 | 3658 | 99.079% | 30 |
| 2026-11-12 | 11-10 14:03:43 (stale) | 203 | 4480 mV (4.48V) | 200–249 ✓ | 3678 | 3658 | 99.079% | 30 |
| 2026-11-13 | 11-12 06:04:09 | 205 | 4480 mV (4.48V) | 200–249 ✓ | 3690 | 3658 | 99.079% | 19 |
| 2026-11-14 | 11-13 15:15:07 | 207 | 4480 mV (4.48V) | 200–249 ✓ | 3683 | 3659 | 99.106% | 31 |
| 2026-11-15 | 11-14 14:40:15 | 208 | 4480 mV (4.48V) | 200–249 ✓ | 3692 | 3659 | 99.106% | 39 |
| 2026-11-16 | 11-15 15:48:23 | 209 | 4480 mV (4.48V) | 200–249 ✓ | 3708 | 3660 | 99.133% | 15 |
| 2026-11-17 | 11-16 18:08:15 | 212 | 4480 mV (4.48V) | 200–249 ✓ | 3681 | 3660 | 99.133% | 15 |
| 2026-11-18 | 11-16 18:08:15 (stale) | 212 | 4480 mV (4.48V) | 200–249 ✓ | 3681 | 3660 | 99.133% | 15 |
| 2026-11-19 | 11-18 00:10:45 | 213 | 4480 mV (4.48V) | 200–249 ✓ | 3692 | 3660 | 99.133% | 26 |
| 2026-11-20 | 11-19 03:29:39 | 215 | 4480 mV (4.48V) | 200–249 ✓ | 3667 | 3660 | 99.133% | 26 |
| 2026-11-21 | 11-20 04:10:58 | 216 | 4480 mV (4.48V) | 200–249 ✓ | 3688 | 3660 | 99.133% | 20 |
| 2026-11-22 | 11-21 07:03:01 | 217 | 4480 mV (4.48V) | 200–249 ✓ | 3700 | 3660 | 99.133% | 17 |
| 2026-11-23 | 11-22 09:12:28 | 219 | 4480 mV (4.48V) | 200–249 ✓ | 3705 | 3660 | 99.133% | 27 |
| 2026-11-24 | 11-23 14:57:46 | 220 | 4480 mV (4.48V) | 200–249 ✓ | 3679 | 3660 | 99.133% | 36 |
| 2026-11-25 | 11-23 14:57:46 (stale) | 220 | 4480 mV (4.48V) | 200–249 ✓ | 3679 | 3660 | 99.133% | 36 |
| 2026-11-26 | 11-25 02:49:11 | 222 | 4480 mV (4.48V) | 200–249 ✓ | 3693 | 3661 | 99.160% | 38 |
| 2026-11-27 | 11-26 04:08:14 | 223 | 4480 mV (4.48V) | 200–249 ✓ | 3687 | 3661 | 99.160% | 37 |
| 2026-11-28 | 11-27 04:20:36 | 224 | 4480 mV (4.48V) | 200–249 ✓ | 3698 | 3661 | 99.160% | 27 |
| 2026-11-29 | 11-28 04:21:02 | 225 | 4480 mV (4.48V) | 200–249 ✓ | 3695 | 3661 | 99.160% | 17 |
| 2026-11-30 | 11-29 04:21:29 | 226 | 4480 mV (4.48V) | 200–249 ✓ | 3700 | 3661 | 99.160% | 22 |
| 2026-12-01 | 11-30 04:34:27 | 227 | 4480 mV (4.48V) | 200–249 ✓ | 3684 | 3661 | 99.160% | 24 |
| 2026-12-02 | 12-01 04:35:13 | 228 | 4480 mV (4.48V) | 200–249 ✓ | 3714 | 3661 | 99.160% | 25 |
| 2026-12-03 | 12-02 05:51:00 | 229 | 4480 mV (4.48V) | 200–249 ✓ | 3697 | 3661 | 99.160% | 52 |
| 2026-12-04 | 12-03 11:30:37 | 230 | 4480 mV (4.48V) | 200–249 ✓ | 3704 | 3661 | 99.160% | 18 |
| 2026-12-05 | 12-04 11:31:02 | 233 | 4480 mV (4.48V) | 200–249 ✓ | 3710 | 3661 | 99.160% | 21 |
| 2026-12-06 | 12-05 17:37:20 | 235 | 4480 mV (4.48V) | 200–249 ✓ | 3710 | 3662 | 99.187% | 19 |
| 2026-12-07 | 12-06 08:50:45 | 236 | 4480 mV (4.48V) | 200–249 ✓ | 3716 | 3662 | 99.187% | 18 |
| 2026-12-08 | 12-07 11:32:58 | 239 | 4480 mV (4.48V) | 200–249 ✓ | 3662 | 3662 | 99.187% | 20 |
| 2026-12-09 | 12-08 17:34:31 | 241 | 4480 mV (4.48V) | 200–249 ✓ | 3697 | 3662 | 99.187% | 15 |
| 2026-12-10 | 12-09 16:27:03 | 243 | 4480 mV (4.48V) | 200–249 ✓ | 3698 | 3661 | 99.160% | 30 |
| 2026-12-11 | 12-10 18:42:19 | 245 | 4480 mV (4.48V) | 200–249 ✓ | 3712 | 3661 | 99.160% | 11 |
| 2026-12-12 | 12-11 19:17:47 | 247 | 4480 mV (4.48V) | 200–249 ✓ | 3706 | 3660 | 99.133% | 24 |
| 2026-12-13 | 12-12 23:25:44 | 248 | 4480 mV (4.48V) | 200–249 ✓ | 3683 | 3660 | 99.133% | 45 |
| 2026-12-14 | 12-12 23:25:44 (stale) | 248 | 4460 mV (4.46V) | 200–249 ✗ | 3683 | 3660 | 99.133% | 45 |
| 2026-12-15 | 12-14 02:29:51 | 250 | 4460 mV (4.46V) | 250–299 ✓ | 3587 | 3580 | 96.966% | 22 |
| 2026-12-16 | 12-15 08:41:02 | 252 | 4460 mV (4.46V) | 250–299 ✓ | 3588 | 3580 | 96.966% | 16 |
| 2026-12-17 | 12-16 09:03:45 | 253 | 4460 mV (4.46V) | 250–299 ✓ | 3562 | 3580 | 96.966% | 31 |
| 2026-12-18 | 12-17 10:03:16 | 255 | 4460 mV (4.46V) | 250–299 ✓ | 3594 | 3580 | 96.966% | 19 |
| 2026-12-19 | 12-18 13:38:14 | 256 | 4460 mV (4.46V) | 250–299 ✓ | 3585 | 3580 | 96.966% | 19 |
| 2026-12-20 | 12-19 13:58:30 | 258 | 4460 mV (4.46V) | 250–299 ✓ | 3590 | 3580 | 96.966% | 16 |
| 2026-12-21 | 12-20 17:23:17 | 260 | 4460 mV (4.46V) | 250–299 ✓ | 3611 | 3579 | 96.939% | 26 |
| 2026-12-22 | 12-21 19:24:38 | 261 | 4460 mV (4.46V) | 250–299 ✓ | 3612 | 3579 | 96.939% | 10 |
| 2026-12-23 | 12-22 04:43:17 | 261 | 4460 mV (4.46V) | 250–299 ✓ | 3591 | 3579 | 96.939% | 10 |
| 2026-12-24 | 12-23 18:27:01 | 265 | 4460 mV (4.46V) | 250–299 ✓ | 3576 | 3578 | 96.912% | 22 |
| 2026-12-25 | 12-24 20:20:09 | 267 | 4460 mV (4.46V) | 250–299 ✓ | 3625 | 3578 | 96.912% | 14 |
| 2026-12-26 | 12-24 20:20:09 (stale) | 267 | 4460 mV (4.46V) | 250–299 ✓ | 3625 | 3578 | 96.912% | 14 |
| 2026-12-27 | 12-26 09:25:59 | 269 | 4460 mV (4.46V) | 250–299 ✓ | 3530 | 3579 | 96.939% | 14 |
| 2026-12-28 | 12-27 04:36:39 | 270 | 4460 mV (4.46V) | 250–299 ✓ | 3552 | 3579 | 96.939% | 29 |
| 2026-12-29 | 12-28 11:55:01 | 273 | 4460 mV (4.46V) | 250–299 ✓ | 3594 | 3579 | 96.939% | 16 |
| 2026-12-30 | 12-29 14:52:47 | 276 | 4460 mV (4.46V) | 250–299 ✓ | 3615 | 3579 | 96.939% | 34 |
| 2026-12-31 | 12-30 15:21:23 | 278 | 4460 mV (4.46V) | 250–299 ✓ | 3606 | 3579 | 96.939% | 17 |
| 2027-01-01 | 12-31 21:47:54 | 280 | 4460 mV (4.46V) | 250–299 ✓ | 3618 | 3579 | 96.939% | 19 |
| 2027-01-02 | 01-01 13:26:53 | **282** | 4460 mV (4.46V) | 250–299 ✓ | 3540 | 3580 | 96.966% | 20 |

<!--/b-->

Full machine-readable version:
[`analytics-timeline.csv`](analytics-timeline.csv). Each import adds a row;
`verify.py` asserts every row's voltage matches its node band.

### 5.0 The 11-09 snapshot: 4480 mV by cycle 200

The 2026-11-09 file reports **`CycleCount = 200`** together with
`VacVoltageLimit = 4480 mV` and `NCC = 3658` (99.079%). The software target
has **already stepped down at exactly 200 cycles** — not at 201 or later.
This is the strongest device-level confirmation of the cycle-node rule in
this dataset.

Combined with the 11-05 export (cycle 194, NCC 3675, 99.54%):

- The −17 mAh / −0.46 pp drop happened **within cycles 194 → 200** — 6
  cycles over 4 days (1.50 cycles/day). The window ends exactly at the 200
  node, so the voltage step and the capacity cliff are coincident with it.
- The 11-09 file is **independent**: its gauge state was written at
  `UpdateTime = 2026-11-08T09:08:37Z` = **2026-11-08 17:08 local (+0800)**,
  and `CycleCount`, `TotalOperatingTime`, SOC range and Raw all differ from
  11-10. So the step is bounded to **no later than 2026-11-08 17:08 local**.
- <!--v:snap_word_cap-->Fifty-five<!--/--> consecutive snapshots (<!--v:cycle_list-->200/202/203/203/205/207/208/209/212/212/213/215/216/217/219/220/220/222/223/224/225/226/227/228/229/230/233/235/236/239/241/243/245/247/248/248/250/252/253/255/256/258/260/261/261/265/267/267/269/270/273/276/278/280/282<!--/-->) all show NCC
  <!--v:ncc_range-->3578–3662<!--/--> and 4480 mV: a stable post-step state, not a transient.
- Note 11-09 was a light-use day: `DailyMinSoc = 33`, `DailyMaxSoc = 42`
  (only a 9-point SOC band), consistent with the cycle counter sitting at
  exactly 200 all day.

**11-11 and 11-12 are the same gauge snapshot.** Their
`BatteryConfigValueHistogramFinal_V2` payloads are byte-identical except for
the aggregate `Count` (5 vs 2), and both carry
`UpdateTime = 2026-11-10T14:03:43Z` = **2026-11-10 22:03 local (+0800)**.
The gauge did not refresh during the 11-11 08:00 → 11-12 08:00 window, so
the 11-12 file is not an independent observation. `verify.py` flags (but
does not fail on) consecutive files with identical battery state.

`gauge_update_time_utc` is now a whitelisted field in
`analytics-timeline.csv`, so each row records when its battery state was
actually written rather than when the file was generated.

- A snapshot from 11-06 … 11-08 would show 4500 mV, but iOS retains only
  ~7–8 days of analytics. `BDC_OBC` covers that window directly and puts the
  switch at 2026-11-06 19:42.

**Noise scale.** Over the <!--v:snap_word-->fifty-five<!--/--> archived files NCC varies by only **1 mAh =
0.027 pp** (including a +1 mAh rebound), while `AppleRawMaxCapacity` swings
**<!--v:raw_list-->3707 → 3708 → 3678 → 3678 → 3690 → 3683 → 3692 → 3708 → 3681 → 3681 → 3692 → 3667 → 3688 → 3700 → 3705 → 3679 → 3679 → 3693 → 3687 → 3698 → 3695 → 3700 → 3684 → 3714 → 3697 → 3704 → 3710 → 3710 → 3716 → 3662 → 3697 → 3698 → 3712 → 3706 → 3683 → 3683 → 3587 → 3588 → 3562 → 3594 → 3585 → 3590 → 3611 → 3612 → 3591 → 3576 → 3625 → 3625 → 3530 → 3552 → 3594 → 3615 → 3606 → 3618 → 3540<!--/--> mAh = <!--v:raw_range-->186<!--/--> mAh = <!--v:raw_range_pp-->5.038<!--/--> pp**.
The raw estimate is ~**<!--v:raw_ratio-->186<!--/-->× noisier** than the nominal capacity, which is
exactly why it is not used for the health figure. The −0.43 pp cliff is ~16×
the daily NCC noise, so it is a real step, not sampling jitter.

### 5.1 Two findings from the 11-14 snapshot

**(a) `AppleRawMaxCapacity` moves while `NominalChargeCapacity` does not.**
Between consecutive daily snapshots (207 → 208 cycles):

| Field | 11-14 | 11-15 | Δ |
|-------|-------|-------|---|
| `AppleRawMaxCapacity` | 3683 | 3692 | **+9 mAh** |
| `NominalChargeCapacity` | 3659 | 3659 | 0 |
| `Nominal Health` | 99.106% | 99.106% | 0 |
| `VacVoltageLimit` | 4480 | 4480 | 0 |

This is direct evidence that `Raw Capacity` is a drifting gauge estimate
that does **not** enter the health percentage — previously inferred only from
the 6-row export. All FCC/Qmax/NCC aggregates are also identical across the
two days; only the raw estimate moved.

**(b) The nameplate convergence was coincidental.** At the 11-15 sample,
`AppleRawMaxCapacity` happened to equal 3692 (the nameplate). The 11-14 file
shows it was 3683 the day before. It is not a fixed design-capacity field.

**(c) The −0.43 pp cliff is bracketed by analytics, dated by BatteryBDC.** The
analytics window is cycles 194 → 200, with 4480 mV already active at cycle 200
and the 11-09 file's `UpdateTime` bounding the step to no later than
2026-11-08 17:08 local. `BDC_OBC` then dates it to 2026-11-06 19:42 (cycle
198.5), inside that bracket.

### 5.2 Aggregation window (why the cross-check is not exactly 1.00)

Each file's header timestamp is `YYYY-MM-DD 08:00:00 +0800`, while its
metadata `startTimestamp` is the **previous day** at `00:00:00Z` (=
08:00 +0800). `rolloverReason: scheduled`. So a file dated D covers the
24 h window D−1 08:00 → D 08:00 local. Health-table rows are keyed by the
file's generation date, whereas the charging diary uses calendar days —
this offset, plus cumulative-discharge-based cycle counting, explains the
0.93–1.10 ratios in `docs/findings.md`.
