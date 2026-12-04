# 新增一台设备

[English](adding-a-device.md) · [中文](adding-a-device.zh.md)

> 本文为英文原文的中文翻译；数值、字段名与结论以[英文版](adding-a-device.md)为准。

同一个问题背后其实是两件完全不同的事。**参考快照**只是从一份 `.ips` 里取几个字段；
**纵向设备**则要复制整套流水线——每日 analytics、BDC、充电日记、自己的预测和自己的图表。
先选层级再写代码，因为只有第二种需要重构。

## 第 1 层 —— 参考快照（约 30 分钟）

`reference-01`、`reference-02`、`reference-03` 就是这么存的。不改任何脚本，三个文件加两行表。

1. 建 `devices/<id>/`，放：

   | 文件 | 内容 |
   |------|------|
   | `README.md` / `README.zh.md` | 设备是什么、快照说明了什么、用来干什么 |
   | `reference.json` | 只放白名单字段，形状与现有的一致 |

2. 在 `README.md` 与 `README.zh.md` 的设备表各加一行。两边的数字必须一致，否则
   `check_i18n.py` 会失败。

3. 把该设备加进 `forecast.py` 的 `not_used` 列表，让预测继续声明它没有拟合哪些设备。

4. 在 `verify.py` 里加断言：铭牌算式、同循环对比、以及它确实不在 `not_used` 的反向列表里。
   `reference-03` 就是范本——10 条断言，全是数值。

不碰 `devices/iphone-17/`，也不改任何标记。只有一份 dump 的手机，走这一层。

## 第 2 层 —— 纵向设备（2 到 4 天）

有独立日更、BDC 归档和预测的设备。仓库有五个地方写死了单设备，每一处都要改成按设备取值。

| 阻塞点 | 位置 | 它假设了什么 |
|---------|-------|-----------------|
| 设备根目录 | `scripts/params.py` 的 `DEV` | 写死一个 `devices/iphone-17` |
| 预测作用域 | `scripts/forecast.py` | 只写 `iphone-17` 的文案、固定输出文件名、从 `params` 导入的 `base`/`rates` 全局量 |
| 标记命名空间 | `scripts/sync_docs.py` 的 `values()` | 每个 `<!--v:key-->` 都是全局的，第二台设备无法拥有自己的 `base_cycle` |
| 校验 | `scripts/verify.py` | 19 处写死的 `devices/iphone-17` 路径，加上设备专属断言 |
| 站点 | `scripts/build_site.py`、`site/app.js` | 固定一份 `DATA` 列表，以及全局的 `D.tl` / `D.bdc` |

**状态（2026-12-04）。** 注册表、`derive(device)`、按设备的标记命名空间
（`<!--v:<device>:<key>-->`）以及站点的设备区块均已就位，当前两台设备是
`iphone-17` 与 `ipad-mini-a17pro`。刻意保持单设备的只有两处：预测（已停用的拟合模型）
和叙述性页面（需要人来写）。

### 可行的结构

```
devices/<id>/
  device.json          nameplate, flash date, charging regime
  analytics/*.json     one whitelisted extraction per date
  analytics-timeline.csv
  health-samples.csv   optional, only if a health export exists
  charging-sessions.csv optional, only if there is a diary
  bdc/*.csv            bdc-daily, sbc-hourly, charging-sessions, vac-voltage-limit
```

然后：

1. **注册表。** 加 `params.DEVICES = {"iphone-17": {...}, "<id>": {...}}`，把 `derive()`
   改成 `derive(device_id)`。`forecast.py` 里所有全局量（`BASE_CYCLE`、`RATED`、
   `CYCLES_PER_DAY` 等）都变成参数。这是纯机械改动，风险最低。
2. **输出。** `forecast.py --device <id>` 写 `docs/<id>-forecast.{json,csv,svg}`。散文文档
   `docs/<id>-forecast.md` 无法自动生成——里面是手写的发现——所以需要一份带标记数字和
   设备专属开头的模板。
3. **标记。** 加命名空间：`<!--v:<id>:base_cycle-->`。`sync_docs.py` 随后按设备各建一份
   取值表，用各自的值重写各自的文档。跳过这步，第二台设备会在全部 17 份文档里
   静默覆盖第一台的数字。
4. **校验。** `verify.py` 增加对 `DEVICES` 的循环；设备专属断言（铭牌、断崖、参考设备对比）
   改写成以设备为参数的函数。单设备那套检查保留为 `iphone-17` 的实例。
5. **站点。** 加设备选择器；`D.tl`、`D.bdc`、`D.ss` 变成 `D[device].tl` 之类；
   `build_site.py` 复制 `data/<id>/…`。叙述性的“数据显示了什么”属于 `iphone-17` 的散文，
   应当挂在那台设备上，而不是复制一份。

### 不需要改的

- `extract_analytics.py`、`bdc_digest.py`、`derive_charging_sessions.py` 本来就是输入输出驱动，
  只差一个路径参数，不用重写。
- CI 任务没有遍历设备，只要 `verify.py` 覆盖到新设备就照常工作。
- 隐私规则不变：只发布白名单字段，原始 `.ips`、原始 `BatteryBDC` CSV 与原始日记都留在仓库外。
  `verify.py` 已经断言没有任何原始报告进入 `devices/`，工作流也会 grep 标识类字段。

## 第 1.5 层 —— 值得考虑的折中

如果第二台设备要跟踪，但不需要独立的预测，就改成这样：

1. 第 1 层，把叙述和快照做完。
2. 只再加 `devices/<id>/bdc/bdc-daily.csv`。`scripts/pull_bdc.sh` 支持
   `--out`、`--pairing`、`--host`、`--port`，同一个脚本既能刷回环连接上的手机，
   也能刷局域网上的平板。
3. 在 `scripts/build_site.py` 的清单里加一项；历史图已经会按设备各画一条线，
   并各自除以自己 `device.json` 里的设计容量。`scripts/forecast.py` 会遍历同样的两个设备
   目录来画 README 那张图，所以两张图会一起收录新设备。`ipad-mini-a17pro` 就是现成的例子。
4. 完全跳过 `params.py`、`forecast.py`、`sync_docs.py` 与标记命名空间。

这样就能并排看到实测曲线——比较两台手机时，这才是真正有意思的部分——而不必维护第二套预测文档。

## 决策表

| 手上有什么 | 层级 | 成本 |
|----------|------|------|
| 一份 `.ips` dump，没有历史 | 1 | 30 分钟 |
| 有 BDC 归档但没有日更 | 1.5 | 半天 |
| 有每日 analytics、BDC、日记，且需要预测 | 2 | 2 到 4 天 |

第 2 层最贵的不是代码，是散文：每台设备的发现文档都得手写，因为 `sync_docs.py` 只会
重填已经存在的数字。
