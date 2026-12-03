# App usage reports — 2026-11-27 → 2026-12-03

[English](README.md) · [中文](README.zh.md)

The device keeps a week of per-application reports in `/Retired`, next to the
daily analytics snapshots. `scripts/pull_usage.sh` reads them and writes one
digest per date here.

## Layout

| Path | Contents |
|------|----------|
| `YYYY-MM-DD.json` | that date's launches, foreground time and resource reports |
| `catalog.json` | installed-app inventory: bundle id, item id, versions, storefront |

## The three report families

| Report | `bug_type` | What it carries |
|--------|-----------|-----------------|
| `xp_amp_app_usage_dnu-*.ips` | 225 | App Store telemetry: `installs` and `launches` events, each with `bundleId`, `itemId`, versions and storefront |
| `<app>.cpu_resource-*.ips` | 202 | microstackshot of one application's CPU use |
| `<app>.diskwrites_resource-*.ips` | 145 | microstackshot of one application's disk writes |

Only the first family is structured: its `launches` events carry
`foregroundDuration`, the per-application usage figure. The two microstackshot
families are plain text with thread stacks; the digest keeps only their header
(bundle, version, sampling window, incident id).

## What the numbers cover

- Reports arrive in back-to-back **12-hour windows**, so a complete date has two.
  `2026-11-29` has one (the noon report is missing) and `2026-11-30` opens with a
  **24.3-hour** window that spans the gap.
- Only **App Store** applications report here. System applications and
  side-loaded ones do not appear.
- `foregroundSeconds` per date ranges from **5.6** to **12.4** hours. It is not
  established whether that figure already sums overlapping applications, so read
  it as an upper bound, not as screen-on time.
- `installs` with `installType: prior` means "already installed", not a new
  install: the noon report lists all **142** applications every day.

## Limits

The device trims `/Retired` after about **7** days, so a missed day is gone. No
Powerlog database is reachable over the pairing connection, which is why there
is no per-application energy figure here — only time in foreground.

The reports themselves are not committed: they carry incident ids, beta
identifiers and app container paths, and the repository only publishes
whitelisted fields. `scripts/pull_usage.sh` keeps them gzipped in a local cache
at `/var/minis/shared/usage-cache` and derives the digests from there.

## Regenerating

```sh
sh scripts/pull_usage.sh          # pull every date the archive is missing
python3 scripts/usage_digest.py /var/minis/shared/usage-cache devices/iphone-01/usage
```
