# 应用用量报告 — 2026-11-27 → 2026-12-03

[English](README.md) · [中文](README.zh.md)

> 本文为英文原文的中文翻译；数值、字段名与结论以[英文版](README.md)为准。

设备在 `/Retired` 里除了每日 analytics 快照，还保留一周的按应用报告。`scripts/pull_usage.sh`
读取它们，并在这里为每个日期写出一份摘要。

## 目录结构

| 路径 | 内容 |
|------|------|
| `YYYY-MM-DD.json` | 当日的启动次数、前台时长与资源报告 |
| `catalog.json` | 已安装应用清单：bundle id、item id、版本、storefront |

## 三类报告

| 报告 | `bug_type` | 携带的信息 |
|------|-----------|-----------|
| `xp_amp_app_usage_dnu-*.ips` | 225 | App Store 遥测：`installs` 与 `launches` 事件，各自带 `bundleId`、`itemId`、版本与 storefront |
| `<app>.cpu_resource-*.ips` | 202 | 单个应用的 CPU 占用 microstackshot |
| `<app>.diskwrites_resource-*.ips` | 145 | 单个应用的磁盘写入 microstackshot |

只有第一类有结构：它的 `launches` 事件带 `foregroundDuration`，即按应用的前台时长。
后两类是带线程栈的纯文本；摘要只保留它们的头部（bundle、版本、采样窗口、incident id）。

## 数字覆盖的范围

- 报告按**连续 12 小时**窗口到达，一个完整日期有两份。`2026-11-29` 只有一份（中午那份缺失），
  `2026-11-30` 以一个 **24.3 小时**的窗口开头，横跨了这个缺口。
- 只有 **App Store** 应用会在这里上报，系统应用与侧载应用不出现。
- 每日 `foregroundSeconds` 在 **5.6** 到 **12.4** 小时之间。无法确定这个数值是否已经把
  重叠运行的应用相加，因此只能当作上限看，不等于亮屏时间。
- 带 `installType: prior` 的 `installs` 意思是“已安装”，不是新装：中午那份每天列出全部
  142 个应用。

## 限制

设备约 **7** 天后清理 `/Retired`，漏掉的一天就永久丢失。配对连接拿不到 Powerlog 数据库，
所以这里没有按应用的耗电数值——只有前台时长。

报告原件不入库：它们带 incident id、beta identifier 与应用容器路径，而仓库只发布白名单
字段。`scripts/pull_usage.sh` 把它们 gzip 压缩后留在本地缓存
`/var/minis/shared/usage-cache`，摘要从那里生成。

## 重新生成

```sh
sh scripts/pull_usage.sh          # pull every date the archive is missing
python3 scripts/usage_digest.py /var/minis/shared/usage-cache devices/iphone-01/usage
```
