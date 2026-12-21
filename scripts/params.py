#!/usr/bin/env python3
"""Single source for every number derived from iphone-17's published data.

forecast.py and verify.py both import this module, so a new analytics
snapshot or a re-parsed charging diary changes the forecast without editing
any constant by hand.

Run directly to print the derived parameters:
    python3 scripts/params.py
"""
import csv
import glob
import json
import os
import statistics
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Every device the repository tracks. The primary one keeps the default so the
# existing callers (forecast.py, sync_docs.py, verify.py) read it unchanged;
# the others are peers in the data layer and in the published tables.
DEVICES = {
    "iphone-17": {"label": "iPhone 17", "dir": "devices/iphone-17"},
    "ipad-mini-a17pro": {"label": "iPad mini (A17 Pro)",
                         "dir": "devices/ipad-mini-a17pro"},
}
DEFAULT_DEVICE = "iphone-17"
DEV = os.path.join(ROOT, "devices", DEFAULT_DEVICE)


def device_dir(device_id=DEFAULT_DEVICE):
    return os.path.join(ROOT, DEVICES[device_id]["dir"])


def device_meta(device_id=DEFAULT_DEVICE):
    with open(os.path.join(device_dir(device_id), "device.json"), encoding="utf-8") as f:
        return json.load(f)


def rated_mah(device_id=DEFAULT_DEVICE):
    meta = device_meta(device_id)
    return meta.get("gauge_design_capacity_mah") or meta.get("rated_capacity_mah")


RATED = rated_mah(DEFAULT_DEVICE)

# Third-party cycle-node table for the iPhone 17 series
# (docs/voltage-nodes.md). (node_cycle, cumulative derating in mV).
# The >=1000 value is extrapolated from the iPhone 13 series.
NODES = [(250, 40), (300, 60), (1000, 110)]
FIRST_BAND_MV = 4500

# (upper bound exclusive, software limit mV, band label) — the third-party
# iPhone 17 ladder both the importer and the site render. Kept here so the
# table exists exactly once; annotate_analytics/verify/build_site import it.
BANDS = [(200, 4500, "1-199"), (250, 4480, "200-249"), (300, 4460, "250-299"),
         (1000, 4440, "300-999"), (10 ** 9, 4390, ">=1000")]


def band_of(cycles):
    """-> (expected software limit mV, band label) for a cycle count."""
    for upper, mv, label in BANDS:
        if cycles < upper:
            return mv, label
    return None, "unknown"
STEP_NODE = 200            # the node observed on this device
STEP_THRESHOLD_MAH = 10    # NCC drop above this in one export segment = step
                           # (daily gauge jitter is <=2 mAh)


def _csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _slope(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    return (sum((x - mx) * (y - my) for x, y in zip(xs, ys)) /
            sum((x - mx) ** 2 for x in xs))


def snapshots(device_id=DEFAULT_DEVICE):
    out = []
    for p in sorted(glob.glob(os.path.join(device_dir(device_id), "analytics", "*.json"))):
        with open(p, encoding="utf-8") as f:
            out.append(json.load(f))
    return sorted(out, key=lambda r: r["date"])


def sessions(device_id=DEFAULT_DEVICE):
    path = os.path.join(device_dir(device_id), "charging-sessions.csv")
    return _csv(path) if os.path.exists(path) else []


def health_export(device_id=DEFAULT_DEVICE):
    path = os.path.join(device_dir(device_id), "health-samples.csv")
    return _csv(path) if os.path.exists(path) else []


def non_stale(snaps):
    """Drop files that re-report the previous gauge write."""
    out = []
    for s in snaps:
        if not out or out[-1]["gauge_update_time_utc"] != s["gauge_update_time_utc"]:
            out.append(s)
    return out


def derive(device_id=DEFAULT_DEVICE):
    rated = rated_mah(device_id)
    snaps = snapshots(device_id)
    sess = sessions(device_id)
    export = health_export(device_id)
    latest = snaps[-1] if snaps else None

    # --- charging sessions (BDC_SBC, five-minute sampling) -----------------
    # These describe charging behaviour. They are NOT a throughput measure: the
    # 30-minute merge and the five-minute grid lose short top-ups, so summing
    # SOC gains gives ~0.9 cycles/day where the gauge counts 1.4.
    total_pct = sum(int(r["charged_pct"]) for r in sess) if sess else 0
    last_day = max((int(r["day_offset"]) for r in sess), default=0)
    span_days = (last_day - min((int(r["day_offset"]) for r in sess), default=0) + 1
                 if sess else 0)

    def window(n):
        pct = sum(int(r["charged_pct"]) for r in sess
                  if int(r["day_offset"]) > last_day - n)
        return round(pct / 100 / n, 2)

    # --- recent windows from the gauge itself ------------------------------
    # The diary undercounts throughput (BDC_SBC integration and the gauge both
    # agree with each other, not with the diary), so a short window taken from
    # the diary is biased low. bdc-daily.csv samples the gauge twice a day
    # since the flash, which makes a clean cycles-per-day measurable.
    bdc_path = os.path.join(device_dir(device_id), "bdc", "bdc-daily.csv")
    bdc_rows = list(csv.DictReader(open(bdc_path, newline="", encoding="utf-8")))
    bdc_rows = [r for r in bdc_rows if r.get("TimeStamp") and r.get("CycleCount")]
    bdc_last = date.fromisoformat(bdc_rows[-1]["TimeStamp"][:10])
    bdc_base_cycle = int(bdc_rows[-1]["CycleCount"])
    bdc_last_row = bdc_rows[-1]
    bdc_ncc = [int(r["NominalChargeCapacity"]) for r in bdc_rows if r.get("NominalChargeCapacity")]
    vac_path = os.path.join(device_dir(device_id), "bdc", "vac-voltage-limit.csv")
    vac_vals = sorted({r["VacVoltageLimit"] for r in _csv(vac_path)}) if os.path.exists(vac_path) else []
    chg_path = os.path.join(device_dir(device_id), "bdc", "charging-sessions.csv")
    chg = _csv(chg_path) if os.path.exists(chg_path) else []
    peaks = [float(r["peak_w"]) for r in chg if r.get("peak_w")]
    temps = [float(r["max_temp_c"]) for r in chg if r.get("max_temp_c")]
    mins = [int(r["minutes"]) for r in chg if r.get("minutes")]
    bdc_stats = {
        "rows": len(bdc_rows),
        "sessions": len(chg),
        "hours": round(sum(mins) / 60, 1) if mins else None,
        "avg_min": round(sum(mins) / len(mins), 1) if mins else None,
        "peak_w": round(max(peaks), 2) if peaks else None,
        "max_temp_c": round(max(temps), 2) if temps else None,
        "first": bdc_rows[0]["TimeStamp"][:10],
        "ncc_lo": min(bdc_ncc) if bdc_ncc else None,
        "ncc_hi": max(bdc_ncc) if bdc_ncc else None,
        "vac": vac_vals,
    }
    bdc_base = {
        "date": bdc_last_row["TimeStamp"][:10],
        "cycle": int(bdc_last_row["CycleCount"]),
        "ncc_mah": int(bdc_last_row["NominalChargeCapacity"]),
        "health_pct": int(bdc_last_row["NominalChargeCapacity"]) / rated * 100,
    }

    def bdc_cycle_on(day):
        seen = [int(r["CycleCount"]) for r in bdc_rows if r["TimeStamp"][:10] == day.isoformat()]
        return seen[-1] if seen else None

    def bdc_window(n):
        start = bdc_cycle_on(bdc_last - timedelta(days=n))
        if start is None:
            return None
        return round((bdc_base_cycle - start) / n, 2)

    # --- usage from independent gauge writes ------------------------------
    ns = non_stale(snaps)
    gx = [datetime.fromisoformat(s["gauge_update_time_utc"].replace("Z", "+00:00"))
          .timestamp() / 86400 for s in ns]
    gauge_rate = round(_slope(gx, [s["cycle_count"] for s in ns]), 3) if len(ns) > 1 else None

    # --- old export regression (kept as a sensitivity case) ---------------
    ex = [date.fromisoformat(r["date"]).toordinal() for r in export]
    export_rate = (round(_slope(ex, [int(r["cycle_count"]) for r in export]), 4)
                   if len(export) > 1 else None)

    # --- ageing from the BDC series (Theil-Sen) ----------------------------
    # The six-row export this used to come from is one of the deprecated
    # sources, and it sampled a quiet stretch: 0.00477 pp/day against 0.0140
    # from the daily BDC record. The median of pairwise slopes ignores the
    # gauge recalibrations, which are outliers by construction.
    def _theil_sen(pts):
        step = max(1, len(pts) // 400)
        sample = pts[::step]
        slopes = []
        for i, (t0, v0) in enumerate(sample):
            for t1, v1 in sample[i + 1:]:
                if t1 - t0 >= 7:
                    slopes.append((v1 - v0) / (t1 - t0))
        if not slopes:
            return None
        slopes.sort()
        return slopes[len(slopes) // 2]

    bdc_pts = [(date.fromisoformat(r["TimeStamp"][:10]).toordinal(),
                int(r["NominalChargeCapacity"])) for r in bdc_rows]
    slope_mah_day = _theil_sen(bdc_pts)
    plateau_pp_day = (round(slope_mah_day / rated * 100, 5)
                      if slope_mah_day is not None else None)

    # The step size is measured at the 200-cycle node in the BDC series: the
    # median NCC over the ten cycles either side. The six-row export said 16
    # mAh; the daily record says 19, and this is the finer instrument.
    step_mah = None
    for a, b in zip(bdc_rows, bdc_rows[1:]):
        c = int(b["CycleCount"])
        if STEP_NODE - 10 <= c <= STEP_NODE + 10:
            drop = int(a["NominalChargeCapacity"]) - int(b["NominalChargeCapacity"])
            if step_mah is None or drop > step_mah:
                step_mah = drop
    step_pp = round(step_mah / rated * 100, 2) if step_mah else None

    _bdc_date = bdc_base["date"] if bdc_base else None
    _ana_date = latest["date"] if latest else None
    _analytics_leads = bool(_ana_date and (not _bdc_date or _ana_date > _bdc_date))
    headline = {
        # What the site's KPI shows: whichever series is fresher. BDC is weekly
        # and analytics daily, so anchoring the headline to BDC froze the page
        # for days while newer evidence was already in the repository.
        "date": _ana_date if _analytics_leads else _bdc_date,
        "cycle": (latest["cycle_count"] if _analytics_leads
                  else (bdc_base["cycle"] if bdc_base else None)),
        "ncc_mah": (latest["nominal_charge_capacity_mah"] if _analytics_leads
                    else (bdc_base["ncc_mah"] if bdc_base else None)),
        "health_pct": ((latest["nominal_charge_capacity_mah"] / rated * 100
                        if latest else None) if _analytics_leads
                       else (bdc_base["health_pct"] if bdc_base else None)),
        "source": "analytics" if _analytics_leads else ("bdc" if bdc_base else None),
    }
    return {
        "rated_mah": rated,
        "device": device_id,
        "bdc": bdc_stats,
        "headline": headline,
        "label": DEVICES[device_id]["label"],
        "base": {
            # BDC is the primary series: it never expires, it samples twice a
            # day and it reads the gauge live. The analytics snapshot stays the
            # source for what BDC does not carry (Apple's displayed percentage,
            # the gauge write time, the raw capacity estimate).
            "date": bdc_base["date"] if bdc_base else (latest["date"] if latest else None),
            "cycle": bdc_base["cycle"] if bdc_base else (latest["cycle_count"] if latest else None),
            "ncc_mah": bdc_base["ncc_mah"] if bdc_base else latest["nominal_charge_capacity_mah"],
            "health_pct": (bdc_base["health_pct"] if bdc_base
                           else latest["nominal_charge_capacity_mah"] / rated * 100),
            "apple_display": latest["maximum_capacity_percent_reported"] if latest else None,
            "vac_voltage_limit_mv": latest["vac_voltage_limit_mv"] if latest else None,
            "source": "bdc" if bdc_base else "analytics",
            "analytics_cycle": latest["cycle_count"] if latest else None,
            "analytics_date": latest["date"] if latest else None,
        },
        "snapshot_count": len(snaps),
        "has_analytics": bool(snaps),
        "non_stale_snapshot_count": len(ns),
        "diary": {
            "sessions": len(sess),
            "total_charged_pct": total_pct,
            "span_days": span_days,
            # Usage comes from the gauge, not from the session sums: the
            # charging record only sees what the five-minute sampling caught.
            "cycles_per_day": bdc_window(30),
            "mah_per_day": (bdc_window(30) or 0) * rated,
            "session_cycles_per_day": round(total_pct / 100 / span_days, 2),
        },
        "rates": {
            "recent_7": bdc_window(7),
            "recent_14": bdc_window(14),
            "recent_30": bdc_window(30),
            "recent_60": bdc_window(60),
            "bdc_span": bdc_window((bdc_last - date.fromisoformat(bdc_rows[0]["TimeStamp"][:10])).days or 1),
            "diary_recent_7": window(7),
            "diary_recent_14": window(14),
            "diary_recent_30": window(30),
            "bdc_date": bdc_last.isoformat(),
            "bdc_cycle": bdc_base_cycle,
            "bdc_span_days": (bdc_last - date.fromisoformat(
                bdc_rows[0]["TimeStamp"][:10])).days,
            "gauge_regression": gauge_rate,
            "gauge_span_days": round(gx[-1] - gx[0], 2) if len(gx) > 1 else None,
            "gauge_cycle_delta": (ns[-1]["cycle_count"] - ns[0]["cycle_count"]
                                  if len(ns) > 1 else None),
            "export_regression": export_rate,
        },
        "plateau_pp_per_day": plateau_pp_day,
        "plateau_segments": len(bdc_pts),
        "plateau_source": "BDC Theil-Sen slope, recalibrations treated as outliers",
        "step_pp_per_node": step_pp,
        "step_mah_observed": step_mah,
    }


if __name__ == "__main__":
    print(json.dumps(derive(), indent=2))
