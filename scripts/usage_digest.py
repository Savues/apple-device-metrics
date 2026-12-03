#!/usr/bin/env python3
"""Turn the device's app-usage reports into one digest per date.

The App Store telemetry report ``xp_amp_app_usage_dnu`` carries two kinds of
event per application: ``installs`` and ``launches``. The launches carry
``foregroundDuration``, which is the only per-app usage figure the device
hands out without a Powerlog database. The per-app ``*.cpu_resource`` and
``*.diskwrites_resource`` reports add the same applications' build identifiers
and sampling windows.

Usage:
    python3 scripts/usage_digest.py <raw-dir> <out-dir>

`raw-dir` is a cache outside the repository holding either plain or gzipped
``*.ips`` files, one directory per date named YYYY-MM-DD (see pull_usage.sh). Every directory produces ``<out-dir>/YYYY-MM-DD.json`` with
that day's activity, and the install events are folded into
``<out-dir>/catalog.json`` — the installed-application inventory: bundle id,
item id, versions, storefront and how often each was reported.

Everything the reports contain is kept; nothing is inferred. Where a field's
meaning is not established (notably whether `foregroundDuration` is already
summed over the window's launches) the digest records the raw value and the
README says so.
"""
import glob
import gzip
import json
import os
import sys
from collections import defaultdict

SCHEMA = 1
USAGE_PREFIX = "xp_amp_app_usage_dnu"


def read_ips(path):
    """Return (header dict, body). Body is decoded text when it looks like JSON."""
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rb") as f:
        raw = f.read().decode("utf-8", "replace")
    head, _, rest = raw.partition("\n")
    try:
        header = json.loads(head)
    except json.JSONDecodeError:
        header = {}
    return header, rest


def date_of(name):
    for i in range(len(name) - 9):
        chunk = name[i:i + 10]
        if chunk[4] == "-" and chunk[7] == "-" and chunk[:4].isdigit() and chunk[5:7].isdigit() and chunk[8:10].isdigit():
            return chunk
    return None


def kind_of(name):
    if name.startswith(USAGE_PREFIX):
        return "usage"
    if name.endswith(".cpu_resource.ips") or ".cpu_resource-" in name:
        return "cpu"
    if ".diskwrites_resource-" in name or name.endswith(".diskwrites_resource.ips"):
        return "diskwrites"
    return "other"


def empty_app(bundle):
    return {
        "bundle_id": bundle,
        "item_id": None,
        "storefront": None,
        "versions": [],
        "is_system": None,
        "is_beta": None,
        "installs": 0,
        "install_types": {},
        "launches": 0,
        "foreground_seconds": 0,
        "events": 0,
        "first_event": None,
        "last_event": None,
    }


def add_unique(seq, value):
    if value is not None and value not in seq:
        seq.append(value)


def build_day(day_dir):
    date = os.path.basename(day_dir.rstrip("/"))
    files = sorted(glob.glob(os.path.join(day_dir, "*")))
    apps = {}
    windows = []
    resources = []
    sources = []
    for path in files:
        name = os.path.basename(path)
        if not name.endswith(".ips") and not name.endswith(".ips.gz"):
            continue
        sources.append(name)
        header, body = read_ips(path)
        kind = kind_of(name)
        if kind == "usage":
            events = json.loads(body) if body.strip().startswith("[") else []
            if not events:
                continue
            end = max(e.get("rangeEndTime", 0) for e in events)
            start = min(e.get("rangeStartTime", 0) for e in events)
            counts = defaultdict(int)
            for e in events:
                counts[e.get("eventType", "?")] += 1
            windows.append({
                "source": name,
                "start": start,
                "end": end,
                "span_hours": round((end - start) / 3600, 2),
                "events": dict(counts),
            })
            for e in events:
                bundle = e.get("bundleId")
                if not bundle:
                    continue
                app = apps.setdefault(bundle, empty_app(bundle))
                app["events"] += 1
                add_unique(app["versions"], "{} ({})".format(
                    e.get("shortAppVersion"), e.get("bundleVersion")))
                for key, target in (("itemId", "item_id"), ("storefront", "storefront"),
                                    ("isSystemApp", "is_system"), ("isBeta", "is_beta")):
                    if app[target] is None and e.get(key) is not None:
                        app[target] = e[key]
                stamp = e.get("eventTime", 0) / 1000
                if stamp:
                    app["first_event"] = min(app["first_event"] or stamp, stamp)
                    app["last_event"] = max(app["last_event"] or stamp, stamp)
                etype = e.get("eventType")
                if etype == "installs":
                    app["installs"] += e.get("count", 1)
                    itype = e.get("installType", "unknown")
                    app["install_types"][itype] = app["install_types"].get(itype, 0) + 1
                elif etype == "launches":
                    app["launches"] += e.get("count", 1)
                    app["foreground_seconds"] += e.get("foregroundDuration", 0)
        elif kind in ("cpu", "diskwrites"):
            resources.append({
                "source": name,
                "type": kind,
                "app": header.get("name") or header.get("app_name"),
                "bundle_id": header.get("bundleID"),
                "version": "{} ({})".format(header.get("app_version"), header.get("build_version")),
                "adam_id": header.get("adam_id"),
                "duration_ms": int(header["duration_ms"]) if str(header.get("duration_ms", "")).isdigit() else None,
                "incident": header.get("incident_id"),
                "bug_type": header.get("bug_type"),
                "timestamp": header.get("timestamp"),
            })

    activity = {}
    for bundle, app in apps.items():
        if not app["launches"] and not app["foreground_seconds"]:
            continue  # install-only: the catalog keeps it
        activity[bundle] = {
            "launches": app["launches"],
            "foreground_seconds": app["foreground_seconds"],
            "events": app["events"],
        }
    os_version = None
    for path in files:
        try:
            header, _ = read_ips(path)
        except (OSError, UnicodeDecodeError):
            continue
        if header.get("os_version"):
            os_version = header["os_version"]
            break
    return {
        "schema": SCHEMA,
        "date": date,
        "os_version": os_version,
        "sources": sources,
        "windows": windows,
        "total_foreground_seconds": sum(a["foreground_seconds"] for a in activity.values()),
        "total_launches": sum(a["launches"] for a in activity.values()),
        "apps": dict(sorted(activity.items())),
        "resources": sorted(resources, key=lambda r: (r["type"], r["bundle_id"] or "")),
    }, apps


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    raw_dir, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    catalog_path = os.path.join(out_dir, "catalog.json")
    catalog = {"schema": SCHEMA, "apps": {}}
    if os.path.exists(catalog_path):
        with open(catalog_path, encoding="utf-8") as f:
            catalog = json.load(f)
    made = 0
    for day_dir in sorted(d for d in glob.glob(os.path.join(raw_dir, "*")) if os.path.isdir(d)):
        digest, inventory = build_day(day_dir)
        if not digest["windows"] and not digest["resources"]:
            continue
        target = os.path.join(out_dir, digest["date"] + ".json")
        with open(target, "w", encoding="utf-8") as f:
            json.dump(digest, f, ensure_ascii=False, indent=1, sort_keys=False)
            f.write("\n")
        for bundle, app in inventory.items():
            entry = catalog["apps"].setdefault(bundle, {
                "bundle_id": bundle, "item_id": None, "storefront": None,
                "versions": [], "is_system": None, "is_beta": None,
                "install_types": {}, "installs": 0,
                "first_seen": None, "last_seen": None,
            })
            for key in ("item_id", "storefront", "is_system", "is_beta"):
                if entry[key] is None and app[key] is not None:
                    entry[key] = app[key]
            for v in app["versions"]:
                add_unique(entry["versions"], v)
            for itype, count in app["install_types"].items():
                entry["install_types"][itype] = entry["install_types"].get(itype, 0) + count
            entry["installs"] += app["installs"]
            entry["first_seen"] = min(entry["first_seen"] or digest["date"], digest["date"])
            entry["last_seen"] = max(entry["last_seen"] or digest["date"], digest["date"])
        made += 1
        print("{}  apps={} launches={} foreground={}s resources={}".format(
            digest["date"], len(digest["apps"]), digest["total_launches"],
            digest["total_foreground_seconds"], len(digest["resources"])))
    if catalog["apps"]:
        catalog["apps"] = dict(sorted(catalog["apps"].items()))
        catalog["updated"] = max(
            (d["date"] for d in [json.load(open(p, encoding="utf-8"))
                                 for p in glob.glob(os.path.join(out_dir, "*.json"))
                                 if os.path.basename(p) != "catalog.json"]), default=None)
        with open(catalog_path, "w", encoding="utf-8") as f:
            json.dump(catalog, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("catalog: {} apps, updated {}".format(len(catalog["apps"]), catalog["updated"]))
    if not made:
        print("no usage reports found in {}".format(raw_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
