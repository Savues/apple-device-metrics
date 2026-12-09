# iPhone 17 — the primary device

[English](README.md) · [中文](README.zh.md)

The only device here with the full pipeline: a daily analytics import, a BDC
archive, a transcribed charging diary, and a forecast. The iPad mini carries BDC
only, and the reference devices are single snapshots.

## What is here

| Path | Contents |
|------|----------|
| `device.json` | nameplate, flash date, charging regime |
| `analytics/YYYY-MM-DD.json` | one whitelisted extraction per daily analytics file, <!--v:iphone-17:snap_n-->31<!--/--> dates |
| `analytics-timeline.csv` | date / cycle / voltage / health, one row per snapshot |
| `health-samples.csv` | 6 rows from the plain-text health export |
| `charging-sessions.csv` | <!--v:iphone-17:sessions-->503<!--/--> sessions, de-identified from BDC |
| `bdc/` | <!--v:iphone-17:bdc_n-->309<!--/--> daily BDC samples, <!--v:iphone-17:bdc_sessions-->509<!--/--> derived charging sessions, the OBC voltage ceiling |
| `usage/` | App Store telemetry: per-app launches and foreground time |
| `ANALYTICS-EVIDENCE.md` | raw analytics fields and the confirmed voltage step |
| `voltage-reading.md` | the single terminal-voltage measurement |

## Two series, two jobs

`analytics/` is the daily anchor: it fixes the 08:00 collection time, records
when the gauge was last written, and carries the four fields BDC does not have
— Apple's displayed percentage, `AppleRawMaxCapacity`, the daily average
temperature and `TotalOperatingTime`. It only survives about a week on the
device, so a missed day is a lost day.

`bdc/` is the history: two gauge reads a day since the flash date, immune to the
retention window, plus five-minute telemetry and derived charging sessions. The
forecast base and every curve on the site come from here.

Where the two overlap they agree: NCC matches exactly on 22 of the 25 shared
dates and within 1 mAh on the other three, and the cycle count differs by 0 to 2
because BDC reads the gauge live while the analytics file records the last
write. `verify.py` asserts both.

## Regenerating

```sh
sh scripts/pull_device.sh    # daily analytics, 7-day device window
sh scripts/pull_usage.sh     # App Store usage reports, 7-day device window
sh scripts/pull_bdc.sh       # BDC history, 114 s and 56 MB, never expires
sh scripts/update.sh         # re-derive the forecast, refresh markers, verify
```
