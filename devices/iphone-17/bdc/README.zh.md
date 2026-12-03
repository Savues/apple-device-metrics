# BatteryBDC — 2026-07-05 → 2026-12-03

[English](README.md) · [中文](README.zh.md)

> 本文为英文原文的中文翻译；数值、字段名与结论以[英文版](README.md)为准。

Apple 的电池数据采集器在设备内部运行，归档一直保留到手机被刷机为止。
`scripts/pull_bdc.sh` 请求一份 `collectFullLogs=false` 的 sysdiagnose，并在电池目录读完后
立刻停止：这些目录都落在约 324 MB 归档的前 ~53 MB 内，所以一次采集约 **56 MB、114 秒**，
而不是 324 MB、198 秒。设备端仍会生成完整归档，省下的只是传输。

## 文件

| 路径 | 行数 | 内容 |
|------|-----:|------|
| `bdc-daily.csv` | 304 | 每条 `BDC_Daily` 采样一行，`TimeStamp` 去重 |
| `sbc-hourly.csv` | 3,548 | `BDC_SBC` 的 5 分钟遥测，每小时取最后一个样本 |
| `charging-sessions.csv` | 501 | 从 `BDC_SBC` 里切出的每一次充电会话 |
| `vac-voltage-limit.csv` | 1,329 | `BDC_OBC` 采样：充电电压上限，先 4500 mV 后 4480 mV |

`bdc-daily.csv` 的列：`TimeStamp`、`CycleCount`、`NominalChargeCapacity`、
`MaxCapacityPercent`、`Qmax0`、`WeightedRa`、`ChargingVoltage`。
`sbc-hourly.csv` 的列：`TimeStamp`、`Voltage`、`Amperage`、
`InstantAmperage`、`Temperature`、`StateOfCharge`、`IsCharging`、`PresentDOD0`。

采样每天两次，约在 01:10 与 13:10。刷机后的第一行是清零占位值：
`2026-07-05 01:10` 的 `CycleCount` 为 0，而当天傍晚已报 16。这 16 次循环发生在
刷机之前，所以真实基线是 16，不是 0。

这几张表支撑的分析见 [`docs/bdc-findings.md`](../../../docs/bdc-findings.zh.md)。

## 充电会话

`BDC_SBC` 每 5 分钟记录 `IsCharging`、电压、电流与温度，足够把整段记录切成充电会话：
连续的充电采样算一次，间隔达到 30 分钟就切开，时长算到最后一次采样再加一个 5 分钟步长，
功率取 `V x I`。

| 指标 | 数值 |
|---|---|
| 会话数 | 151 天里 501 次，每天 3.3 次 |
| 平均时长 | 21.9 分钟；最长 75 |
| 累计充电时长 | 10946 分钟（182.4 小时） |
| 峰值功率 | 24.74 W |
| 最热的一次 | 49.29 °C |

这份记录与 `devices/iphone-17/charging-sessions.csv` 里的截图日记相互独立：日记覆盖
94 天 382 次，没有功率与温度；BDC 从刷机日开始，由设备直接读出。两者分开放，不合并。

## 与每日 analytics 快照的三点差异

1. **循环数**：BDC 直接读电量计，比 analytics 快 1 到 2 个循环；analytics 记录的是
   上一次 gauge 写入的值，不是采集时刻。同一天不同数字，不是冲突。
2. **容量百分比**：BDC 报 `MaxCapacityPercent` 103 然后 102，而 analytics 全程报
   `maximum_capacity_percent_reported` 101。这是两个不同字段，永远不要互相覆盖。
3. **覆盖范围**：analytics 从归档建立那天开始，BDC 从刷机日开始，早四个半月。

## Powerlog

同一份归档里还有 `logs/powerlogs/*.PLSQL`（约 90 MB，635 张表），带按应用的能耗，
滚动保留 30 天。这里不发布：它的每日合计（11.4 Wh）与 `sbc-hourly.csv` 实测放电
（17.0 Wh）对不上，且相关性很弱，桶的含义仍未定。数字见 `docs/corrections.md`。

## 重新生成

```sh
sh scripts/pull_bdc.sh                                # capture and rebuild
sh scripts/pull_bdc.sh --archive /path/sysdiagnose.tar.gz
python3 scripts/bdc_digest.py /var/minis/shared/battery-cache devices/iphone-17/bdc
```
