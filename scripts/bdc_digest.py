#!/usr/bin/env python3
"""Merge the device's BatteryBDC CSVs into two published tables.

Input is the flat directory that ``ish-idevice battery-archive`` extracts into
(BatteryBDC files from one sysdiagnose; several BDC_Daily files overlap in
time). Output:

  bdc-daily.csv    one row per BDC_Daily sample, deduplicated by TimeStamp
  sbc-hourly.csv   one row per hour, last BDC_SBC sample of that hour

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
import glob
import os
import sys

DAILY_COLS = ["TimeStamp", "CycleCount", "NominalChargeCapacity",
              "MaxCapacityPercent", "Qmax0", "WeightedRa", "ChargingVoltage"]
SBC_COLS = ["TimeStamp", "Voltage", "Amperage", "InstantAmperage", "Temperature",
            "StateOfCharge", "IsCharging", "PresentDOD0"]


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
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for ts in sorted(rows):
            w.writerow(rows[ts])
    return len(rows)


def downsample_hourly(rows):
    """Keep the last sample of each hour: 5-minute data would be 105k rows a year."""
    hourly = {}
    for ts in sorted(rows):
        hourly[ts[:13] + ":00" if len(ts) >= 13 else ts] = rows[ts]
    return hourly


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)

    daily_files = sorted(glob.glob(os.path.join(src, "BDC_Daily_*.csv")))
    sbc_files = sorted(glob.glob(os.path.join(src, "BDC_SBC_*.csv")))
    if not daily_files:
        print("no BDC_Daily_*.csv in {}".format(src), file=sys.stderr)
        return 1

    daily = read_rows(daily_files, DAILY_COLS)
    nd = write_csv(os.path.join(out, "bdc-daily.csv"), DAILY_COLS, daily)

    ns = 0
    if sbc_files:
        sbc = downsample_hourly(read_rows(sbc_files, SBC_COLS))
        ns = write_csv(os.path.join(out, "sbc-hourly.csv"), SBC_COLS, sbc)

    first, last = min(daily), max(daily)
    print("daily {} rows ({} -> {})".format(nd, first, last))
    print("hourly {} rows from {} SBC files".format(ns, len(sbc_files)))
    print("latest: cycle {} ncc {} max% {}".format(
        daily[last]["CycleCount"], daily[last]["NominalChargeCapacity"],
        daily[last]["MaxCapacityPercent"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
