# Reference device 3 — same model, matched cycles

A second iPhone 17 supplied one analytics file, taken at **201 cycles**. Unlike
[`reference-01`](../reference-01/README.md) and
[`reference-02`](../reference-02/README.md), which are older machines on a
3.83 V / 4.45 V platform, this device shares `iphone-17`'s exact nameplate.
It is the only cross-device comparison in this repository where the hardware is
identical, so the 3.887 V / 3692 mAh / 4.50 V arithmetic drops out and what is
left is device history.

The raw `.ips` file is **not** published. Only the whitelisted numeric gauge
fields are kept, in [`reference.json`](reference.json).

## Matched-cycle comparison

`iphone-17` has no snapshot at exactly 201 cycles (its timeline runs 200 → 202),
so the nearest later file is used.

| Field | `iphone-17` @ 202 (2026-11-10) | `reference-03` @ 201 (2026-12-01) | Difference |
|-------|------------------------------|-----------------------------------|------------|
| iOS | 26.4.2 | 26.7.1 | — |
| `NominalChargeCapacity` | 3658 mAh | **3670 mAh** | +12 |
| NCC / 3692 | 99.079% | **99.404%** | +0.325 pp |
| `AppleRawMaxCapacity` | 3708 | 3727 | +19 |
| `MaximumCapacityPercent` | 101 | 101 | 0 |
| `BatteryHealthMetric` | 77 | **85** | +8 |
| `WeightedRa` | 77 | 83 | +6 |
| `QmaxCell0` | 3824 | 3798 | −26 |
| `CycleCountLastQmax` | 138 | **170** | +32 |
| `MaximumFCC` | 3837 | 3733 | −104 |
| `MinimumFCC` | 3574 | 3470 | −104 |
| FCC span (`Max − Min`) | 263 | 263 | **0** |
| `TotalOperatingTime` | 4808 h | **3831 h** | −977 |
| Hours per cycle | 23.9 | **19.1** | −20% |
| `DailyMaxSoc` | 72% | 83% | +11 |
| `VacVoltageLimit` | 4480 mV | 4480 mV | 0 |

## What this device adds

**1. The 200–249 voltage rung is policy, not per-device calibration.**

Both devices sit at `VacVoltageLimit = 4480 mV` while inside the 200–249 band.
A single device could be showing its own drift; two independent units landing on
the same millivolt at the same cycle band points at a cycle-count rule. See
[`docs/voltage-nodes.md`](../../docs/voltage-nodes.md).

**2. Capacity at equal cycles differs by 12 mAh.**

`reference-03` is 27 cycles *younger* in absolute terms yet already reads 201
cycles; its NCC is 12 mAh higher and its health 0.325 pp higher. The gap is
plausible as ordinary unit-to-unit spread and cannot be resolved further with
one file per device.

**3. Cycles are consumed at different rates per powered hour.**

`reference-03` reached 201 cycles in 3831 h (19.1 h/cycle) against `iphone-17`'s
4808 h for 202 cycles (23.9 h/cycle). Both are lifetime averages, and
`TotalOperatingTime` starts counting before setup: `iphone-17` already reports
1772 h at 16 cycles on its flash date, so most of its 23.9 h/cycle is inventory
time and its marginal rate is 16 to 19 h/cycle. The 20% gap here is therefore
at least partly storage, not only usage — see
[`docs/bdc-findings.md`](../../docs/bdc-findings.md) §7.

## Open questions recorded, not answered

- **FCC span is identical (263 mAh) at matching cycles but at different levels.**
  Two independent samples coinciding exactly on a 263 mAh spread is suspicious;
  a fixed-width window around a per-device baseline would explain it. It is not
  a constant, though — `iphone-17`'s span widened to 321 mAh by 228 cycles — so
  the mechanism stays unknown.
- **`BatteryHealthMetric` runs opposite to `WeightedRa`.** The device with the
  higher internal resistance (83 vs 75) reports the higher health metric
  (85 vs 77). On `iphone-17` this field never moved off 77 across 24 files even
  as NCC, `WeightedRa` and `AppleRawMaxCapacity` all changed, which suggests a
  coarse, rarely-updated grade rather than a live estimate.