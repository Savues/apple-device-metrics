# iPhone 17 —— 主设备

[English](README.md) · [中文](README.zh.md)

> 本文为英文原文的中文翻译；数值、字段名与结论以[英文版](README.md)为准。

仓库里唯一一条完整流水线的设备：每日 analytics 导入、BDC 归档、手工转写的充电日记，
以及一份预测。iPad mini 只有 BDC，参考设备只有单次快照。

## 这里有什么

| 路径 | 内容 |
|------|------|
| `device.json` | 铭牌、刷机日、充电策略 |
| `analytics/YYYY-MM-DD.json` | 每份每日 analytics 文件一份白名单抽取，共 <!--v:iphone-17:snap_n-->27<!--/--> 个日期 |
| `analytics-timeline.csv` | 日期 / 循环 / 电压 / 健康度，快照一行 |
| `health-samples.csv` | 纯文本健康导出的 6 行 |
| `charging-sessions.csv` | <!--v:iphone-17:sessions-->503<!--/--> 次会话，由 BDC 去标识化生成 |
| `bdc/` | <!--v:iphone-17:bdc_n-->308<!--/--> 条 BDC 日采样、<!--v:iphone-17:bdc_sessions-->509<!--/--> 次派生充电会话、OBC 电压上限 |
| `usage/` | App Store 遥测：按应用的启动次数与前台时长 |
| `ANALYTICS-EVIDENCE.md` | analytics 原始字段与已确认的电压台阶 |
| `voltage-reading.md` | 唯一一次端电压实测 |

## 两条序列，两种职责

`analytics/` 是每日锚点：它固定了 08:00 的采集时刻、记录了电量计上一次写入时间，
并携带 BDC 没有的四个字段——Apple 显示值、`AppleRawMaxCapacity`、日平均温度、
`TotalOperatingTime`。它在设备上只存活约一周，漏一天就永久丢失。

`bdc/` 是历史：自刷机日起每天两次电量计读数，不受保留期限制，另有 5 分钟遥测与派生
充电会话。预测的基点与站点上的每条曲线都来自这里。

两者重叠处彼此吻合：25 个共同日期里 NCC 有 22 个完全相同、其余 3 个差 1 mAh；
循环数相差 0 到 2，因为 BDC 实时读电量计，而 analytics 文件记录的是上一次写入。
这两条都有 `verify.py` 的断言。

## 重新生成

```sh
sh scripts/pull_device.sh    # daily analytics, 7-day device window
sh scripts/pull_usage.sh     # App Store usage reports, 7-day device window
sh scripts/pull_bdc.sh       # BDC history, 114 s and 56 MB, never expires
sh scripts/update.sh         # re-derive the forecast, refresh markers, verify
```
