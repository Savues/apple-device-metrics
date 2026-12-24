#!/usr/bin/env python3
"""Merge the device's BatteryBDC CSVs into two published tables.

Input is the flat directory that ``ish-idevice battery-archive`` extracts into
(BatteryBDC files from one sysdiagnose; several BDC_Daily files overlap in
time). Output:

  bdc-daily.csv        one row per BDC_Daily sample, deduplicated by TimeStamp
  sbc-5min.csv         every BDC_SBC sample, untrimmed

  The five-minute series is published in full: the discharge current between
  samples is what makes an energy-per-hour-of-use figure possible, and an hourly
  downsample destroys exactly that signal. It costs about 2 MB for five months
  on the phone and 4 MB for two years on the tablet.
  charging-sessions.csv  one row per charging session found in BDC_SBC
  vac-voltage-limit.csv  BDC_OBC samples: the charge voltage ceiling over time

Usage:
    python3 scripts/bdc_digest.py <extracted-dir> <out-dir>

Both tables are rebuilt from the whole extracted directory every run, so a new
capture only ever adds rows. The raw CSVs stay outside the repository: they
carry the same values but also the ChemID, the gas-gauge firmware string and
the TimeAtHighSoc blob.

Notes carried into the data rather than fixed here:
  * the first BDC_Daily row of a flashed device is a reset placeholder
    (CycleCount 0, MaxCapacityPercent 0); it is kept, not corrected;
  * BDC runs one to two cycles ahead of the daily analytics snapshot, because
    the analytics file records the last gauge write, not the moment it was
    collected.
"""
import csv
import datetime as dt
import glob
import json
import os
import sys

DAILY_COLS = ["TimeStamp", "CycleCount", "NominalChargeCapacity",
              "MaxCapacityPercent", "Qmax0", "WeightedRa", "ChargingVoltage"]
SBC_COLS = ["TimeStamp", "Voltage", "Amperage", "InstantAmperage", "Temperature",
            "StateOfCharge", "IsCharging", "PresentDOD0"]
OBC_COLS = ["TimeStamp", "VacVoltageLimit", "ExternalConnected", "NotChargingReason"]
CHARGE_COLS = ["session_id", "start", "minutes", "soc_start", "soc_end",
               "peak_w", "avg_w", "max_temp_c", "samples"]

# BDC_SBC samples about every five minutes; two charging samples further apart
# than this belong to different sessions (a cable swap or a short unplug).
GAP_MINUTES = 30
NOMINAL_STEP_MINUTES = 5


def read_rows(files, wanted):
    out = {}
    for path in files:
        with open(path, newline="", encoding="utf-8", errors="replace") as f:
            for row in csv.DictReader(f):
                ts = row.get("TimeStamp")
                if not ts:
                    continue
                out[ts] = {k: row.get(k, "") for k in wanted}
    return out


def write_csv(path, cols, rows):
    # The capture only reaches back as far as the device's rolling window. A
    # plain rewrite therefore drops rows that have rotated out - the iPad's
    # session count fell from 1109 to 1093 that way. Merge with what is already
    # published: the raw files are the source of truth only for their window.
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            for old in csv.DictReader(f):
                key = old.get(cols[0])
                if key and key not in rows:
                    rows[key] = old
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for ts in sorted(rows):
            w.writerow(rows[ts])
    return len(rows)


def sorted_samples(rows):
    """Every sample, in time order. No downsampling — see the module docstring."""
    return {ts: rows[ts] for ts in sorted(rows)}


def charging_sessions(rows):
    """Group charging samples into sessions, the same way ish-idevice does."""
    sessions, current = [], []
    for ts in sorted(rows):
        row = rows[ts]
        if str(row.get("IsCharging", "")) != "1":
            if current:
                sessions.append(current)
                current = []
            continue
        if current:
            prev = current[-1][0]
            gap = (dt.datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
                   - dt.datetime.strptime(prev, "%Y-%m-%d %H:%M:%S")).total_seconds() / 60
            if gap > GAP_MINUTES:
                sessions.append(current)
                current = []
        current.append((ts, row))
    if current:
        sessions.append(current)

    out = []
    for n, sess in enumerate(sessions, 1):
        if len(sess) < 2:
            continue
        first_t = dt.datetime.strptime(sess[0][0], "%Y-%m-%d %H:%M:%S")
        last_t = dt.datetime.strptime(sess[-1][0], "%Y-%m-%d %H:%M:%S")
        minutes = (last_t - first_t).total_seconds() / 60 + NOMINAL_STEP_MINUTES
        watts, temps, socs = [], [], []
        for _, row in sess:
            try:
                w = float(row["Voltage"]) * float(row["Amperage"]) / 1e6
                if w > 0:
                    watts.append(w)
            except (TypeError, ValueError):
                pass
            try:
                temps.append(float(row["Temperature"]) / 100)
            except (TypeError, ValueError):
                pass
            try:
                socs.append(int(float(row["StateOfCharge"])))
            except (TypeError, ValueError):
                pass
        out.append({
            "session_id": "bdc-" + sess[0][0][:10] + "-" + str(n).zfill(2),
            "start": sess[0][0],
            "minutes": round(minutes),
            "soc_start": socs[0] if socs else "",
            "soc_end": socs[-1] if socs else "",
            "peak_w": round(max(watts), 2) if watts else "",
            "avg_w": round(sum(watts) / len(watts), 2) if watts else "",
            "max_temp_c": round(max(temps), 2) if temps else "",
            "samples": len(sess),
        })
    return out


def refresh_latest(out_dir, row):
    """Keep device.json's "latest" pin on the newest row of the table.

    verify.py rejects a pin that trails the table by more than five cycles.
    A weekly BDC capture moves the iPad table eight to ten cycles at a time,
    so a hand-edited pin breaks the run that finally lands the data (it did,
    2026-12-24: lag 8). Refresh it here instead. Devices whose device.json
    carries no "latest" block are left untouched.
    """
    path = os.path.join(os.path.dirname(os.path.abspath(out_dir)), "device.json")
    if not os.path.exists(path):
        return False
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    if "latest" not in doc:
        return False
    want = {
        "timestamp": row["TimeStamp"],
        "cycle_count": int(row["CycleCount"]),
        "nominal_charge_capacity_mah": int(row["NominalChargeCapacity"]),
        "max_capacity_percent": int(row["MaxCapacityPercent"]),
        "qmax0_mah": int(row["Qmax0"]),
    }
    if doc["latest"] == want:
        return False
    doc["latest"] = want
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    return True


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)

    daily_files = sorted(glob.glob(os.path.join(src, "BDC_Daily_*.csv")))
    sbc_files = sorted(glob.glob(os.path.join(src, "BDC_SBC_*.csv")))
    obc_files = sorted(glob.glob(os.path.join(src, "BDC_OBC_*.csv")))
    if not daily_files:
        print("no BDC_Daily_*.csv in {}".format(src), file=sys.stderr)
        return 1

    daily = read_rows(daily_files, DAILY_COLS)
    nd = write_csv(os.path.join(out, "bdc-daily.csv"), DAILY_COLS, daily)

    ns = 0
    nc = 0
    if sbc_files:
        sbc_rows = read_rows(sbc_files, SBC_COLS)
        sbc = sorted_samples(sbc_rows)
        ns = write_csv(os.path.join(out, "sbc-5min.csv"), SBC_COLS, sbc)
        sessions = charging_sessions(sbc_rows)
        sess_path = os.path.join(out, "charging-sessions.csv")
        if os.path.exists(sess_path):
            # Same reason as write_csv: keep sessions whose raw samples have
            # already rotated off the device.
            seen = {r["start"] for r in sessions}
            with open(sess_path, newline="", encoding="utf-8") as f:
                for old in csv.DictReader(f):
                    if old.get("start") and old["start"] not in seen:
                        sessions.append(old)
            sessions.sort(key=lambda r: r["start"])
        with open(sess_path, "w", newline="",
                  encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=CHARGE_COLS)
            w.writeheader()
            w.writerows(sessions)
        nc = len(sessions)

    no = 0
    if obc_files:
        obc = read_rows(obc_files, OBC_COLS)
        no = write_csv(os.path.join(out, "vac-voltage-limit.csv"), OBC_COLS, obc)

    first, last = min(daily), max(daily)
    if refresh_latest(out, daily[last]):
        print("device.json latest refreshed")
    print("daily {} rows ({} -> {})".format(nd, first, last))
    print("sbc {} rows from {} files".format(ns, len(sbc_files)))
    print("charging {} sessions".format(nc))
    print("obc {} samples".format(no))
    print("latest: cycle {} ncc {} max% {}".format(
        daily[last]["CycleCount"], daily[last]["NominalChargeCapacity"],
        daily[last]["MaxCapacityPercent"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
