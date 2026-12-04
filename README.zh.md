<div align="center">

# apple-device-metrics

[English](README.md) · **中文** · [网站](https://savues.github.io/apple-device-metrics/)

[![verify](https://github.com/Savues/apple-device-metrics/actions/workflows/verify.yml/badge.svg)](https://github.com/Savues/apple-device-metrics/actions/workflows/verify.yml)
[![pages](https://github.com/Savues/apple-device-metrics/actions/workflows/pages.yml/badge.svg)](https://savues.github.io/apple-device-metrics/)
[![license: CC0-1.0](https://img.shields.io/badge/license-CC0--1.0-blue.svg)](LICENSE)
![device: iPhone 17](https://img.shields.io/badge/device-iPhone%2017-30a46c.svg)

</div>

两台设备——一台 iPhone 17、一台 iPad mini (A17 Pro)——外加三台单次快照参考设备的电池测量数据，
去标识化后公开。每个数字都来自设备本身：`BatteryBDC` 归档，以及手机还保留着的每日
analytics 快照。没有任何一项是从宣传材料或二手电压表推断出来的。

实测全貌见 [`docs/devices.md`](docs/devices.zh.md)：两台设备并列、充电记录、应用用量数据。
凡依据手工日记或拟合老化曲线的文档，均已在各自文件顶部标注停用。

### iPhone 17 速览（最新电量计读数 <!--v:base_date-->2026-12-04<!--/-->）

| 循环 | NCC | NCC ÷ 3692 | 苹果显示值 | 充电电压上限 | 用量 |
|:-:|:-:|:-:|:-:|:-:|:-:|
| **<!--v:base_cycle-->232<!--/-->** | **<!--v:base_ncc-->3661<!--/--> mAh** | **<!--v:base_health_two-->99.16<!--/-->%** | **<!--v:apple-->101<!--/-->%** | **<!--v:vac-->4480<!--/--> mV** | **<!--v:rate-->1.27<!--/--> 次循环/天** |

下一个节点：250 次循环 → 4460 mV，点估计约 <!--v:date_next-->2026-12-18<!--/-->；按数据里现有的几种用量口径，落在
<!--v:date_next_lo-->2026-12-16<!--/--> … <!--v:date_next_hi-->2026-12-20<!--/-->（已事前登记在
[`docs/predictions.json`](docs/predictions.json)）。1000 次循环那一行同样是 <!--v:date_kilo-->2028-07-30<!--/-->，区间也一样宽：
<!--v:date_kilo_lo-->2028-05-16<!--/--> … <!--v:date_kilo_hi-->2028-11-20<!--/-->。单个日期只是点估计，不是承诺
（见 [`docs/iphone17-forecast.md`](docs/iphone17-forecast.zh.md)）。

<p align="center"><img src="docs/iphone17-forecast.svg" alt="iPhone 17 与 iPad mini 的实测曲线，以及 iPhone 17 的预测" width="760"></p>

*两条实测曲线各自按本机设计容量归一；预测只有 `iphone-17`。`ipad-mini-a17pro` 没有预测——它只有 BDC。*

> 这台机器的充电上限（Charge Limit）设在 80% 兜底，但几乎每次充电都在 80% 之前结束，
> 所以苹果偶尔进行的满充校准，在这 <!--v:span_days-->153<!--/--> 天里一次也没轮到。依赖循环次数的结论（降压节点、预测）
> 不受影响；由电量计推算的容量和显示的 SOC 带有偏差，无法在此量化。细节见
> [`docs/shallow-charging-accuracy.md`](docs/shallow-charging-accuracy.zh.md)。

---

## 设备

| 设备 | 平台 | 数据 | 覆盖 |
|----|----------|------|------|
| [**iPhone 17**](devices/iphone-17/) | iOS 26.4.2，3.887V / 3692mAh / 4.50V 上限 | <!--v:snap_n-->25<!--/--> 份 analytics 快照 + <!--v:export_n-->6<!--/--> 行健康导出、<!--v:sessions-->503<!--/--> 次充电会话、1 次电压读数 | BDC 记录自 2026-07-05 起 <!--v:span_days-->153<!--/--> 天 |
| [**iPad mini (A17 Pro)**](devices/ipad-mini-a17pro/) | iPadOS 18.7.3，设计容量 5015 mAh，目标 4.34 V | 1,501 条 BDC 日采样 + 1,109 次充电会话，无 analytics 导入 | 2024-11-13 → 2026-12-03 |
| [reference-01](devices/reference-01/README.zh.md) | 型号未识别，iOS 17.6.1，1420 循环，3.83V / 2815mAh / 4.45V | 单份 analytics 快照，仅作参考 | 2026-11-15 |
| [reference-02](devices/reference-02/README.zh.md) | 型号未识别，iOS 15.1，3.83V / 3110mAh / 4.45V | 铭牌 + 一份电量计快照（2919 循环，67%）；无 `VacVoltageLimit` | 2026-11-15 |
| [reference-03](devices/reference-03/README.zh.md) | 另一台 **iPhone 17**，iOS 26.7.1，3.887V / 3692mAh / 4.50V —— 与主设备同铭牌 | 201 次循环时的一份电量计快照，4480 mV | 2026-12-01 |

前两台参考机是较旧的机器、使用不规律，仅用来核对降压节点表、两种健康度算法和铭牌能量
算术。`reference-03` 与主设备 iPhone 17 同型号，是本仓库唯一硬件一致的对照：硬件差异被消除，
剩下的只有使用历史 —— 循环数对齐时，两台设备处在同一 4480 mV 档位。它们不进入 `iphone-17` 的统计，也不进入它的预测。唯一作为数据出现的地方是
[`docs/lifetime-projection.md`](docs/lifetime-projection.zh.md) 里的跨设备锚点，那处
标注了它们是参考点。

更多设备可以作为 `devices/` 下的同级目录加进来。

---

## 数据说明了什么

1. "电池健康度"有两个不同的数字。`nominal_health_pct`（<!--v:base_health_two-->99.16<!--/-->%）是
   `NominalChargeCapacity / 3692`，导出工具按固定铭牌算出的比值；苹果自己的
   `MaximumCapacityPercent` 读数是 101，而且跨过 200 次循环的阶跃时没有动。下面
   所有衰减数字说的都是 NCC 比值，不是 iOS 显示的值。见
   [`ANALYTICS-EVIDENCE.md`](devices/iphone-17/ANALYTICS-EVIDENCE.zh.md) §6。

2. 衰减是阶梯式的。中间是 ~0.004%/天的平台期，属于真实的化学老化；另有两次一次性
   下降：126→152 次循环约 −0.41pp，194→208 次循环约 −0.43pp。

3. 194→208 这次下降跨过了第 200 次循环。这与一个流传较广（非官方）的机制吻合：
   iOS 在循环节点下调软件充电电压上限，200 / 250 / 300 每档 0.02V，1000 时 0.05V。
   4.50V 铭牌是电芯的硬件上限，软件目标设在它下面。见
   [`docs/voltage-nodes.md`](docs/voltage-nodes.zh.md)。

4. 电压台阶落在循环 198.5。`VacVoltageLimit` 从 4500 mV 降到 4480 mV 的时刻被
   BatteryBDC 压缩到十分钟内（2026-11-06 19:42），而 analytics 在 200 次循环读到的已是 4480。另一台 4.45V 铭牌、1420 次循环的机器落在 4340 mV，正好是同
   一张表的预测：4.45 − 0.02×3 − 0.05 = 4.34 V。两个铭牌、两个 iOS 版本、一张表。

5. 这部分损失有一部分是可逆的。同一 4.50V 平台的 A/B 测试显示，把上限从 4500 降到
   4390 mV，报告容量少 8.0 pp，而 Qmax 不变；也就是说苹果"1000 次循环剩 80%"里
   大约 40% 是锁容，不是磨损。把目标电压降下来是保护性的。完整曲线见
   [`docs/lifetime-projection.md`](docs/lifetime-projection.zh.md)。

6. 充电行为：<!--v:sessions-->503<!--/--> 次会话、<!--v:span_days-->153<!--/--> 天、<!--v:efc-->140.73<!--/--> 次等效完整循环，平均速率
   <!--v:rate_mean-->1.24<!--/-->%/min（剔除异常后 <!--v:rate_mean_clean-->1.24<!--/-->%/min）。<!--v:zero_sessions-->0<!--/--> 次会话（<!--v:zero_pct-->0.0<!--/-->%）净充入为零，
   有一次插着电 SOC 反而下降；异常行共 <!--v:anom_sessions-->0<!--/--> 条（<!--v:anom_pct-->0.0<!--/-->%）。

7. `Raw Capacity` 是个会漂移的估计值，连续两份快照就能看出来：11-14 → 11-15 它从
   3683 走到 3692 mAh，而 `NominalChargeCapacity` 和健康度都没动。它最后正好落在
   3692 铭牌上，是巧合。

8. −0.43 pp 这个断崖是日常噪声的 16 倍。<!--v:snap_zh-->二十五<!--/-->份连续快照给出的 NCC 是
   <!--v:ncc_range-->3658–3661<!--/--> mAh（抖动 0.027 pp，回弹也算在内），而 `AppleRawMaxCapacity` 摆动了
   <!--v:raw_range-->47<!--/--> mAh（噪声大 <!--v:raw_ratio-->47<!--/--> 倍）。这把阶跃限定在 194→200 次循环之间，速率
   1.50 次循环/天。11-09 那份在第 200 次循环已经是 4480 mV，说明台阶早就发生过；
   BatteryBDC 把它定在 2026-11-06 19:42、循环 198.5，而 `UpdateTime`（本地时间
   2026-11-08 17:08）只是电量计写下它的时刻。11-12 是
   11-11 的过期重复上报，不是新的观测。

完整分析在 [`docs/findings.md`](docs/findings.zh.md)；
[`docs/corrections.md`](docs/corrections.zh.md) 记录了分析过程中发现的错误，以及哪些
早先的说法现在已经作废。

---

## 数据与隐私

充电会话在 `bdc/` 里带墙钟时间戳，所以那张表不进入仓库的原始文件面。这里公开的
会话行只有 `session_id`、`day_offset`（距首条记录的天数，没有日历日期）、
`duration_sec`、`soc_start`、`soc_end`、`charged_pct`、`rate_pct_per_min`、`anomaly`。
发布原始时间戳会暴露作息和出行规律，`scripts/derive_charging_sessions.py` 在生成这张表时
就把它们去掉了。

有两个确实带行为信息的字段是公开的，与其不提，不如点名：每份 analytics 快照里的
`gauge_update_time_utc`（精确到秒；它正是用来区分"过期的重复上报"和"新的一次电量
计写入"），以及每日的 `daily_min_soc_pct` / `daily_max_soc_pct` 区间。健康导出表保留
日期，<!--v:export_zh-->六<!--/-->行，不含行为细节。序列号、UDID、具体机型变体和 analytics 文件名都不发布。
机型系列（`iPhone 17`）发布，具体变体不发布。

---

## 复现

```sh
# Import new analytics files, regenerate the forecast and run every check
scripts/update.sh /path/Analytics-A.ips /path/Analytics-B.ips

# Or only re-run the checks (also confirms the committed forecast equals a
# fresh regeneration, and scores pre-registered predictions)
python3 scripts/verify.py
python3 scripts/check_links.py

# Rebuild the de-identified charging table from the BDC archive
python3 scripts/derive_charging_sessions.py
```

| 路径 | 内容 |
|------|------|
| [`devices/iphone-17/health-samples.csv`](devices/iphone-17/health-samples.csv) | <!--v:export_n-->6<!--/--> 行第三方健康导出，与 analytics 快照是两回事 |
| [`devices/iphone-17/charging-sessions.csv`](devices/iphone-17/charging-sessions.csv) | <!--v:sessions-->503<!--/--> 次去标识化会话 |
| [`devices/iphone-17/device.json`](devices/iphone-17/device.json) | 铭牌参数 |
| [`devices/iphone-17/voltage-reading.md`](devices/iphone-17/voltage-reading.zh.md) | 一次 4.04V @ 70% 读数与 OCV 核对 |
| [`docs/findings.md`](docs/findings.zh.md) | 完整分析 |
| [`docs/lifetime-projection.md`](docs/lifetime-projection.zh.md) | 跨设备的寿命推理，不是 iPhone 17 的预测 |
| [`docs/iphone17-forecast.md`](docs/iphone17-forecast.zh.md) | 仅用 iPhone 17 数据的曲线，按当前用量（<!--v:rate-->1.27<!--/--> 次循环/天 = <!--v:mah_day-->4689<!--/--> mAh/天） |
| `docs/iphone17-forecast.csv` / `.json` / `.svg` | 预测数据与图表 |
| [`docs/voltage-capacity-experiment.json`](docs/voltage-capacity-experiment.json) | A/B 测量：电压上限与报告容量 |
| [`scripts/forecast.py`](scripts/forecast.py) | 重新生成 iPhone 17 的预测 |
| [`scripts/params.py`](scripts/params.py) | 从公开数据推导每一个预测参数 |
| [`scripts/update.sh`](scripts/update.sh) | 导入 → 时间线 → 预测 → 文档同步 → 校验 |
| [`scripts/sync_docs.py`](scripts/sync_docs.py) | 重填文档里带标记的数字（`<!--v:KEY-->…<!--/-->`、`<!--b:KEY-->…<!--/b-->`）；`--check` 在 `verify.py` 里跑 |
| [`scripts/check_links.py`](scripts/check_links.py) | 断链检查 |
| [`scripts/check_i18n.py`](scripts/check_i18n.py) | 检查 `.zh.md` 是否与英文原文一致 |
| [`docs/predictions.json`](docs/predictions.json) | 事前登记的 250 节点预测，由 `verify.py` 打分 |
| [`docs/voltage-nodes.md`](docs/voltage-nodes.zh.md) | 循环节点电压表，以及它的出处 |
| [`docs/methodology.md`](docs/methodology.zh.md) | 字段定义、单位、已知局限 |
| [`docs/shallow-charging-accuracy.md`](docs/shallow-charging-accuracy.zh.md) | 满充校准为什么一次也没跑，以及影响哪些读数 |
| [`docs/corrections.md`](docs/corrections.zh.md) | 分析过程中发现的错误，附当前状态 |
| [`devices/iphone-17/ANALYTICS-EVIDENCE.md`](devices/iphone-17/ANALYTICS-EVIDENCE.zh.md) | analytics 原始字段与已确认的降压阶跃 |
| [`devices/iphone-17/usage/README.md`](devices/iphone-17/usage/README.md) | 从设备直接读取的按应用用量报告 |
| [`devices/iphone-17/bdc/README.md`](devices/iphone-17/bdc/README.md) | 来自 sysdiagnose 的 BatteryBDC 日表/5 分钟历史，可回溯到刷机日 |
| [`docs/bdc-findings.md`](docs/bdc-findings.md) | BatteryBDC 归档解决了什么：4500 mV 上限、Qmax 重算、真实使用速率 |
| [`docs/adding-a-device.md`](docs/adding-a-device.md) | 新增设备的两层方案，以及哪些代码必须改成按设备取值 |
| `devices/iphone-17/analytics/YYYY-MM-DD.json` | 白名单抽取结果，每天一个文件 |
| [`devices/iphone-17/analytics-timeline.csv`](devices/iphone-17/analytics-timeline.csv) | 日期 / 循环 / 电压 / 健康度，每份快照一行 |
| [`docs/charging-summary.json`](docs/charging-summary.json) | 汇总统计 |
| [`scripts/verify.py`](scripts/verify.py) | 一致性检查 |
| [`scripts/derive_charging_sessions.py`](scripts/derive_charging_sessions.py) | 从 BDC 生成去标识化的充电表与汇总 |
| [`scripts/extract_analytics.py`](scripts/extract_analytics.py) | analytics `.ips` 解析 / 去标识化 |
| [`scripts/ingest_analytics.py`](scripts/ingest_analytics.py) | 追加纯文本健康表导出 |

## 那张表的出处

循环节点电压表是第三方逆向出来的，不是苹果文档。苹果公开的只有"1000 次循环剩
80%"以及性能管理与优化充电的行为，没有任何降压阶梯的说法；仓库里所有相关表述都
按这个前提标注。

200 次循环这个阶跃在本机得到了确认：2026-11-09 的 analytics 里，`VacVoltageLimit = 4480 mV`
恰好出现在 `CycleCount = 200`；之后 <!--v:further_zh-->二十四<!--/-->份快照覆盖 <!--v:further_range-->202–229<!--/--> 次循环，读到的都是
4480 mV。见 [`devices/iphone-17/ANALYTICS-EVIDENCE.md`](devices/iphone-17/ANALYTICS-EVIDENCE.zh.md)。

iOS 只保留大约 7–8 天的 analytics，所以从 analytics 够不到 4500 mV 的快照。
`BDC_OBC` 够得到：1,154 个 4500 mV 样本，从 2026-07-05 到 2026-11-06 19:32，
19:42 起为 4480 mV——就是切换本身，压缩在十分钟内。生命周期峰值
`MaximumPackVoltage = 4496 mV` 属于那段 4.50V 时期；现在充电停在
<!--v:soc_end_max-->96<!--/-->% SOC，峰值也不会再被刷新。见
[`docs/bdc-findings.md`](docs/bdc-findings.zh.md)。

## 导入新的 analytics 文件

任何 `.ips` / `.ips.ca.synced` 每日 analytics 文件都可以，一天一份：NDJSON，第一行
是 header，后面是带名字的聚合记录。可以一次导入多份。

```sh
python3 scripts/extract_analytics.py --archive /path/Analytics-A.ips /path/Analytics-B.ips
```

`scripts/update.sh` 做同样的事，之后还会重算预测并跑检查。如果已经配好
[`ish-idevice`](https://github.com/Savues/ish-idevice)，可以用 `scripts/pull_device.sh` 直接从设备读取：
`--list` 列出设备还保留的日期，直接运行则导入归档中缺失的部分。iOS 只在 `/Retired` 里
保留约一周，因此这条路只能补最近几天，补不了历史。

`scripts/daily_pull.sh` 把整条链路串起来：它在 `/var/minis/shared/apple-device-metrics`
维护一份工作副本，依次完成刷新、拉取、导入、校验、推送，没有新数据时只打印 `no new data`。
它需要从一个 shell 里启动（或由拥有 shell 的 agent 启动）。**iOS 上的快捷指令无法触达这个
shell**：Shortcuts 没有能在模拟 Linux 里执行命令的动作。

`scripts/pull_usage.sh` 对按应用报告做同样的事：App Store 的启动与前台遥测，加上两类
microstackshot，一并拷到 `devices/iphone-17/usage/`。同样受设备 7 天限制；那些字段代表
什么、不代表什么，见该目录的 README。

`sync_docs.py` 负责重填文档里带标记的数字（基点、速率、节点日期、快照数、时间线表），
未标记的文字不动，新的发现仍然要手写。

每份文件写到 `devices/iphone-17/analytics/<header-date>.json`，`analytics-timeline.csv`
整体重建，每份快照都会与节点表（4500 / 4480 / 4460 / 4440 / 4390 mV）核对；对不上
会打印 `??`，不会默默通过。同一天重复导入会原地更新。GitHub Actions 每次 push 都跑
`verify.py`、断链检查，以及原始文件 / 标识符扫描。

只导出白名单里的数值字段。原始文件含 deviceId、UUID、运营商 / 国家、incident ID，
永远不进仓库。200 次循环之前的快照尤其有价值。纯文本健康表导出用
`scripts/ingest_analytics.py`。

## 许可

数据与脚本：CC0-1.0。见 [`LICENSE`](LICENSE)。
