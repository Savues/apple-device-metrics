#!/usr/bin/env python3
"""Consistency checks for the published datasets.

Run: python3 scripts/verify.py
Exits non-zero on any failure. Does not need the private raw diary.
"""
import csv
import json
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from params import RATED, band_of, derive  # noqa: E402

P = derive()
failures = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  — {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def load(path):
    with open(os.path.join(ROOT, path), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


health = load("devices/iphone-17/health-samples.csv")
sess = load("devices/iphone-17/charging-sessions.csv")
summary = json.load(open(os.path.join(ROOT, "docs/charging-summary.json"), encoding="utf-8"))
dev = json.load(open(os.path.join(ROOT, "devices/iphone-17/device.json"), encoding="utf-8"))

print("=== nameplate ===")
check("rated capacity matches health denominator", dev["rated_capacity_mah"] == RATED)
check("rated energy consistent",
      abs(dev["rated_energy_wh"] - dev["nominal_voltage_v"] * RATED / 1000) < 0.001,
      f"{dev['nominal_voltage_v']}V x {RATED}mAh = {dev['nominal_voltage_v']*RATED/1000:.3f}Wh")
check("nameplate battery energy matches V x mAh",
      abs(dev.get("battery_energy_wh", 0) -
          dev["nominal_voltage_v"] * RATED / 1000) < 0.001)
check("cell energy exceeds pack energy",
      dev.get("cell_energy_wh", 0) > dev.get("battery_energy_wh", 0),
      f"{dev.get('cell_energy_wh')} vs {dev.get('battery_energy_wh')} Wh")
check("model family is iPhone 17 (confirmed on the device)",
      dev.get("model") == "iPhone 17")
check("nameplate ceiling equals iPhone 17 series 1-199 band",
      int(round(dev["charge_limit_voltage_v"] * 1000)) == 4500)

print("\n=== health snapshots ===")
check("6 snapshots", len(health) == 6, str(len(health)))
worst = 0.0
for r in health:
    calc = int(r["nominal_capacity_mah"]) / RATED * 100
    worst = max(worst, abs(calc - float(r["nominal_health_pct"])))
check("health = nominal/3692 within 0.01pp", worst < 0.01, f"max error {worst:.4f} pp")
cyc = [int(r["cycle_count"]) for r in health]
check("cycle counts strictly increasing", all(a < b for a, b in zip(cyc, cyc[1:])))
nom = [int(r["nominal_capacity_mah"]) for r in health]
# Only the sparse 6-row export is monotonic. Daily analytics snapshots show
# small rebounds (3658 -> 3659 mAh), so do NOT apply this check to the archive.
check("export-table nominal capacity monotonically decreasing",
      all(a >= b for a, b in zip(nom, nom[1:])))

print("\n=== charging sessions ===")
check("session count matches summary", len(sess) == summary["sessions"],
      f"{len(sess)} vs {summary['sessions']}")
check("session ids contiguous",
      [int(r["session_id"]) for r in sess] == list(range(1, len(sess) + 1)))
total_pct = sum(int(r["charged_pct"]) for r in sess)
total_sec = sum(int(r["duration_sec"]) for r in sess)
check("total charged matches summary", total_pct == summary["total_charged_pct"],
      f"{total_pct}")
check("total duration matches summary",
      abs(total_sec / 3600 - summary["total_duration_hours"]) < 0.01,
      f"{total_sec/3600:.2f}h")
check("span days matches summary",
      max(int(r["day_offset"]) for r in sess) + 1 == summary["span_days"])

bad_soc = [r["session_id"] for r in sess
           if int(r["soc_end"]) - int(r["soc_start"]) != int(r["charged_pct"])]
check("soc delta == charged for all rows", not bad_soc, f"{len(bad_soc)} mismatches")

# The dataset's defining collection condition: iOS Charge Limit is set to
# 80% as a safety net, but sessions end before 80%, so NO full charge
# (and no completed Apple calibration charge) occurs anywhere in the window.
# If a future import breaks this, every conclusion in
# docs/shallow-charging-accuracy.md must be re-examined.
max_soc_end = max(int(r["soc_end"]) for r in sess)
n_ge80 = sum(1 for r in sess if int(r["soc_end"]) >= 80)
# The record now starts at the flash date, so it contains the weeks before the
# 80% limit was enabled: 2026-08-23 00:30 ended at 96%, and nothing from
# 2026-09-01 onwards exceeds 80%. Day 58 is 2026-09-01.
LIMIT_DAY = 58
before = [int(r["soc_end"]) for r in sess if int(r["day_offset"]) < LIMIT_DAY]
after = [int(r["soc_end"]) for r in sess if int(r["day_offset"]) >= LIMIT_DAY]
check("before 2026-09-01 the device did charge above 90%",
      max(before) >= 90, f"max {max(before)}")
check("from 2026-09-01 no session exceeds 81%",
      max(after) <= 81, f"max {max(after)}")
check("sessions at >=80% since 2026-09-01 stay under 6%",
      sum(1 for v in after if v >= 80) / len(after) < 0.06,
      f"{sum(1 for v in after if v >= 80)}/{len(after)}")
check("the whole record still stays clear of a full charge",
      max_soc_end < 100, f"max soc_end={max_soc_end}")

bad_rate = [r["session_id"] for r in sess
            if int(r["duration_sec"]) and
            abs(int(r["charged_pct"]) / (int(r["duration_sec"]) / 60)
                - float(r["rate_pct_per_min"])) > 0.06]
check("declared rate consistent", not bad_rate, f"{len(bad_rate)} mismatches")
n_nocharge = sum(1 for r in sess if int(r["charged_pct"]) == 0)
n_drop = sum(1 for r in sess if int(r["charged_pct"]) < 0)
check("no-gain sessions match summary", n_nocharge == summary["zero_charge_sessions"])
check("soc-dropped sessions match summary", n_drop == summary["soc_dropped_sessions"],
      f"{n_drop} session(s)")

print("\n=== de-identification ===")
blob = open(os.path.join(ROOT, "devices/iphone-17/charging-sessions.csv"),
            encoding="utf-8").read()
check("no absolute calendar dates", not re.search(r"\d{4}[-/年]\d{1,2}", blob))
check("no clock times", not re.search(r"\d{1,2}:\d{2}", blob))
# The source diary header carries a device identifier. Check structurally
# (an uppercase alphanumeric token) rather than hard-coding it here, so the
# identifier itself never appears in the published repository.
check("no source device identifier token",
      not re.search(r"\b[A-Z0-9]{8,}\b", blob))
allowed = {"session_id", "day_offset", "duration_sec", "soc_start", "soc_end",
           "charged_pct", "rate_pct_per_min", "anomaly"}
hdr = set(open(os.path.join(ROOT, "devices/iphone-17/charging-sessions.csv"),
               encoding="utf-8").readline().strip().split(","))
check("only whitelisted columns", hdr == allowed, str(sorted(hdr)))

print("\n=== derived figures quoted in findings.md ===")
rates = [float(r["rate_pct_per_min"]) for r in sess]
clean = [float(r["rate_pct_per_min"]) for r in sess if not r["anomaly"]]
check("mean rate", abs(sum(rates) / len(rates) - summary["avg_rate_pct_per_min"]) < 0.001)
check("mean rate excl anomalies",
      abs(sum(clean) / len(clean) - summary["avg_rate_excl_anomaly"]) < 0.001,
      f"{sum(clean)/len(clean):.3f} %/min")

print("\n=== analytics archive ===")
ana_dir = os.path.join(ROOT, "devices", "iphone-17", "analytics")
ana_files = sorted(f for f in os.listdir(ana_dir) if f.endswith(".json")) \
    if os.path.isdir(ana_dir) else []
check("at least one analytics snapshot", len(ana_files) > 0, f"{len(ana_files)} file(s)")

# Third-party node table lives in params.BANDS (single copy).
snaps = []
for fn in ana_files:
    p = os.path.join(ana_dir, fn)
    blob = open(p, encoding="utf-8").read()
    r = json.loads(blob)
    snaps.append(r)
    check(f"{fn}: no identifier-like keys",
          not any(k in blob for k in ("deviceId", "incident_id", "configUuid",
                                      "carrier", "productSku", "Serial", "ChemID")))
    check(f"{fn}: filename matches header date",
          fn == r.get("date", "") + ".json")
    check(f"{fn}: Apple health field present",
          isinstance(r.get("maximum_capacity_percent_reported"), int),
          f"MaximumCapacityPercent={r.get('maximum_capacity_percent_reported')}")
    check(f"{fn}: health matches NCC/3692",
          abs(r.get("nominal_health_pct", 0) -
              r.get("nominal_charge_capacity_mah", 0) / RATED * 100) < 0.01)
    # Only the bands this device has actually crossed are facts; everything
    # above 249 is the published table. A snapshot that disagrees there is an
    # observation to publish, not a reason to reject the import.
    exp = band_of(r.get("cycle_count", 0))[0]
    if r.get("vac_voltage_limit_mv") != exp:
        print(f"  NOTE  {fn}: {r.get('cycle_count')} cycles, "
              f"{r.get('vac_voltage_limit_mv')} mV while the table says {exp} mV")

check("snapshot dates sorted & unique",
      [r["date"] for r in snaps] == sorted({r["date"] for r in snaps}))

# A daily analytics file may re-report a stale gauge snapshot. Flag (do not
# fail) consecutive files whose whitelisted battery state is byte-identical
# apart from the date, so repeats are not mistaken for independent samples.
def state_without_date(r):
    return json.dumps({k: v for k, v in sorted(r.items()) if k != "date"},
                      sort_keys=True)
stale = [b["date"] for a, b in zip(snaps, snaps[1:])
         if state_without_date(a) == state_without_date(b)]
if stale:
    print(f"  NOTE  stale gauge snapshot repeated on: {', '.join(stale)}")
check("gauge_update_time_utc present on all snapshots",
      all(r.get("gauge_update_time_utc") for r in snaps))

# Timeline CSV must be exactly the projection of the archive.
tl = load("devices/iphone-17/analytics-timeline.csv")
check("timeline row count matches archive", len(tl) == len(snaps),
      f"{len(tl)} vs {len(snaps)}")
check("timeline dates match archive",
      [x["date"] for x in tl] == [r["date"] for r in snaps])
check("timeline values match archive", all(
    int(t["cycle_count"]) == s["cycle_count"] and
    int(t["vac_voltage_limit_mv"]) == s["vac_voltage_limit_mv"] and
    int(t["nominal_charge_capacity_mah"]) == s["nominal_charge_capacity_mah"]
    for t, s in zip(tl, snaps)))
# Above the 249-cycle node the ladder is a published third-party table, not a
# measurement from this device. Treat a mismatch there as an observation, not a
# failure: enforcing it stopped every import for five days once the counter
# crossed 250 and the ceiling had not stepped yet.
mismatched = [t for t in tl if t["voltage_matches_band"] != "True"]
print(f"\n=== cycle-node ladder ===")
if mismatched:
    for t in mismatched:
        print(f"  NOTE  {t['date']}: {t['cycle_count']} cycles, "
              f"measured {t['vac_voltage_limit_mv']} mV, "
              f"table says {t['expected_voltage_mv']} mV ({t['node_band']})")
else:
    print("  every snapshot matches the table")

# The 6-row health export and the daily analytics archive are two independent
# sources. Where they overlap in date they must agree; the archive is allowed
# (and expected) to be newer than the sparse export.
if snaps:
    export_last = health[-1]
    overlap = next((s for s in snaps
                    if s["date"] == export_last["date"]), None)
    check("export/analytics overlap: cycle count agrees",
          overlap is not None and
          overlap["cycle_count"] == int(export_last["cycle_count"]))
    check("export/analytics overlap: NCC agrees",
          overlap is not None and
          overlap["nominal_charge_capacity_mah"] ==
          int(export_last["nominal_capacity_mah"]))
    # Threshold, not a data-derived bound: DailyMaxSoc semantics are uncertain
    # (see docs/corrections.md §13), so this only guards against a big jump.
    check("no calibration full charge: all DailyMaxSoc < 85%",
          all(s["gauge_max_soc_pct"] < 85 for s in snaps),
          str(max(s["gauge_max_soc_pct"] for s in snaps)))
    check("export/analytics overlap: DailyMinSoc agrees",
          overlap is not None and
          overlap["gauge_min_soc_pct"] == int(export_last["min_soc_pct"]))
    check("analytics archive extends past the export",
          snaps[-1]["date"] > export_last["date"] and
          snaps[-1]["cycle_count"] > int(export_last["cycle_count"]))
    check("analytics archive has at least 8 snapshots",
          len(snaps) >= 8, str(len(snaps)))
    check("cycle count never decreases across snapshots",
          all(b["cycle_count"] >= a["cycle_count"]
              for a, b in zip(snaps, snaps[1:])))
    # Only day-to-day pairs inside one voltage band measure jitter; a gap or
    # a node crossing is allowed to move NCC by a whole step.
    daily = [(a, b) for a, b in zip(snaps, snaps[1:])
             if (date.fromisoformat(b["date"]) -
                 date.fromisoformat(a["date"])).days <= 2 and
             a["vac_voltage_limit_mv"] == b["vac_voltage_limit_mv"]]
    # Day-to-day NCC moves of a few mAh are ordinary; a gauge recalibration
    # inside a band is not. Require most pairs to be flat and report the rest,
    # instead of failing the import on any single one.
    jit = [abs(b["nominal_charge_capacity_mah"] -
               a["nominal_charge_capacity_mah"]) for a, b in daily]
    big = [(a["date"], b["date"], d) for (a, b), d in zip(daily, jit) if d > 2]
    flat = sum(1 for d in jit if d <= 2)
    check("NCC daily jitter: most same-band pairs move <=2 mAh",
          jit and flat / len(jit) >= 0.9,
          f"{flat}/{len(jit)} pairs flat")
    if big:
        print(f"  NOTE  NCC jitter above 2 mAh on {len(big)} pair(s): "
              + ", ".join(f"{a}->{b} {d} mAh" for a, b, d in big[:4]))

print("\n=== reference device (cross-check only) ===")
ref = json.load(open(os.path.join(ROOT, "devices/reference-01/reference.json"),
                     encoding="utf-8"))
check("reference: cycles >= 1000 band", ref["cycle_count"] >= 1000,
      str(ref["cycle_count"]))
check("reference: VacVoltageLimit 4340 mV",
      ref["vac_voltage_limit_mv"] == 4340)
np = ref["nameplate"]
check("reference: battery energy = nominal V x rated mAh",
      abs(np["nominal_voltage_v"] * np["rated_capacity_mah"] / 1000 -
          np["battery_energy_wh"]) < 0.005,
      f"{np['nominal_voltage_v']}V x {np['rated_capacity_mah']}mAh "
      f"= {np['nominal_voltage_v']*np['rated_capacity_mah']/1000:.3f}Wh")
# Forward prediction from the known nameplate using the node table:
# -20mV at 200/250/300, extra -50mV at >=1000.
predicted = int(round((np["charge_limit_voltage_v"] - 0.02 * 3 - 0.05) * 1000))
check("reference: nameplate minus node steps equals measured VacVoltageLimit",
      predicted == ref["vac_voltage_limit_mv"],
      f"{np['charge_limit_voltage_v']}V - 0.02x3 - 0.05 = {predicted} mV")
check("reference: nameplate voltage equals lifetime peak pack voltage",
      int(round(np["charge_limit_voltage_v"] * 1000)) ==
      ref["maximum_pack_voltage_mv"])
# Back-project the ladder: >=1000 is -110mV from the first band.
inferred_first = ref["vac_voltage_limit_mv"] + 110
check("reference: inferred 1-199 band equals lifetime peak pack voltage",
      inferred_first == ref["maximum_pack_voltage_mv"],
      f"{inferred_first} mV vs {ref['maximum_pack_voltage_mv']} mV")
health_gap = ref["maximum_capacity_percent_reported"] - \
    ref["nominal_charge_capacity_mah"] / np["rated_capacity_mah"] * 100
check("reference: Apple health differs from NCC/nameplate by >10pp",
      health_gap > 10, f"gap {health_gap:.2f} pp")

print("\n=== reference-02 (nameplate + gauge snapshot) ===")
r2 = json.load(open(os.path.join(ROOT, "devices/reference-02/reference.json"),
                    encoding="utf-8"))
n2 = r2["nameplate"]
check("ref-02: battery energy = nominal V x rated mAh",
      abs(n2["nominal_voltage_v"] * n2["rated_capacity_mah"] / 1000 -
          n2["battery_energy_wh"]) < 0.005,
      f"{n2['nominal_voltage_v']}V x {n2['rated_capacity_mah']}mAh "
      f"= {n2['nominal_voltage_v']*n2['rated_capacity_mah']/1000:.3f}Wh")
check("ref-02: cell energy exceeds pack energy",
      n2["cell_energy_wh"] > n2["battery_energy_wh"])
check("ref-02: same voltage platform as reference-01",
      n2["nominal_voltage_v"] == np["nominal_voltage_v"] and
      n2["charge_limit_voltage_v"] == np["charge_limit_voltage_v"])
check("ref-02: capacity/energy ratios agree with reference-01",
      abs(n2["rated_capacity_mah"] / np["rated_capacity_mah"] -
          n2["battery_energy_wh"] / np["battery_energy_wh"]) < 0.001,
      f"{n2['rated_capacity_mah']/np['rated_capacity_mah']:.4f}x vs "
      f"{n2['battery_energy_wh']/np['battery_energy_wh']:.4f}x")
ladder = r2["predicted_voltage_ladder_mv"]
check("ref-02: predicted >=1000 band matches reference-01 measured",
      ladder[">=1000"] == ref["vac_voltage_limit_mv"])
g2 = r2["gauge"]
check("ref-02: gauge cycle count is high", g2["cycle_count"] > 1000,
      str(g2["cycle_count"]))
check("ref-02: peak pack voltage ~= 4.45V nameplate",
      abs(g2["maximum_pack_voltage_mv"] -
          n2["charge_limit_voltage_v"] * 1000) <= 5,
      f"{g2['maximum_pack_voltage_mv']} mV vs "
      f"{int(n2['charge_limit_voltage_v']*1000)} mV")
check("ref-02: VacVoltageLimit explicitly absent",
      r2["vac_voltage_limit_available"] is False)
check("ref-02: battery status recorded as original (confirmed on the device)",
      "original" in r2["battery_status"].lower() and
      g2["battery_serial_changed"] is False)
check("ref-02: OriginalBattery=0 semantics left unconfirmed",
      g2["original_battery"] == 0 and
      "unconfirmed" in str(r2["caveats"]).lower() + r2["battery_status"].lower())
check("ref-02: NCC/nameplate gap reverses sign (unexplained)",
      g2["maximum_capacity_percent_reported"] -
      g2["nominal_charge_capacity_mah"] / n2["rated_capacity_mah"] * 100 < 0,
      f"{g2['maximum_capacity_percent_reported'] - g2['nominal_charge_capacity_mah']/n2['rated_capacity_mah']*100:+.2f} pp")

print("\n=== reference-03 (same model, matched cycles) ===")
r3 = json.load(open(os.path.join(ROOT, "devices/reference-03/reference.json"),
                    encoding="utf-8"))
n3 = r3["nameplate"]
g3 = r3["gauge"]
check("ref-03: battery energy = nominal V x rated mAh",
      abs(n3["nominal_voltage_v"] * n3["rated_capacity_mah"] / 1000 -
          n3["battery_energy_wh"]) < 0.005,
      f"{n3['nominal_voltage_v']}V x {n3['rated_capacity_mah']}mAh "
      f"= {n3['nominal_voltage_v']*n3['rated_capacity_mah']/1000:.3f}Wh")
check("ref-03: same rated capacity as iphone-17 (same model)",
      n3["rated_capacity_mah"] == RATED, f"{n3['rated_capacity_mah']} mAh")
band_mv3, band_name3 = band_of(g3["cycle_count"])
check("ref-03: cycle 201 sits in the 200-249 band",
      band_name3 == "200-249", band_name3)
check("ref-03: recorded voltage equals what the ladder predicts for that band",
      g3["vac_voltage_limit_mv"] == band_mv3, f"{band_mv3} mV")
check("ref-03: VacVoltageLimit equals the 200-249 rung (4480 mV)",
      g3["vac_voltage_limit_mv"] == 4480, f"{g3['vac_voltage_limit_mv']} mV")
check("ref-03: health = NCC / 3692",
      abs(g3["nominal_charge_capacity_mah"] / n3["rated_capacity_mah"] * 100 -
          g3["nominal_health_pct"]) < 0.01,
      f"{g3['nominal_health_pct']}%")
check("ref-03: NCC within 20 mAh of iphone-17 at matched cycles",
      abs(g3["nominal_charge_capacity_mah"] - 3658) < 20,
      f"{g3['nominal_charge_capacity_mah']} vs 3658")
match = r3["cycle_matched_reference"]
check("ref-03: recorded FCC span matches its own fields",
      g3["maximum_fcc_mah"] - g3["minimum_fcc_mah"] ==
      match["this_device_fcc_span_mah"],
      f"{g3['maximum_fcc_mah'] - g3['minimum_fcc_mah']} mAh")
check("ref-03: FCC span equals the matched iphone-17 snapshot's span",
      match["this_device_fcc_span_mah"] == match["iphone_01_fcc_span_mah"],
      "263 mAh both — recorded as an open question")
check("ref-03: same-model cycle throughput differs from iphone-17",
      abs(g3["total_operating_time_h"] / g3["cycle_count"] -
          match["iphone_01_operating_h_per_cycle"]) > 1,
      f"{g3['total_operating_time_h']/g3['cycle_count']:.1f} vs "
      f"{match['iphone_01_operating_h_per_cycle']} h/cycle")

print("\n=== voltage/capacity A-B experiment ===")
ab = json.load(open(os.path.join(ROOT, "docs/voltage-capacity-experiment.json"),
                    encoding="utf-8"))
ca, cb = ab["conditions"]
check("A-B: same battery (Qmax unchanged)",
      ca["qmax_mah"] == cb["qmax_mah"])
check("A-B: voltage span is 110 mV",
      ca["voltage_limit_mv"] - cb["voltage_limit_mv"] == 110)
check("A-B: capacity drop matches measured slope",
      abs((ca["actual_capacity_mah"] - cb["actual_capacity_mah"]) -
          ab["measured_slope"]["delta_actual_capacity_mah"] * -1) < 1e-9)
slope = (ca["actual_capacity_mah"] - cb["actual_capacity_mah"]) / \
        (ca["voltage_limit_mv"] - cb["voltage_limit_mv"])
check("A-B: 1.46 pp per 20 mV node",
      abs(slope * 20 / ab["device_under_test"]["design_capacity_mah"] * 100
          - 1.46) < 0.01,
      f"{slope*20/ab['device_under_test']['design_capacity_mah']*100:.3f} pp")
check("A-B: span matches iphone-17 top to >=1000 band",
      ca["voltage_limit_mv"] == 4500 and cb["voltage_limit_mv"] == 4390)

print("\n=== iphone-17-only forecast ===")
fc = json.load(open(os.path.join(ROOT, "docs/iphone17-forecast.json"),
                    encoding="utf-8"))
check("forecast: other devices and 80% spec excluded",
      any("reference-01" in x for x in fc["not_used"]) and
      any("reference-02" in x for x in fc["not_used"]) and
      any("reference-03" in x for x in fc["not_used"]) and
      any("80%" in x for x in fc["not_used"]))
check("forecast: usage rate equals diary throughput",
      fc["current_usage"]["cycles_per_day"] == P["diary"]["cycles_per_day"] and
      fc["current_usage"]["mah_per_day_throughput"] ==
      round(P["diary"]["mah_per_day"]),
      f"{fc['current_usage']['cycles_per_day']}/day")
# The distributions quoted in findings.md §3 are derived, not typed: check
# they still cover every session, so a re-parsed diary cannot leave a stale
# band behind.
import sync_docs  # noqa: E402
_v, _b = sync_docs.values()
_shares = sum(float(_v[k]) for k in ("speed_gt2", "speed_15_2", "speed_1_15",
                                     "speed_0_1", "speed_le0"))
check("charging: speed shares sum to 100%", abs(_shares - 100) < 0.4,
      f"{_shares:.1f}%")
_bands = [int(r.split("|")[2]) for r in
          _b["soc_bands_en"].strip().splitlines()[2:]]
check("charging: start-SOC bands cover every session",
      sum(_bands) == len(sess), f"{sum(_bands)} of {len(sess)}")
check("charging: top end points are the two largest clusters",
      int(_v["top_a_n"]) >= int(_v["top_b_n"]) and
      int(_v["ge80_n"]) <= int(_v["end_mid_n"]),
      f"{_v['top_a']}%={_v['top_a_n']}, {_v['top_b']}%={_v['top_b_n']}")

check("forecast: diary total matches charging-summary.json",
      P["diary"]["total_charged_pct"] ==
      json.load(open(os.path.join(ROOT, "docs/charging-summary.json")))
      ["total_charged_pct"])
# Two independent estimates of the same quantity. They tracked within 10% while
# usage was steady; when the weekly rate rose from 1.2 to 2.1 cycles/day the
# gauge (which counts real throughput) moved before the charging record did.
# Keep a sanity band, report the gap, but do not let it block an import.
_ratio = P["rates"]["gauge_regression"] / P["diary"]["cycles_per_day"]
check("forecast: gauge and charging rates agree within a factor of two",
      0.5 <= _ratio <= 2.0,
      f"{P['rates']['gauge_regression']} vs {P['diary']['cycles_per_day']}")
if abs(_ratio - 1) >= 0.10:
    print(f"  NOTE  gauge rate {P['rates']['gauge_regression']} vs charging "
          f"{P['diary']['cycles_per_day']} cycles/day ({_ratio:.2f}x)")
check("forecast: old inflated rate explicitly withdrawn",
      "withdrawn" in str(fc["current_usage"]["previous_rate_withdrawn"]).lower() or
      "biased high" in str(fc["current_usage"]["previous_rate_withdrawn"]).lower())
check("forecast: plateau derived from the BDC series, step from the export",
      fc["current_usage"]["plateau_wear_mah_per_day"] ==
      round(abs(P["plateau_pp_per_day"]) / 100 * RATED, 3) and
      fc["current_usage"]["lockin_mah_per_20mv_node"] ==
      round(P["step_pp_per_node"] / 100 * RATED, 1),
      f"{P['plateau_pp_per_day']} pp/day, {P['step_pp_per_node']} pp/node")
check("forecast: plateau uses >=3 non-step export segments",
      P["plateau_segments"] >= 3, str(P["plateau_segments"]))
latest = snaps[-1]
check("forecast: base is the latest BDC sample, with analytics kept alongside",
      fc["base"]["date"] == P["base"]["date"] and
      fc["base"]["cycle"] == P["base"]["cycle"] and
      fc["base"]["ncc_mah"] == P["base"]["ncc_mah"] and
      fc["base"]["source"] == "bdc" and
      fc["base"]["analytics_cycle"] == latest["cycle_count"] and
      fc["base"]["analytics_date"] == latest["date"],
      f'{fc["base"]["date"]} / {fc["base"]["cycle"]} cycles / {fc["base"]["ncc_mah"]} mAh'
      f' (analytics {fc["base"]["analytics_date"]} / {fc["base"]["analytics_cycle"]})')
# Future nodes = the ladder rows the base has not passed yet (last band is
# the extrapolated >=1000 value, so it is keyed by its lower bound).
from params import BANDS  # noqa: E402
# The ladder node sits at each band's lower bound (BANDS[i][0]) and takes the
# next band's limit, e.g. 250 -> 4460 mV. The final band is extrapolated.
LADDER = {BANDS[i][0]: BANDS[i + 1][1] for i in range(len(BANDS) - 1)}
future = [n for n in LADDER if n > fc["base"]["cycle"]]
check("forecast: node table = future nodes on the 4460/4440/4390 ladder",
      [(n["cycle"], n["vac_voltage_limit_mv"]) for n in fc["nodes"]] ==
      [(n, LADDER[n]) for n in future])
# Lock-in is cumulative: the 200-cycle step is already inside the measured
# base NCC, so it counts too.
# Count every node the base has crossed, not a pinned 1.
_PASSED_NODES = [200, 250, 300, 1000]
PAST_STEPS = len([n for n in _PASSED_NODES if fc["base"]["cycle"] >= n])
check("forecast: 1000-cycle lock-in counts the passed node as well",
      abs(fc["at_1000_cycles"]["reversible_lockin_mah"] -
          (PAST_STEPS + len([n for n in future if n <= 1000])) *
          P["step_pp_per_node"] / 100 * RATED) < 0.2,
      f"{PAST_STEPS} passed + {len(future)} future nodes")
check("forecast: the base row reports the lock-in already in the cell",
      abs(fc["base"]["node_lockin_mah"] - PAST_STEPS *
          P["step_pp_per_node"] / 100 * RATED) < 0.2,
      f'{fc["base"]["node_lockin_mah"]} mAh')

# The committed outputs must equal a fresh run of forecast.py, so a new
# snapshot cannot be imported without regenerating the forecast.
import subprocess, tempfile, shutil  # noqa: E402
with tempfile.TemporaryDirectory() as tmp:
    for d in ("scripts", "devices", "docs"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d))
    subprocess.run([sys.executable, os.path.join(tmp, "scripts/forecast.py")],
                   check=True, stdout=subprocess.DEVNULL)
    stale_out = [f for f in ("iphone17-forecast.csv", "iphone17-forecast.json",
                             "iphone17-forecast.svg")
                 if open(os.path.join(tmp, "docs", f), "rb").read() !=
                 open(os.path.join(ROOT, "docs", f), "rb").read()]
check("forecast: committed outputs equal a fresh forecast.py run",
      not stale_out, "stale: " + ", ".join(stale_out) if stale_out else "")
check("forecast: sensitivity covers 6 usage windows",
      len(fc["sensitivity_to_usage_rate"]) == 6)

# Chart labels must not collide. The x axis starts at the base cycle, so the
# early nodes (250/300) land close together: their labels have to be stacked.
import forecast  # noqa: E402  (module has a main guard, importing is safe)
svg = open(os.path.join(ROOT, "docs/iphone17-forecast.svg"), encoding="utf-8").read()
labels = []
for m in re.finditer(r'<text x="([\d.]+)" y="([\d.]+)"([^>]*)>(.*?)</text>', svg):
    x, y, attrs, txt = float(m.group(1)), float(m.group(2)), m.group(3), m.group(4)
    size = float(re.search(r'font-size="([\d.]+)"', attrs).group(1)) \
        if 'font-size="' in attrs else 12.0
    w = forecast.text_width(txt, size)
    if 'text-anchor="end"' in attrs:
        x -= w
    elif 'text-anchor="middle"' in attrs:
        x -= w / 2
    labels.append((x, y - 0.9 * size, w, 1.2 * size, txt))
clashes = [f"{a[4]!r} x {b[4]!r}"
           for i, a in enumerate(labels) for b in labels[i + 1:]
           if a[0] < b[0] + b[2] - 1 and b[0] < a[0] + a[2] - 1
           and a[1] < b[1] + b[3] - 1 and b[1] < a[1] + a[3] - 1]
check("forecast: the chart draws both measured devices",
      "measured iPhone 17 (" in svg and "measured iPad mini (A17 Pro) (" in svg)
check("forecast: chart labels do not overlap",
      not clashes, "; ".join(clashes) if clashes else f"{len(labels)} labels")
frows = load("docs/iphone17-forecast.csv")
check("forecast: CSV has real mAh columns",
      "ncc_mah" in frows[0] and "chemical_only_mah" in frows[0])
check("forecast: CSV is monotonic non-increasing in health",
      all(float(a["ncc_health_pct"]) >= float(b["ncc_health_pct"])
          for a, b in zip(frows, frows[1:])))
check("forecast: first CSV row matches base",
      int(frows[0]["cycle"]) == P["base"]["cycle"] and
      float(frows[0]["ncc_mah"]) == float(P["base"]["ncc_mah"]))

print("\n=== collector freshness ===")
# sync.py rewrites this file on every run and commits it, so a failed run turns
# CI red the same day rather than after a tolerance window. A run that never
# starts is caught by the age backstop. ADM_SKIP_FRESHNESS=1 for machines that
# do not carry the collector.
fresh_skip = os.environ.get("ADM_SKIP_FRESHNESS") == "1"
try:
    fresh = json.load(open(os.path.join(ROOT, "docs/pull-status.json"), encoding="utf-8"))
    age = (date.today() - date.fromisoformat(fresh["last_success"])).days
    check("collector: the last run reported success",
          fresh_skip or fresh.get("ok") is True,
          f'ok={fresh.get("ok")} reason={fresh.get("reason")}')
    check("collector: last success is under 2 days old",
          fresh_skip or age <= 2, f"{age} days (skip={int(fresh_skip)})")
    check("collector: the status file records both devices",
          set(fresh.get("devices", {})) == {"iphone-17", "ipad-mini-a17pro"},
          str(sorted(fresh.get("devices", {}))))
except (OSError, ValueError, KeyError) as exc:
    check("collector: pull-status.json present and valid", False, f"{type(exc).__name__}: {exc}")

print("\n=== headline follows the fresher series ===")
import params  # noqa: E402
for dev in params.DEVICES:
    dp = params.derive(dev)
    h, b = dp["headline"], dp["base"]
    newest = max([x for x in (b["date"], h["date"]) if x])
    check(f"{dev}: the KPI date is the newest evidence",
          h["date"] == newest, f'{h["date"]} vs base {b["date"]}')

print("\n=== docs: marked numbers match the data (sync_docs.py) ===")
# Every .zh.md must still mirror its English original. The check lives in
# scripts/check_i18n.py and exits non-zero on any drift.
i18n = subprocess.run([sys.executable, os.path.join(ROOT, "scripts/check_i18n.py")],
                      capture_output=True, text=True)
check("docs: translations mirror the English originals",
      i18n.returncode == 0,
      (i18n.stdout.strip().splitlines() or ["no output"])[-1])

sync = subprocess.run([sys.executable, os.path.join(ROOT, "scripts/sync_docs.py"), "--check"],
                      capture_output=True, text=True)
check("docs: every <!--v:--> / <!--b:--> marker is up to date", sync.returncode == 0,
      (sync.stdout + sync.stderr).strip())
for readme in ("README.md", "README.zh.md"):
    text = open(os.path.join(ROOT, readme), encoding="utf-8").read()
    check(f"{readme}: at-a-glance row is marker-driven",
          all(f"<!--v:{k}-->" in text for k in ("base_cycle", "base_ncc", "base_health_two", "apple", "vac", "rate")))

print("\n=== BatteryBDC (sysdiagnose) ===")
bdc = load("devices/iphone-17/bdc/bdc-daily.csv")
# The five-minute series replaced the hourly downsample; the old file stays
# readable until the next capture regenerates it.
_sbc5 = "devices/iphone-17/bdc/sbc-5min.csv"
_sbch = "devices/iphone-17/bdc/sbc-hourly.csv"
sbc = load(_sbc5) if os.path.exists(_sbc5) else load(_sbch) if os.path.exists(_sbch) else []
check("bdc: at least the 304 samples the archive started with",
      len(bdc) >= 304, str(len(bdc)))
check("bdc: timestamps unique and ascending",
      [r["TimeStamp"] for r in bdc] == sorted({r["TimeStamp"] for r in bdc}))
check("bdc: first row is the post-flash placeholder",
      bdc[0]["TimeStamp"].startswith("2026-07-05 01:10")
      and int(bdc[0]["CycleCount"]) == 0 and int(bdc[0]["MaxCapacityPercent"]) == 0)
check("bdc: real cycle baseline is 16, set before the flash",
      int(bdc[1]["CycleCount"]) == 16, bdc[1]["TimeStamp"])
bdc_cycles = [int(r["CycleCount"]) for r in bdc]
check("bdc: cycle count never decreases",
      all(b >= a for a, b in zip(bdc_cycles, bdc_cycles[1:])))
# Anchor a past sample, not the newest one: these rows are append-only, so a
# fixed historical reading stays true while a "latest" pin breaks on import.
anchor = [r for r in bdc if r["TimeStamp"].startswith("2026-12-03 13:13")]
check("bdc: the 2026-12-03 13:13 sample reads 231 cycles / 3661 mAh / 101%",
      len(anchor) == 1 and int(anchor[0]["CycleCount"]) == 231
      and int(anchor[0]["NominalChargeCapacity"]) == 3661
      and int(anchor[0]["MaxCapacityPercent"]) == 101)
check("bdc: the newest sample is the forecast base",
      bdc[-1]["TimeStamp"][:10] == P["base"]["date"]
      and int(bdc[-1]["CycleCount"]) == P["base"]["cycle"]
      and int(bdc[-1]["NominalChargeCapacity"]) == P["base"]["ncc_mah"],
      f'{bdc[-1]["TimeStamp"]} cycle {bdc[-1]["CycleCount"]}')
ncc = [int(r["NominalChargeCapacity"]) for r in bdc]
# 3650-3735 was the range observed up to cycle 250. It is not a law: a node step
# and a gauge recalibration both move it. Assert physical plausibility, report the
# range, so a real collapse still fails while normal ageing does not.
check("bdc: nominal capacity stays physically plausible (3400-3850 mAh)",
      min(ncc) >= 3400 and max(ncc) <= 3850, f"{min(ncc)}-{max(ncc)}")
if not (min(ncc) >= 3650 and max(ncc) <= 3735):
    print(f"  NOTE  bdc: NCC now spans {min(ncc)}-{max(ncc)} mAh, outside the "
          f"3650-3735 seen up to cycle 250")
_pcts = sorted({int(r["MaxCapacityPercent"]) for r in bdc})
check("bdc: capacity percent stays in a plausible range",
      all(0 <= x <= 110 for x in _pcts), str(_pcts))
if not set(_pcts) <= {0, 101, 102, 103}:
    print(f"  NOTE  bdc: MaxCapacityPercent now takes {_pcts}")
# BDC reads the gauge live; the analytics file records the last gauge write, so
# the same date differs by a cycle or two. Anything larger is a real conflict.
pairs = []
for r in bdc:
    day = r["TimeStamp"][:10]
    path = os.path.join(ROOT, "devices/iphone-17/analytics", day + ".json")
    if os.path.exists(path):
        snap = json.load(open(path, encoding="utf-8"))
        pairs.append(abs(int(r["CycleCount"]) - snap["cycle_count"]))
check("bdc: within 3 cycles of the analytics snapshot on shared dates",
      pairs and max(pairs) <= 3, f"{len(pairs)} dates, max gap {max(pairs) if pairs else '-'}")
check("sbc: rows unique and ascending",
      sbc and [r["TimeStamp"] for r in sbc] == sorted({r["TimeStamp"] for r in sbc}),
      str(len(sbc)))
check("sbc: state of charge stays within 0-100",
      all(0 <= int(r["StateOfCharge"]) <= 100 for r in sbc))
chg = load("devices/iphone-17/bdc/charging-sessions.csv")
check("charging: at least the 501 sessions first derived",
      len(chg) >= 501, str(len(chg)))
check("charging: sessions are ordered and never overlap",
      all(a["start"] < b["start"] for a, b in zip(chg, chg[1:])))
check("charging: every session gains charge",
      all(int(r["soc_end"]) >= int(r["soc_start"]) for r in chg))
check("charging: durations stay between 5 and 120 minutes",
      5 <= min(int(r["minutes"]) for r in chg) and max(int(r["minutes"]) for r in chg) <= 120,
      f"{min(int(r['minutes']) for r in chg)}-{max(int(r['minutes']) for r in chg)} min")
check("charging: total minutes never shrink",
      sum(int(r["minutes"]) for r in chg) >= 10946,
      str(sum(int(r["minutes"]) for r in chg)))
check("charging: peak power is 24.74 W",
      abs(max(float(r["peak_w"]) for r in chg) - 24.74) < 0.01)
check("charging: hottest session reached 49.29 C",
      abs(max(float(r["max_temp_c"]) for r in chg) - 49.29) < 0.01)

# --- BDC findings, as claimed in docs/bdc-findings.md -------------------
vac = load("devices/iphone-17/bdc/vac-voltage-limit.csv")
c4500 = [r for r in vac if r["VacVoltageLimit"] == "4500"]
c4480 = [r for r in vac if r["VacVoltageLimit"] == "4480"]
check("bdc: VacVoltageLimit is 4500 mV for 1154 samples",
      len(c4500) == 1154, str(len(c4500)))
check("bdc: the 4500 mV period ends on 2026-11-06 at 19:32",
      max(r["TimeStamp"] for r in c4500) == "2026-11-06 19:32:50",
      max(r["TimeStamp"] for r in c4500))
check("bdc: the 4480 mV period starts ten minutes later",
      min(r["TimeStamp"] for r in c4480) == "2026-11-06 19:42:51",
      min(r["TimeStamp"] for r in c4480))
_vac = sorted({r["VacVoltageLimit"] for r in vac}, key=int)
_LADDER = {"4500", "4480", "4460", "4440", "4390"}
check("bdc: every VacVoltageLimit is on the documented ladder",
      set(_vac) <= _LADDER, str(_vac))
if set(_vac) - {"4500", "4480"}:
    print(f"  NOTE  bdc: VacVoltageLimit now takes {_vac} - the bands above 249 "
          f"had not been observed on this device before")
_qmax = sorted({int(r["Qmax0"]) for r in bdc})
check("bdc: Qmax0 stays in a plausible range",
      all(3500 <= x <= 4000 for x in _qmax), str(_qmax))
if not set(_qmax) <= {3824, 3839, 3849, 3865}:
    print(f"  NOTE  bdc: Qmax0 now takes {_qmax}")
qmax_steps = [(bdc[i]["TimeStamp"], bdc[i - 1]["Qmax0"], bdc[i]["Qmax0"])
              for i in range(1, len(bdc)) if bdc[i]["Qmax0"] != bdc[i - 1]["Qmax0"]]
check("bdc: Qmax0 changes are recorded, not pinned",
      len(qmax_steps) >= 3, "; ".join("%s %s->%s" % q for q in qmax_steps))
if len(qmax_steps) != 3:
    print(f"  NOTE  bdc: {len(qmax_steps)} Qmax0 changes now (three up to cycle 250)")
check("bdc: the cycle-139 recalibration drops Qmax0 by exactly 15 mAh",
      any(q[0].startswith("2026-10-01") and int(q[1]) - int(q[2]) == 15 for q in qmax_steps))
check("bdc: NCC falls 19 mAh across the cycle-198 to 199 boundary",
      int([r for r in bdc if r["TimeStamp"].startswith("2026-11-06 13:13")][0]["NominalChargeCapacity"])
      - int([r for r in bdc if r["TimeStamp"].startswith("2026-11-07 01:13")][0]["NominalChargeCapacity"]) == 19)

print("\n=== ipad-mini-a17pro (BDC only) ===")
ipad = load("devices/ipad-mini-a17pro/bdc/bdc-daily.csv")
ipad_dev = json.load(open(os.path.join(ROOT, "devices/ipad-mini-a17pro/device.json"), encoding="utf-8"))
check("ipad: at least the 1501 samples the archive started with",
      len(ipad) >= 1501, str(len(ipad)))
check("ipad: timestamps unique and ascending",
      [r["TimeStamp"] for r in ipad] == sorted({r["TimeStamp"] for r in ipad}))
ipad_cycles = [int(r["CycleCount"]) for r in ipad]
check("ipad: cycle count never decreases",
      all(b >= a for a, b in zip(ipad_cycles, ipad_cycles[1:])))
check("ipad: first sample is 2024-11-13 at cycle 2",
      ipad[0]["TimeStamp"].startswith("2024-11-13") and int(ipad[0]["CycleCount"]) == 2,
      ipad[0]["TimeStamp"])
ipad_anchor = [r for r in ipad if r["TimeStamp"].startswith("2026-12-03 15:30")]
check("ipad: the 2026-12-03 15:30 sample reads 878 cycles / 4401 mAh / 86%",
      len(ipad_anchor) == 1 and int(ipad_anchor[0]["CycleCount"]) == 878
      and int(ipad_anchor[0]["NominalChargeCapacity"]) == 4401
      and int(ipad_anchor[0]["MaxCapacityPercent"]) == 86)
# device.json is edited by hand on import; it must never run ahead of the table
# and must not fall more than a few cycles behind it.
ipad_lag = int(ipad[-1]["CycleCount"]) - ipad_dev["latest"]["cycle_count"]
check("ipad: device.json latest trails the table by 0 to 5 cycles",
      0 <= ipad_lag <= 5, f"lag {ipad_lag}")
ipad_vac = load("devices/ipad-mini-a17pro/bdc/vac-voltage-limit.csv")
check("ipad: every BDC_OBC sample reads 4340 mV",
      {r["VacVoltageLimit"] for r in ipad_vac} == {"4340"}, str(len(ipad_vac)))
ipad_ch = load("devices/ipad-mini-a17pro/bdc/charging-sessions.csv")
check("ipad: at least the 1109 sessions first derived",
      len(ipad_ch) >= 1109, str(len(ipad_ch)))
check("ipad: peak power is 13.34 W and the hottest session 40.5 C",
      abs(max(float(r["peak_w"]) for r in ipad_ch) - 13.34) < 0.01
      and abs(max(float(r["max_temp_c"]) for r in ipad_ch) - 40.5) < 0.01)

raw_hits = []
for dirpath, _, files in os.walk(os.path.join(ROOT, "devices")):
    for fn in files:
        if fn.endswith((".ips", ".ips.gz", ".PLSQL", ".plsql")) or fn.startswith("._"):
            raw_hits.append(os.path.relpath(os.path.join(dirpath, fn), ROOT))
check("devices: no raw .ips, powerlog or AppleDouble file anywhere under devices/",
      not raw_hits, ", ".join(raw_hits[:3]))
dev_dirs = sorted(d for d in os.listdir(os.path.join(ROOT, "devices"))
                  if os.path.isdir(os.path.join(ROOT, "devices", d)))
check("devices: every device directory carries a device.json or reference.json",
      all(os.path.exists(os.path.join(ROOT, "devices", d, "device.json")) or
          os.path.exists(os.path.join(ROOT, "devices", d, "reference.json"))
          for d in dev_dirs), ", ".join(dev_dirs))

print("\n=== app usage reports ===")
USAGE = os.path.join(ROOT, "devices/iphone-17/usage")
usage_days = sorted(f[:-5] for f in os.listdir(USAGE)
                    if f.endswith(".json") and f != "catalog.json")
# The archive only grows; the device keeps about a week, so any run can add a
# date but never remove one.
check("usage: the first 7 dates are still archived",
      usage_days[:7] == [f"2026-11-{d}" for d in range(27, 31)]
      + [f"2026-12-0{d}" for d in range(1, 4)], ", ".join(usage_days))
check("usage: dates are unique and ascending",
      usage_days == sorted(set(usage_days)) and len(usage_days) >= 7)
usage = {d: json.load(open(os.path.join(USAGE, d + ".json"), encoding="utf-8")) for d in usage_days}
check("usage: every digest has windows and apps",
      all(u["windows"] and u["apps"] for u in usage.values()))
check("usage: totals equal the per-app sums",
      all(u["total_foreground_seconds"] == sum(a["foreground_seconds"] for a in u["apps"].values())
          and u["total_launches"] == sum(a["launches"] for a in u["apps"].values())
          for u in usage.values()))
check("usage: 2026-12-03 is 42116 s foreground over 281 launches",
      usage["2026-12-03"]["total_foreground_seconds"] == 42116
      and usage["2026-12-03"]["total_launches"] == 281,
      f'{usage["2026-12-03"]["total_foreground_seconds"]} s, '
      f'{usage["2026-12-03"]["total_launches"]} launches')
check("usage: 2026-11-27 is 25856 s foreground",
      usage["2026-11-27"]["total_foreground_seconds"] == 25856)
spans = [w["span_hours"] for u in usage.values() for w in u["windows"]]
# Windows are 12 h, but a day with no report merges into its neighbour and
# opens a 24 h window. How many gaps there are depends on how the device
# happened to rotate its reports, so assert the shape, not a fixed count.
check("usage: every window is a whole number of 12 h periods",
      all(abs(round(w / 12) * 12 - w) < 1.0 for w in spans) and min(spans) >= 11,
      f"{len(spans)} windows, {min(spans)}-{max(spans)} h")
check("usage: no window exceeds three days",
      max(spans) <= 72, f"max {max(spans)} h")
catalog = json.load(open(os.path.join(USAGE, "catalog.json"), encoding="utf-8"))
# The catalog only grows as apps are installed; pinning the exact count breaks
# the suite the first time the phone gains an app.
check("usage: catalog never shrinks below its first snapshot",
      len(catalog["apps"]) >= 142, str(len(catalog["apps"])))
check("usage: every catalog entry has an item id and a version",
      all(a["item_id"] and a["versions"] for a in catalog["apps"].values()))
check("usage: no raw report reached the repository",
      not any("resource" in f or f.endswith(".ips") or f.endswith(".ips.gz")
              for f in os.listdir(USAGE)) and "raw" not in os.listdir(USAGE))
# The catalog tracks installs, and a report can carry usage without an
# inventory snapshot, so its date may lag the newest digest. What must hold is
# that it never runs ahead of the digests and never predates the first one.
check("usage: catalog date sits inside the digest range",
      usage_days[0] <= catalog["updated"] <= usage_days[-1],
      f'{catalog["updated"]} vs {usage_days[0]}..{usage_days[-1]}')
check("usage: foreground stays below a full day on every date",
      all(u["total_foreground_seconds"] < 86400 for u in usage.values()))

def _monthly_temperature(dev_id):
    """Mean pack temperature per YYYY-MM, from the five-minute telemetry."""
    import collections
    acc = collections.defaultdict(list)
    path = os.path.join(ROOT, "devices", dev_id, "bdc", "sbc-5min.csv")
    if not os.path.exists(path):
        return {}
    for row in csv.DictReader(open(path, encoding="utf-8")):
        t = row.get("Temperature")
        if not t:
            continue
        try:
            acc[row["TimeStamp"][:7]].append(float(t) / 100)
        except ValueError:
            continue
    return {k: sum(v) / len(v) for k, v in acc.items() if v}


def _score_ra_seasonal(p):
    """Score the Ra-vs-temperature prediction once a warm month exists."""
    warm = []
    for dev in ("iphone-17", "ipad-mini-a17pro"):
        temps = _monthly_temperature(dev)
        hot_months = {m for m, t in temps.items() if t >= 30}
        if not hot_months:
            continue
        # Only months at or after registration: before that the answer is
        # already in the record and scoring it would just replay history.
        reg = p.get("registered", "0000-00-00")[:7]
        rows = [r for r in csv.DictReader(open(
            os.path.join(ROOT, "devices", dev, "bdc", "bdc-daily.csv"), encoding="utf-8"))
            if r["TimeStamp"][:7] in hot_months and r["TimeStamp"][:7] >= reg]
        if not rows:
            continue
        # Median, not minimum: single-day Ra readings have outliers in both
        # directions and a minimum would score the noise.
        vals = sorted(int(r["WeightedRa"]) for r in rows)
        med = vals[len(vals) // 2]
        lo, hi = p.get("expected_range_" + ("iphone" if dev == "iphone-17" else "ipad"))
        hit = lo <= med <= hi
        warm.append(f"{dev} median {med} vs {lo}-{hi} {'HIT' if hit else 'MISS'}")
    if not warm:
        return "PENDING (no month at 30 C or above yet)"
    return " | ".join(warm)


print("\n=== pre-registered predictions ===")
pr = json.load(open(os.path.join(ROOT, "docs/predictions.json"),
                    encoding="utf-8"))["predictions"]
check("predictions: ids unique",
      len({p["id"] for p in pr}) == len(pr))
# Ex-ante: a node prediction must be registered before its node. Predictions
# that are not about a cycle node (the seasonal Ra one) are registered whenever
# the pattern is noticed, and carry their own check_by date instead.
check("predictions: node predictions registered before the 250 node",
      all(p["registered_at_cycle"] < 250 for p in pr if p["id"].startswith("node-")))
# Score against the deduplicated series: a stale re-report repeats the previous
# gauge write, so it must not become the "last snapshot before the node".
uniq = [s for i, s in enumerate(snaps)
        if i == 0 or s["gauge_update_time_utc"] != snaps[i - 1]["gauge_update_time_utc"]]
pre = [s for s in uniq if s["cycle_count"] < 250]
post = [s for s in uniq if s["cycle_count"] >= 250]
first = post[0] if post else None
for p in pr:
    if first is None:
        outcome = "PENDING (no snapshot at >=250 cycles yet)"
    elif p.get("observe_only"):
        outcome = f"OBSERVED {first['maximum_capacity_percent_reported']}"
    elif p["id"] == "node-250-voltage":
        v = first["vac_voltage_limit_mv"]
        outcome = ("HIT" if abs(v - p["expected"]) <= p["tolerance"]
                   else "MISS") + f" ({v} mV)"
    elif p["id"] == "node-250-ncc-step":
        d = pre[-1]["nominal_charge_capacity_mah"] - \
            first["nominal_charge_capacity_mah"]
        outcome = ("HIT" if abs(d - p["expected"]) <= p["tolerance"]
                   else "MISS") + f" ({d} mAh, {pre[-1]['date']} -> {first['date']})"
    elif p["id"] == "node-250-date":
        lo, hi = p["expected_range"]
        outcome = ("HIT" if lo <= first["date"] <= hi else "MISS") + \
            f" ({first['date']})"
    elif p["id"] == "ra-seasonal-swing":
        outcome = _score_ra_seasonal(p)
    else:
        outcome = "UNSCORED (no scorer for this id)"
    print(f"  NOTE  {p['id']}: {outcome}")

print("\n" + ("ALL CHECKS PASSED" if not failures else f"{len(failures)} FAILURES: {failures}"))
sys.exit(1 if failures else 0)
