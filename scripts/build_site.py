#!/usr/bin/env python3
"""Assemble the GitHub Pages site into _site/ (not committed).

Copies site/ plus the published data files the page reads, so the page always
shows the repository's current numbers.
    python3 scripts/build_site.py && python3 -m http.server -d _site
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from params import BANDS, RATED  # noqa: E402
OUT = os.path.join(ROOT, "_site")
DATA = [
    "docs/iphone17-forecast.json", "docs/iphone17-forecast.csv",
    "docs/predictions.json", "docs/charging-summary.json",
    "devices/iphone-17/analytics-timeline.csv",
    "devices/iphone-17/health-samples.csv",
    "devices/iphone-17/charging-sessions.csv",
    "devices/iphone-17/bdc/bdc-daily.csv",
    # Two files share a basename; rename the BDC one so it does not overwrite
    # the diary copy in data/.
    ("devices/iphone-17/bdc/charging-sessions.csv", "bdc-charging-sessions.csv"),
    ("devices/ipad-mini-a17pro/bdc/bdc-daily.csv", "ipad-mini-a17pro-bdc-daily.csv"),
]

if os.path.isdir(OUT):
    shutil.rmtree(OUT)
shutil.copytree(os.path.join(ROOT, "site"), OUT)
os.makedirs(os.path.join(OUT, "data"))
for item in DATA:
    src, dest = item if isinstance(item, tuple) else (item, None)
    name = dest or os.path.basename(src)
    shutil.copy(os.path.join(ROOT, src), os.path.join(OUT, "data", name))
# Per-device summary for the KPI block and the comparison.
import params  # noqa: E402
summary = []
for dev in params.DEVICES:
    dp = params.derive(dev)
    vac = dp["base"]["vac_voltage_limit_mv"]
    if vac is None and dp["bdc"]["vac"]:
        vac = int(dp["bdc"]["vac"][-1])
    summary.append({
        "id": dev,
        "label": dp["label"],
        "rated": dp["rated_mah"],
        # The KPI follows whichever series is fresher, not the BDC anchor used
        # by the forecast; see params.derive()["headline"].
        "date": dp["headline"]["date"],
        "cycle": dp["headline"]["cycle"],
        "ncc": dp["headline"]["ncc_mah"],
        "health": round(dp["headline"]["health_pct"], 2),
        "source": dp["headline"]["source"],
        "sessions": dp["diary"]["sessions"],
        "span": dp["diary"]["span_days"],
        "rate": dp["diary"]["cycles_per_day"],
        "vac": vac,
        "bdc_n": dp["bdc"]["rows"],
        "first": dp["bdc"]["first"],
        "has_analytics": dp["has_analytics"],
        "snap_n": dp["snapshot_count"],
    })
with open(os.path.join(OUT, "data", "devices-summary.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2)

# Devices the history chart draws, each against its own design capacity so the
# two curves share one axis.
devices = []
for dev_id, fname, colour in (
        ("iphone-17", "bdc-daily.csv", "--blue"),
        ("ipad-mini-a17pro", "ipad-mini-a17pro-bdc-daily.csv", "--purple")):
    meta = json.load(open(os.path.join(ROOT, "devices", dev_id, "device.json"),
                          encoding="utf-8"))
    design = (meta.get("gauge_design_capacity_mah")
              or meta.get("rated_capacity_mah"))
    devices.append({"id": dev_id, "design_mah": design, "file": fname, "colour": colour})
with open(os.path.join(OUT, "data", "devices.json"), "w", encoding="utf-8") as f:
    json.dump(devices, f, indent=2)

# The voltage ladder and the nameplate are derived, not typed into the page:
# BANDS[i][0] is a band's lower bound, and the ladder step at that node takes
# the next band's limit (250 -> 4460 mV).
ladder = {"rated_mah": RATED,
          "bands": [{"from": 1, "mv": BANDS[0][1]}] +
                   [{"from": BANDS[i][0], "mv": BANDS[i + 1][1]}
                    for i in range(len(BANDS) - 1)]}
with open(os.path.join(OUT, "data", "voltage-ladder.json"), "w", encoding="utf-8") as f:
    json.dump(ladder, f, indent=2)

# Cache-bust static assets with a content hash so updates show immediately.
import hashlib  # noqa: E402
html = os.path.join(OUT, "index.html")
text = open(html, encoding="utf-8").read()
for asset in ("style.css", "i18n.js", "app.js"):
    h = hashlib.sha1(open(os.path.join(OUT, asset), "rb").read()).hexdigest()[:8]
    text = text.replace(f'"{asset}"', f'"{asset}?v={h}"')
open(html, "w", encoding="utf-8").write(text)
open(os.path.join(OUT, ".nojekyll"), "w").close()
print(f"built {os.path.relpath(OUT, ROOT)}/ with {len(DATA) + 1} data files")
