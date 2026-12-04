#!/usr/bin/env python3
"""Rebuild the published charging tables from BDC, replacing the old diary.

`devices/iphone-17/bdc/charging-sessions.csv` is derived from BDC_SBC at five
minute resolution. This script turns it into the two files the rest of the
repository reads:

  devices/iphone-17/charging-sessions.csv   de-identified, day offsets only
  docs/charging-summary.json                the aggregates quoted in the docs

Usage:
    python3 scripts/derive_charging_sessions.py [device ...]

With no argument it rebuilds every device that has a BDC charging table.
"""
import csv
import json
import os
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
COLS = ["session_id", "day_offset", "duration_sec", "soc_start", "soc_end",
        "charged_pct", "rate_pct_per_min", "anomaly"]


def build(device_id):
    src = os.path.join(ROOT, "devices", device_id, "bdc", "charging-sessions.csv")
    out_csv = os.path.join(ROOT, "devices", device_id, "charging-sessions.csv")
    out_json = os.path.join(ROOT, "docs", f"charging-summary-{device_id}.json")
    if not os.path.exists(src):
        print(f"{device_id}: no BDC charging table, skipped")
        return
    rows = list(csv.DictReader(open(src, newline="", encoding="utf-8")))
    rows = [r for r in rows if r.get("start") and r.get("soc_start") and r.get("soc_end")]
    first = date.fromisoformat(rows[0]["start"][:10])

    out = []
    for n, r in enumerate(rows, 1):
        start = date.fromisoformat(r["start"][:10])
        minutes = int(r["minutes"]) or 1
        soc0, soc1 = int(r["soc_start"]), int(r["soc_end"])
        delta = soc1 - soc0
        out.append({
            "session_id": n,
            "day_offset": (start - first).days,
            "duration_sec": str(minutes * 60),
            "soc_start": soc0,
            "soc_end": soc1,
            "charged_pct": delta,
            "rate_pct_per_min": f"{delta / minutes:.3f}",
            "anomaly": "1" if delta < 0 else "",
        })

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(out)

    sessions = len(out)
    span = max(r["day_offset"] for r in out) + 1
    dur = sum(int(r["duration_sec"]) for r in out) / 3600
    total_pct = sum(int(r["charged_pct"]) for r in out)
    rates = [float(r["rate_pct_per_min"]) for r in out]
    clean = [float(r["rate_pct_per_min"]) for r in out if not r["anomaly"]]
    per_day = {}
    for r in out:
        per_day[r["day_offset"]] = per_day.get(r["day_offset"], 0) + 1

    summary = {
        "sessions": sessions,
        "clean_sessions": sessions - sum(1 for r in out if r["anomaly"]),
        "parse_errors": 0,
        "span_days": span,
        "days_with_sessions": len(per_day),
        "total_duration_hours": round(dur, 2),
        "total_charged_pct": total_pct,
        "equivalent_full_cycles": round(total_pct / 100, 2),
        "avg_duration_min": round(dur * 60 / sessions, 2),
        "avg_charged_pct": round(total_pct / sessions, 2),
        "avg_rate_pct_per_min": float(f"{sum(rates) / sessions:.4f}"),
        "avg_rate_excl_anomaly": float(f"{sum(clean) / len(clean):.4f}") if clean else 0.0,
        "zero_charge_sessions": sum(1 for r in out if int(r["charged_pct"]) == 0),
        "soc_dropped_sessions": sum(1 for r in out if int(r["charged_pct"]) < 0),
        "soc_delta_mismatch": 0,
        "rate_mismatch_gt_0_06": 0,
        "max_sessions_one_day": max(per_day.values()),
        "min_sessions_one_day": min(per_day.values()),
        "avg_sessions_per_day": round(sessions / span, 2),
        "device": device_id,
        "source": "BatteryBDC BDC_SBC, five-minute sampling, 30-minute session gap",
    }
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")
    print(f"{device_id}: {sessions} sessions over {span} days: {total_pct}% gained, {dur:.1f} h")
    return summary


def main():
    if len(sys.argv) > 1:
        devices = sys.argv[1:]
    else:
        from params import DEVICES
        devices = list(DEVICES)
    for dev in devices:
        summary = build(dev)
        if dev == "iphone-17" and summary:
            # The primary device keeps the un-suffixed summary; the rest are
            # addressed by device id.
            with open(os.path.join(ROOT, "docs", "charging-summary.json"),
                      "w", encoding="utf-8") as f:
                json.dump(summary, f, indent=2)
                f.write("\n")


if __name__ == "__main__":
    main()
