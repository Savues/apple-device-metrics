# ipad-01 — iPad mini (A17 Pro)

[English](README.md) · [中文](README.zh.md)

> 本文为英文原文的中文翻译；数值、字段名与结论以[英文版](README.md)为准。

仓库里的第二台设备，也是第一台不是手机的设备。它只有 BDC：没有每日 analytics 导入、
没有充电日记、没有预测。它带来的是同一套电压阶梯上、长达两年的实测曲线——这正是
`iphone-01` 自己永远做不了的对比。

## 这里有什么

| 路径 | 内容 |
|------|----------|
| `device.json` | 型号、初始化日期、设计容量、最新电量计读数 |
| `bdc/bdc-daily.csv` | 1,501 条日采样，2024-11-13 到 2026-12-03 |
| `bdc/sbc-hourly.csv` | 5 分钟遥测，按小时降采样 |
| `bdc/charging-sessions.csv` | 由 `IsCharging` 切出的 1,109 次充电会话 |
| `bdc/vac-voltage-limit.csv` | 2,724 个 `BDC_OBC` 采样，全部为 4340 mV |

来源：通过局域网配对连接抓取的 sysdiagnose（`com.apple.coredevice.diagnosticsservice`），
用与 `scripts/pull_bdc.sh` 相同的步骤提取。原始归档不保留。

## 曲线

| 月份 | 循环 | NCC | MaxCapacityPercent | Qmax0 | WeightedRa |
|-------|-------:|----:|-------------------:|------:|-----------:|
| 2024-11-13 | 2 | 5162 | 104 | 5284 | 60 |
| 2025-01 | 113 | 5058 | 101 | 5251 | 58 |
| 2025-05 | 287 | 4799 | 96 | 5140 | 60 |
| 2025-09 | 426 | 4776 | 95 | 5126 | 74 |
| 2026-01 | 542 | 4578 | 92 | 4918 | 76 |
| 2026-05 | 677 | 4588 | 91 | 4918 | 68 |
| 2026-09 | 805 | 4503 | 89 | 4818 | 57 |
| 2026-12-03 | 878 | 4401 | 86 | 4747 | 86 |

## 这台设备确认的三件事

1. **容量百分比并非处处冻结。** `iphone-01` 的 analytics `maximum_capacity_percent_reported`
   在每一份快照里都是 101；这里的 BDC 字段却从 104 一路走到 86，全程跟着 `NCC` 走。
   两台设备汇报的是不同的东西，而不是互相矛盾。
2. **4340 mV 就是 4.45 V 平台的 300–999 档。** 全部 2,724 个 `BDC_OBC` 采样都是 4340 mV，
   正是 4.45 − 3×0.02 − 0.05 的预测值。`reference-01` 坐在同一套阶梯上，现在有了连续一年的实测。
3. **百分比背后的分母不是设计容量。** 用 `NCC` 除以 `MaxCapacityPercent` 得到 4873 到 5148 mAh，
   中位 4998，而设备报告的 `DesignCapacity` 是 5015。和手机上的 `DailyMaxSoc` 一样，
   这是个缩放规则未公开的内部比值。

## 这台设备降过压吗？

很可能降过，但这份归档看不到台阶。承载上限的字段只有 `VacVoltageLimit`，而带它的
2,724 个 `BDC_OBC` 采样从**循环 477**（2025-11-15）才开始，一直到循环 878。全部读数
都是 **4340 mV**。在同一个档位内 400 个循环保持恒定，正是阶梯模型在"降过"和"没降"
两种假设下都会给出的结果，所以这个观测既不能确认也不能否证降压。

两条间接证据指向"降过"：

1. **算术正好落在某一级上。** 4340 mV 恰好等于 4400 − 3×0.02，即 4.40 V 平台的
   300–999 档。若是 4.45 V 平台，同一档应是 4390 mV；要得到 4340 mV 就得再降那条
   只在 1000 循环生效的 −0.05 V —— 而它才 878 循环。
2. **充电电压的上包络在下降。** `ChargingVoltage` 的每日最大值在循环 0–99 是 4419 mV，
   100–199 是 4381 mV，200–299 是 4363 mV，500 循环之后基本不超过 4340 mV。
   7 个超过 4400 mV 的样本全部落在 100 循环之前。这正是几次 20 mV 台阶的形状，
   尽管 `ChargingVoltage` 是被采样的目标值，不是上限本身。

**要定案**，需要循环 300 之前的 `VacVoltageLimit`。同一份 sysdiagnose 里的 powerlog
数据库保存着电池配置历史；这次抓取没有加 `--keep-archive`，所以那份数据不在这里。

## 限制

- 只有 BDC：没有 `AppleRawMaxCapacity`、没有日平均温度、没有 gauge 写入时刻。那些仍属手机专属字段集。
- 1,109 次充电会话使用与 `iphone-01` 相同的 30 分钟间隔规则；更短的暂停不会切分。
- `MaxCapacityPercent` 已记录，但换算成 mAh 之前必须带上上面那条说明。

## 重新生成

```sh
ish-idevice --pairing pairing/ipad-mini-a17pro.plist --host 192.168.31.149 --port 49152 \
  battery-archive --no-full-logs /var/minis/shared/ipad-battery
python3 scripts/bdc_digest.py /var/minis/shared/ipad-battery devices/ipad-01/bdc
```
