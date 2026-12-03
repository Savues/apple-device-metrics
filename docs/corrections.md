# Corrections

Record of errors found and corrected while building this dataset. Kept so
that anyone reusing the numbers knows which earlier statements are void.

## Status at a glance

Twelve entries. Five describe claims withdrawn later; the status column says
what still holds.

| § | Topic | Status | What the data says now |
|---|-------|--------|------------------------|
| 1 | Charging-session counts | superseded | exact parse: see §2 and `charging-summary.json` |
| 2 | Column names and semantics | **standing** | `NominalChargeCapacity` is the health numerator, `RawCapacity` is a drifting estimate |
| 3 | "Random gauge recalibration" | **standing** | the drops are cycle-node voltage steps, not random recalibration |
| 4 | Lifetime extrapolation | withdrawn | linear fit is void; see `lifetime-projection.md` |
| 5 | Linear OCV estimate | withdrawn | the OCV curve is far from linear near full charge |
| 6 | "Design capacity was recalculated" | **standing** | only `Raw Capacity` drifts; `NominalChargeCapacity` is not recomputed |
| 7 | `OriginalBattery = 0` = replacement | unconfirmed | semantics unknown; nothing depends on it |
| 8 | Apple "80% at 1000 cycles" as an anchor | withdrawn | it is a display-value target that includes reversible lock-in |
| 9 | Forecast base refresh (11-16) | superseded by §12 | base is now 11-17 / 212 cycles |
| 10 | Firmware full-charge fallback | withdrawn | premise (§11) was wrong |
| 11 | "Charge Limit is not enabled" | withdrawn | it is on (80%); sessions end before it |
| 12 | Gauge rate 1.233 → 1.324/day | **standing** | latest import; predictions unchanged |


---

## 1. Charging-session counts (superseded)

An earlier summary quoted **374 sessions / ~166 h / ~130 equivalent cycles /
1.74 %/min**. Those were eyeballed estimates, not parsed. Exact parsing gives:

| | Early estimate | Exact (old log, to 10-29) | Exact (final log, to 11-15) |
|---|---|---|---|
| Sessions | 374 | 260 | **325** |
| Total time | ~166 h | 78.29 h | **99.40 h** |
| Equivalent cycles | ~130 | 78.16 | **98.83** |
| Mean rate | 1.74 %/min | 1.665 %/min | **1.652 %/min** |
| No-gain sessions | ~24 | 15 | **18** |

The final log (received 2026-11-15) is a strict superset of the earlier one:
the first 260 sessions match field-for-field, plus 65 new sessions covering
10-29 → 11-15. Only the final numbers are used in `findings.md`.

## 2. Column names and semantics

The health export was initially described as "design capacity / actual
capacity", and later as "design/actual with both being recalculated". Both
were wrong. Actual source columns:

- `Raw Capacity` — drifting raw gauge estimate, **not** the denominator
- `Nominal Capacity` — the numerator
- `Nominal Health` = Nominal / **fixed 3692 mAh nameplate** (error ≤0.004 pp)
- `Min Soc` — minimum SOC in the snapshot period, **not** the SOC at read
  time (earlier advice to "sample at a fixed SOC" was based on this misreading)
- `Hrs Soc` — always 0, meaning unknown

Because the denominator is fixed, the −0.43 pp step on 2026-11-15 is a real
−16 mAh change, not a moving-baseline artefact. See `methodology.md`.

## 3. "Random gauge recalibration" → cycle-node policy

The stepwise shape was first attributed to random coulomb-counter
recalibration. After cross-checking the cycle numbers, the largest step
(194 → 208) **straddles cycle 200**, matching a reported iOS charge-voltage
step-down at 200/250/300/1000 cycles. The current interpretation is a
deterministic, cycle-triggered policy. **Confirmed on 2026-11-15** by the
analytics field `VacVoltageLimit = 4480 mV` at cycle 208.

## 4. Lifetime extrapolation

A linear fit of 0.0165 %/day was used to predict 90% at ~552 days and 80% at
~1159 days. That treats the two one-off policy steps as continuous loss. A
step model (0.0041 %/day plateau + two −0.43 pp nodes) gives ~96.1% at cycle
1000 before the ≥1000 step, vs 90.5% from the linear fit. The linear
extrapolation is **withdrawn** for mid-term prediction.

## 5. Linear OCV estimate

An early check assumed `3.887 V ≈ 50% SOC` and linearly extrapolated to
`4.132 V at 70%`, then invoked a 0.09 V load sag to explain the observed
4.04 V. The SOC–voltage curve is strongly non-linear near full charge; this
linear model is invalid. A typical 4.5 V-platform OCV curve maps 4.04 V to
≈68.8%, i.e. the reading is consistent with 70% SOC with only ~0.01 V
offset. No voltage abnormality was present.

## 6. "Design capacity was also recalculated"

An earlier reading claimed both the reported capacity columns were being
recomputed at the 2026-11-15 sample. In fact only `Raw Capacity` drifts
(throughout the whole series), while `Nominal Capacity` decreases and the
denominator stays fixed. The health percentage is a plain division.

## 7. "OriginalBattery = 0 means a replacement battery" (withdrawn)

The `reference-02` gauge record has `OriginalBattery = 0`. It was read as
"battery has been replaced" and used to explain why the
`NCC / nameplate` vs `MaximumCapacityPercent` gap reversed sign (−4.13 pp).

That inference was **unfounded**: public sources only document `null` / `1`
for this field, and the battery is **original and
never replaced** — confirmed on the device (`BatterySerialChanged = False` is consistent with that).
The field's `0` value is now recorded with **unconfirmed semantics**.

Consequences:

- The "replacement battery" explanation for the sign reversal is withdrawn;
  the reversal is now labelled **unexplained**.
- The claim in §6 that the health gap "grows with age" is withdrawn too.
  With three devices the gap is +1.89 / +15.34 / −4.13 pp — clearly
  device-dependent, not monotonic in age.
- Apple's implied baseline on `reference-02` is 3301 mAh, **6% above** its
  3110 mAh nameplate, while it sits below the nameplate on the other two
  devices. The core §6 conclusion (Apple's health figure is not
  `NCC / nameplate`) is unaffected and in fact strengthened.

## 8. Using Apple's "80% at 1000 cycles" as an ageing anchor (withdrawn)

An earlier `lifetime-projection.md` interpolated the measured 101% at 208
cycles against Apple's **80% at 1000 cycles** specification to derive a
chemical-ageing slope (−2.65 pp/100 cycles), and treated 80% as the point
where the cell is worn out.

That was wrong. A supplied A/B measurement
([`voltage-capacity-experiment.json`](voltage-capacity-experiment.json))
shows the **same original battery at cycle 0** with only the voltage limit
changed from 4500 to 4390 mV: reported capacity falls 4799 → 4428 mAh
(−8.0 pp) while **Qmax stays at 4939 mAh**. So a large part of the
displayed capacity/health figure is a **reversible charge-limit effect**,
not chemical wear.

Consequences:

- 1000/80 is a commitment about the **displayed value**, not a measurement
  of cell wear. Of its ~20 pp drop, ≈8 pp (40%) is estimated to be
  reversible lock-in and only ≈12 pp genuine ageing.
- The 1000-cycle point is removed as an interpolation anchor; slopes are
  now computed only between measured devices (208, 1420, 2919).
- The concave displayed curve is retained but explicitly labelled as
  including lock-in, not a pure ageing law.
- The 5–16% generic range for the capacity cost of derating is replaced by
  the measured **1.46 pp per 20 mV node** (8.0 pp for −110 mV) from the A/B
  pair, with a transfer caveat (different cell capacity).

## 9. Forecast base and independent-usage rate refreshed (2026-11-16)

The 11-16 analytics snapshot (cycle **209**, NCC **3660 mAh**, 4480 mV,
`MaximumCapacityPercent` 101) supersedes the 11-15 base used by the first
forecast. Changes:

- **Base**: 2026-11-15 / 208 / 3659 mAh / 99.106% →
  **2026-11-16 / 209 / 3660 mAh / 99.133%**. The +1 mAh is a normal gauge
  **rebound**, not a recovery; starting from this single latest point lifts
  every forecast figure by ~1 mAh / 0.027 pp. Confidence for the base is now
  "Medium" (jitter ±1–2 mAh) rather than "High".
- **Independent usage rate**: the earlier "1.284/day over 6.23 days (+8
  cycles)" came from only two endpoints. With 8 files there are **7 non-stale
  gauge writes** (2026-11-08 09:08 → 11-15 15:48 UTC, +9 cycles / 7.28 days):
  regression **1.233 cycles/day** (4552 mAh/day), within 5% of the 1.30/day
  diary primary. The sensitivity table now uses 1.233.
- **A 7th row briefly added to `health-samples.csv` was withdrawn**: its
  `raw_capacity=3692` and `min_soc=39` were copied from the previous row, not
  measured (11-16 analytics has 3708 / 15). The <!--v:export_n-->6<!--/-->-row export stays a pure
  single-source dataset; analytics data lives only in
  `analytics/` + `analytics-timeline.csv`. `verify.py` now cross-checks the
  two sources **on overlapping dates** instead of assuming the newest rows
  coincide.
- **Knock-on figures**: 300-cycle node 2027-01-24 → **2027-01-25**;
  1000 cycles 3504 → **3505 mAh** (3553 mAh chemical-only, 48 mAh lock-in,
  139 mAh real wear). "7 analytics snapshots" → **8**; NCC jitter range
  3658–3659 → **3658–3660**; the retention ceiling "~7 days" → "~7–8 days".

---

## 10. "Firmware must have a general full-charge fallback" — withdrawn (2026-11-16)

> **Premise superseded by §11.** This section assumed Charge Limit was
> *off*. It is on (80%). The conclusion that no calibration ran in the
> window still holds; the reason is different.

An analysis of long-term 80% charging asserted: *"Apple's 80% limit is an
official feature, so firmware must know the device may never reach full and
will not naively assume 100% every time."* The premise was corrected later:

- The device does **not** use iOS *Charge Limit*. Charging is cut manually by
  a timer before 80% — an external interrupt with no configured state.
- Apple's calibration is **conditional**. [Support 108055](https://support.apple.com/en-us/108055)
  says: *"If you have Charge Limit set to less than 100 percent, your iPhone
  will occasionally charge to 100 percent to maintain accurate battery
  state-of-charge estimates."* No Charge Limit → no scheduled compensation
  full charge. Its stated purpose is **SOC accuracy**, not capacity/Qmax.

What survives: a gauge must tolerate interrupted charging (anyone can unplug),
which explains the stable ±1 mAh NCC and constant `MaximumCapacityPercent=101`.
What is withdrawn: treating that tolerance as a *periodic calibration
fallback*, and using it to downplay shallow-charging bias risk. The risk
assessment is therefore **raised**, with a concrete causal mechanism rather
than a vague correlation — see
[`shallow-charging-accuracy.md`](shallow-charging-accuracy.md).

Verified on-device on 2026-11-16, when 8 analytics files were available:
`DailyMaxSoc` read `42/72/72/72/74/59/63/71` (max 74%), and the 76-day diary
had 325 sessions with `soc_end ≤ 81` and only 4 at ≥80%. No full charge and no
calibration occurred in the window. Later imports have not changed either
conclusion.

Unaffected conclusions: CycleCount, the voltage step table, `NCC/3692`, the
A/B lock-in result, and the forecast curve — none depends on a full charge.
Newly qualified: `AppleRawMaxCapacity`, `QmaxCell0`,
`CycleCountLastQmax`, the constant `101`, and the `9883% → 4801 mAh/day`
derivation (a displayed-SOC gain error would scale it; the ~5% gap to the
1.233/day analytics regression is a hypothesis, not a finding, since both
ultimately derive from coulomb counting).

Also fixed: the `108371` Apple Support citation in `voltage-nodes.md` now
resolves to an Apple TV Remote page; replaced with the verified `108055`.

---

## 11. "Charge Limit is not enabled" — withdrawn (2026-11-16)

§10 and the first version of `shallow-charging-accuracy.md` stated that iOS
Charge Limit was **off** and charging was cut only by a manual timer. The
this was corrected later: **Charge Limit is on at 80% as a safety net**, and
sessions end before 80% on almost every charge.

What changes:

- Apple's calibration (Support 108055) is **armed**, not absent. It is
  pre-empted because every session ends before the limit is reached, so it
  is not observed to run. The practical result, no full charge and no
  calibration in 76 days, is unchanged.
- The 4 sessions ending at 80–81% are consistent with the limit catching a
  late unplug.
- The decisive experiment gets a cheaper option: leave the phone plugged in
  on some nights and let iOS schedule its own 100% charge.

Also fixed in this pass:

- Remaining "80% charge limit" phrasing in README, findings,
  ANALYTICS-EVIDENCE and lifetime-projection now says "unplugged before the
  80% Charge Limit". ANALYTICS-EVIDENCE no longer says a full charge "under
  the 80% limit" is impossible.
- `shallow-charging-accuracy.md` §5 listed the 1.30 cycles/day rate as both
  unaffected and at risk. It is now only in the qualified list. Forecast
  usage-rate confidence lowered from High to Medium; the diary vs gauge
  agreement is no longer called independent.
- `verify.py`: the `DailyMaxSoc` threshold now matches the diary (≤81, was
  <80), and the arbitrary "≤5 sessions at ≥80%" check is replaced by "no
  session ≥95%".
- `device.json` gains a `charging_regime` block that records the setting as
  reported, since no analytics field carries it.

## 12. Gauge cross-check rate 1.233 → 1.324/day (2026-11-17)

The 11-17 analytics file (gauge write 2026-11-16 18:08 UTC) shows cycle
**212**, +3 in a single write (26.3 h after 209). NCC stays **3660 mAh**,
4480 mV, `MaximumCapacityPercent` 101, `CycleCountLastQmax` 138,
`DailyMaxSoc` 69; `AppleRawMaxCapacity` 3681 (inside the 3678–3708 band).

- **Base**: 2026-11-16 / 209 → **2026-11-17 / 212** (NCC and health unchanged).
- **Gauge regression**: 7 writes / 1.233/day (5% below the diary) →
  **8 writes / 1.324/day (2% above)**. The diary primary 1.30/day is unchanged.
  The earlier reading "5% lower, consistent with a small SOC gain error" in
  §10/§11 and `shallow-charging-accuracy.md` §5 is withdrawn: one extra point
  flipped the sign, so the gap is sampling noise and says nothing about gain error.
- **Knock-on figures** (base moved 3 cycles but only 1 day): 250 node
  2026-12-17 → **12-16**; 300 node 2027-01-25 → **01-23**; 1000 cycles
  2028-07-16 / 3505 mAh → **2028-07-15 / 3506 mAh** (3554 chemical-only,
  139 mAh real wear); 500 cycles ~2027-08 → **~2027-06** (the old month was
  stale). Pre-registered predictions in `docs/predictions.json` are **not**
  changed: their 12-12…12-28 window already contains 12-16.

## 13. "DailyMaxSoc / DailyMinSoc is the day's SOC range" — not supported (2026-12-03)

Both fields were glossed as the day's range. The mapping came from the field
name alone; nothing tested it. With the diary now covering 381 sessions through
2026-12-03, the reading does not survive:

- **No 24-hour window reproduces the values.** Every hour from 00:00 to 23:00
  was tried as the day boundary against the diary's charge endpoints: exact
  agreement with `DailyMaxSoc` in 2–4 of 25 files, and the reported maximum sits
  **7.0–7.6 pp below** the window's highest `soc_end` on average. Gauge-to-gauge
  intervals are no better (4 of 22).
- **Single files are impossible under any envelope reading.** The 11-23 file
  reports `DailyMaxSoc = 41` while the diary records two charges to 75% that
  day (00:53 and 22:56). The 12-03 file reports 56/52 — a four-point range —
  nine hours after a 17→75% charge finished on 12-02.
- The fields must therefore track something the diary cannot see, most
  plausibly gauge-internal counters sampled at gauge writes rather than a
  continuous envelope. Their unit, day boundary and update rule are
  undocumented.

**What the public record says.** Apple documents none of these keys. Two
community sources take the pair at face value: a DEV.to write-up hedges
("`DailyMaxSoc` seems to be highest value of the battery percentage on the
day"), and the Keywos/rule battery-health app labels it a daily SoC range (日常 SoC 范围) while
parsing these same iOS records. The names also appear in macOS
`AppleSmartBattery` / `BatteryData` dumps, where PowerTop uses `DailyMaxSoc` as
the Optimized-Charging hold value — a pack-side gauge key rather than a
UI-level daily envelope. The measurements here point the same way: the
reported range sits *inside* the real one — max 7.6 pp below the diary's peak
(span −34…+3) and min 3.4 pp above the diary's lowest charge start (10 of 25
files above).

What changes: `ANALYTICS-EVIDENCE.md` no longer calls the pair "day's range";
`shallow-charging-accuracy.md` keeps them only as weak corroboration. The
conclusion they were cited for — no full charge inside the window — stands on
the diary alone: 381 sessions, `soc_end` never above **82%**, 18 pp below full.

Recorded at the same time: one session now ends at **82%**, above the 80% Charge
Limit. It is listed as unexplained rather than folded into "the limit caught a
late unplug".

---

## 14. Powerlog per-app energy — collected, not yet published (2026-12-04)

The sysdiagnose archive carries `logs/powerlogs/powerlog_*.PLSQL` (90 MB, 635
tables) with the same accounting the Settings app uses. Two things did not
reconcile, so nothing from it is published:

* **Daily totals**: `PLAccountingOperator_Aggregate_RootNodeEnergy` sums to
  **11.4 Wh** per day over 30 days, while integrating `BDC_SBC` voltage and
  current gives **17.0 Wh** of discharge over the same days.
* **Alignment**: correlating the two series gives r = -0.18 (previous day),
  -0.05 (same day), 0.36 (next day) — no bucket offset makes them agree.

The buckets are one per day at `23:58Z` with `timeInterval` 86400, so the
window is a day wide; what the energy covers, and whether `ScreenOnTime` and
the energy totals are attributable to the same interval, is still open.
`ScreenOnTime` sums to 23 hours a day, which alone shows the aggregates
overlap.

Kept in the archive and reproducible with `scripts/pull_bdc.sh`, but
`app-energy.csv` is not written until this is settled.

---

## 15. Three "unobtainable" gaps — obtained from BatteryBDC (2026-12-04)

The sysdiagnose archive carries `logs/BatteryBDC/`, which reaches back to the
flash date (2026-07-05). Extracting it retired three open items at once:

| Earlier claim | What the archive shows |
|---|---|
| A 4500 mV `VacVoltageLimit` reading "cannot be recovered" | 1,154 `BDC_OBC` samples at 4500 mV, 2026-07-05 → 2026-11-06 19:32 |
| The step fires "at the node itself" (cycle 200) | It fires at 19:42:51 on 2026-11-06, interpolated cycle **198.5** |
| "No snapshot near cycle 138", so the Qmax cause is untestable | `Qmax0` 3839 → 3824 at cycle 139, `NCC` follows with a 15 mAh staircase |

The voltage step is bracketed to ten minutes between two `BDC_OBC` rows, which
is tighter than any daily aggregate could manage. The `MaximumPackVoltage =
4496 mV` argument that stood in for the missing reading is now a corroboration
rather than the only evidence, and it was right: the ceiling was 4.50 V.

Two related corrections follow from the same data:

* The first cliff (126 → 152 cycles) is a gauge recalibration, not chemistry.
  `Qmax0` gives up exactly the 15 mAh that `NCC` loses over the next six days,
  and a second instance at cycle 87 (−26 mAh, `NCC` −20 mAh over four days)
  behaves identically. Both arrive as a staircase rather than a step.
* The charging diary records **118.08** equivalent cycles over its 94 days
  while the gauge advances **133**, so it captures 89% of throughput. The
  forecast's 1.26 cycles/day therefore undercounts the same period's true 1.43,
  but happens to sit between the true 30-day (1.27) and 14-day (1.14) rates.
  It is left in place as a forward estimate, now with that caveat attached.

Full numbers and the remaining limits are in
[`bdc-findings.md`](bdc-findings.md).

---

All final numbers in `README.md`, `docs/findings.md` and
`docs/charging-summary.json` reflect these corrections and are reproducible
with `python3 scripts/verify.py`.
