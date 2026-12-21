# Devices — measured only

[English](devices.md) · [中文](devices.zh.md)

Everything on this page comes from the device itself: `BatteryBDC` archives and,
where they exist, the daily analytics snapshots. The earlier documents that
reasoned from a 94-day transcribed diary, from third-party voltage tables or
from a fitted ageing curve are marked **deprecated** at the top of each file and
are kept only as history.

## At a glance

| | iPhone 17 | iPad mini (A17 Pro) |
|---|---:|---:|
| Model / OS | iPhone 17 / iOS 26.4.2 | iPad16,1 / iPadOS 18.7.3 |
| Design capacity (gauge) | <!--v:iphone-17:rated-->3692<!--/--> mAh | <!--v:ipad-mini-a17pro:rated-->5015<!--/--> mAh |
| BDC window | <!--v:iphone-17:bdc_n-->331<!--/--> samples, <!--v:iphone-17:bdc_first-->2026-07-05<!--/--> → <!--v:iphone-17:base_date-->2026-12-17<!--/--> | <!--v:ipad-mini-a17pro:bdc_n-->1528<!--/--> samples, <!--v:ipad-mini-a17pro:bdc_first-->2024-11-13<!--/--> → <!--v:ipad-mini-a17pro:base_date-->2026-12-17<!--/--> |
| Cycle count now | <!--v:iphone-17:base_cycle-->254<!--/--> | <!--v:ipad-mini-a17pro:base_cycle-->890<!--/--> |
| NCC now | <!--v:iphone-17:base_ncc-->3580<!--/--> mAh (<!--v:iphone-17:health_one-->97.0<!--/-->%) | <!--v:ipad-mini-a17pro:base_ncc-->4380<!--/--> mAh (<!--v:ipad-mini-a17pro:health_one-->87.3<!--/-->%) |
| NCC range over the window | <!--v:iphone-17:ncc_lo-->3580<!--/--> – <!--v:iphone-17:ncc_hi-->3730<!--/--> mAh | <!--v:ipad-mini-a17pro:ncc_lo-->4296<!--/--> – <!--v:ipad-mini-a17pro:ncc_hi-->5170<!--/--> mAh |
| Voltage ceiling observed | <!--v:iphone-17:vac-->4500 → 4480 → 4460<!--/--> mV | <!--v:ipad-mini-a17pro:vac-->4340<!--/--> mV |
| Charging sessions | <!--v:iphone-17:sessions-->503<!--/--> | <!--v:ipad-mini-a17pro:sessions-->1109<!--/--> |
| Daily analytics | <!--v:iphone-17:snap_n-->43<!--/--> snapshots, 11-09 → 12-03 | none |
| App usage reports | 7 days, 45 apps | none |

Both curves are drawn on the site and in the README chart as a share of each
device's own design capacity, because 3692 mAh and 5015 mAh do not share a
scale.

## Charging, per device

The BDC charging record covers both devices, so the behaviour numbers below are
measured rather than transcribed.

| | iPhone 17 | iPad mini (A17 Pro) |
|---|---:|---:|
| Sessions | <!--v:iphone-17:bdc_sessions-->556<!--/--> | <!--v:ipad-mini-a17pro:bdc_sessions-->1151<!--/--> |
| Total time on the charger | <!--v:iphone-17:bdc_hours-->204.2<!--/--> h | <!--v:ipad-mini-a17pro:bdc_hours-->668.2<!--/--> h |
| Mean session | <!--v:iphone-17:bdc_avg_min-->22.0<!--/--> min | <!--v:ipad-mini-a17pro:bdc_avg_min-->34.8<!--/--> min |
| Peak power | <!--v:iphone-17:peak_w-->24.74<!--/--> W | <!--v:ipad-mini-a17pro:peak_w-->13.34<!--/--> W |
| Hottest session | <!--v:iphone-17:max_temp-->49.29<!--/--> °C | <!--v:ipad-mini-a17pro:max_temp-->40.5<!--/--> °C |

The phone charges twice as fast and runs hotter; the tablet spends far more
time plugged in. Neither figure is a battery-health input here — it is a
behaviour record.

## What each source is for

`bdc/` is the primary series. It starts at the flash date, survives reboots and
carries two gauge reads a day plus five-minute telemetry, so the cycle count,
the capacity trajectory and the charging record all come from it.

`analytics/` is a daily anchor where the device still has it. It adds four
fields BDC does not carry — Apple's displayed percentage, `AppleRawMaxCapacity`,
the daily average temperature and `TotalOperatingTime` — and it records the
gauge write time, which is how a stale re-report is spotted. iOS keeps about a
week of it, so only the iPhone 17 has any.

## App usage (iPhone 17 only)

The App Store telemetry reports per-app launches and foreground duration in
12-hour windows. Seven days are archived, 2026-11-27 → 2026-12-03.

| Date | Foreground hours | | Top apps over the week | Hours |
|---|---:|---|---:|
| 2026-11-27 | 7.2 | | Gamersky | 20.4 |
| 2026-11-28 | 5.6 | | Minis | 11.4 |
| 2026-11-29 | 7.5 | | WeChat | 7.6 |
| 2026-11-30 | 12.4 | | Safari | 4.0 |
| 2026-12-01 | 9.7 | | TIM | 4.0 |
| 2026-12-02 | 8.4 | | | |
| 2026-12-03 | 11.7 | | | |

**Read it as an upper bound.** The windows are 12 hours wide and the report
does not say whether overlapping apps are summed, so 5.6 to 12.4 hours a day is
not screen-on time. It also covers App Store applications only: system apps and
sideloaded ones never appear. What it does give is a per-app ranking that no
other source in this repository has.
