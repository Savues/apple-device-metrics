# ipad-mini-a17pro — iPad mini (A17 Pro)

[English](README.md) · [中文](README.zh.md)

> 本文为英文原文的中文翻译；数值、字段名与结论以[英文版](README.md)为准。

仓库里的第二台设备，也是第一台不是手机的设备。它只有 BDC：没有每日 analytics 导入、
没有充电日记、没有预测。它带来的是同一套电压阶梯上、长达两年的实测曲线——这正是
`iphone-17` 自己永远做不了的对比。

## 这里有什么

| 路径 | 内容 |
|------|----------|
| `device.json` | 型号、初始化日期、设计容量、最新电量计读数 |
| `bdc/bdc-daily.csv` | <!--v:ipad-mini-a17pro:bdc_n-->1502<!--/--> 条日采样，<!--v:ipad-mini-a17pro:bdc_first-->2024-11-13<!--/--> 到 <!--v:ipad-mini-a17pro:base_date-->2026-12-04<!--/--> |
| `bdc/sbc-hourly.csv` | 5 分钟遥测，按小时降采样 |
| `bdc/charging-sessions.csv` | 由 `IsCharging` 切出的 <!--v:ipad-mini-a17pro:bdc_sessions-->1109<!--/--> 次充电会话 |
| `bdc/vac-voltage-limit.csv` | `BDC_OBC` 采样，全部为 <!--v:ipad-mini-a17pro:vac-->4340<!--/--> mV |

来源：通过局域网配对连接抓取的 sysdiagnose（`com.apple.coredevice.diagnosticsservice`），
用与 `scripts/pull_bdc.sh` 相同的步骤提取。原始归档不保留。

## 曲线

当前状态：<!--v:ipad-mini-a17pro:base_cycle-->878<!--/--> 循环，NCC <!--v:ipad-mini-a17pro:base_ncc-->4401<!--/--> mAh
（占 <!--v:ipad-mini-a17pro:rated-->5015<!--/--> mAh 设计容量的 <!--v:ipad-mini-a17pro:health_one-->87.8<!--/-->%），
<!--v:ipad-mini-a17pro:bdc_n-->1502<!--/--> 条采样内区间 <!--v:ipad-mini-a17pro:ncc_lo-->4296<!--/--> – <!--v:ipad-mini-a17pro:ncc_hi-->5170<!--/--> mAh。
被替换的逐月表在 git 历史里；实时数字见 [`docs/devices.md`](../../docs/devices.zh.md)。

## 这台设备确认的三件事

1. **容量百分比并非处处冻结。** `iphone-17` 的 analytics `maximum_capacity_percent_reported`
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

**5 分钟遥测补充了什么**：`BDC_SBC` 确实带终端电压，但只从 2025-11-26（循环约 500）开始。
在这个窗口内它独立印证了上限——2026-03-15 那次从 90% 充到 99%，电芯一直停在 4340 mV，
电流从 1585 mA 递减到 508 mA，是标准的恒压阶段。窗口之外没有任何电芯电压记录。

**要定案**，需要循环 300 之前的 `VacVoltageLimit`，而归档里没有任何东西能提供——
`BDC_OBC`、`BDC_SBC`、`BDC_SmartCharging` 都只滚约 13 个月，powerlog 的滚动周期也类似，
所以这台设备上的早期上限已经消失。上面的算术将是这里能拿到的最强证据。

## 限制

- 只有 BDC：没有 `AppleRawMaxCapacity`、没有日平均温度、没有 gauge 写入时刻。那些仍属手机专属字段集。
- 1,109 次充电会话使用与 `iphone-17` 相同的 30 分钟间隔规则；更短的暂停不会切分。
- `MaxCapacityPercent` 已记录，但换算成 mAh 之前必须带上上面那条说明。

## 重新生成

```sh
ish-idevice --pairing pairing/ipad-mini-a17pro.plist --host 192.168.31.149 --port 49152 \
  battery-archive --no-full-logs /var/minis/shared/ipad-battery
python3 scripts/bdc_digest.py /var/minis/shared/ipad-battery devices/ipad-mini-a17pro/bdc
```
