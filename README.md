# Laravel 易

[简体中文（默认）](README.md) · [English](README.en.md)

[在线体验易笺 Yi Notes](https://qinsx2002.github.io/laravel-yi/demo/yi-notes/)：打开即可编辑、保存和导出笔记。演示数据仅保存在当前浏览器，不运行易语言后端。

[![文档站部署](https://github.com/qinsx2002/laravel-yi/actions/workflows/pages.yml/badge.svg)](https://github.com/qinsx2002/laravel-yi/actions/workflows/pages.yml) · [在线文档](https://qinsx2002.github.io/laravel-yi/)

Laravel 易是用原生易语言编写的 Laravel 风格最小 Web 框架，用于探寻旧时代易语言、Windows 32 位同步网络与 SQLite 条件下的框架表现。当前版本为 `0.1.0`，提供一条可实际运行的 HTTP 请求链路和笔记 API。

## 性能数据

### 跨框架性能排行

Laravel 易与 Laravel 官方 [基准博文](https://laravel.com/blog/laravel-rust-benchmark)中的七个框架一起按成功吞吐排序。Laravel 易采用原生 EXE 读取 1000 条笔记、并发 8 的实测成绩；图表由 Matplotlib 从[版本化排行数据](tests/data/framework_performance_ranking.json)生成。

![八个框架成功吞吐排行，包含 Laravel 易](assets/performance/framework-throughput-ranking.png)

| 排名 | 框架 | 成功吞吐 (RPS) | P50 (ms) | P95 (ms) | P99 (ms) | 内存（来源单位） | 数据来源 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Laravel Rust | 1,774 | 65 | 112 | 137 | 179M | 官方 |
| 2 | Rocket | 1,623 | 110 | 173 | 213 | 146M | 官方 |
| 3 | Beego | 1,596 | 275 | 685 | 940 | 159M | 官方 |
| 4 | Laravel Go | 1,294 | 120 | 220 | 299 | 380M | 官方 |
| 5 | Rails | 253 | 121 | 264 | 283 | 252M | 官方 |
| 6 | Django | 183 | 689 | 946 | 987 | 147M | 官方 |
| 7 | Laravel PHP | 97 | 1,995 | 2,634 | 2,707 | 481M | 官方 |
| 8 | **Laravel 易 0.1.0** | **43.62** | **180.82** | **196.64** | **205.10** | **11.41 MiB** | 本机 |

官方应用使用 Laravel Cloud Canada Central 的 1 vCPU / 4 GiB Pro、独立 MySQL 8.4 Pro，压测器为 2 vCPU / 8 GiB；k6 在 20 分钟内从 1 加压到 2,000 RPS，取最佳完整无错 10 秒窗口。Laravel PHP 使用 Laravel 13、Eloquent、Octane + FrankenPHP、PHP 8.5。Laravel 易使用本机 Windows + SQLite，取三次无错 2 秒窗口的中位数，内存为峰值工作集；上表按记录值展示名次，环境与工作负载差异详见[实验文档](https://qinsx2002.github.io/laravel-yi/experiments.html)。

社区 [Hetzner 独立复测](https://github.com/hzeeshan/laravel-rust-bench)的 1 vCPU / 961 MiB 场景报告 Laravel Rust 562.3 RPS、Octane + FrankenPHP 44.5 RPS、nginx + PHP-FPM 31.0 RPS。Rust 对 Octane 约 12.6 倍，对 PHP-FPM 约 18.1 倍。该测试把应用、nginx 和 MySQL 放在同一台 Linux VPS，环境与官方测试及本项目均不同。

### Laravel 易 本机实测

Windows 10、32 位易语言独立程序、本机 SQLite，`GET /api/notes` 全量读取 1000 条记录。下图和表格使用三次无错误窗口的中位数：

![Laravel 易、Hetzner 社区复测分面展示](assets/performance/community-and-native-results.png)

| 并发 | 吞吐中位数 (RPS) | P50 (ms) | P95 (ms) | P99 (ms) | 单核 CPU | 工作集峰值 (MiB) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 29.72 | 27.53 | 50.21 | 57.82 | 72.2% | 11.35 |
| 4 | 41.20 | 95.46 | 107.51 | 115.30 | 97.3% | 11.36 |
| 8 | 43.62 | 180.82 | 196.64 | 205.10 | 99.4% | 11.41 |

![Laravel 易 不同数据量与并发的本机吞吐](assets/performance/native-throughput.png)

完整实验覆盖 54 个窗口：3 种数据量、2 个路由、3 档并发、每项 3 次。其中 4 个 `/api/version` 并发 8 窗口出现 Windows 客户端 `WinError 10055` 套接字资源错误；因此整轮如实标为未通过。`/api/notes` 的 27 个窗口均无错误，错误原文和全部样本保存在[复测原始数据](tests/data/native-benchmark-2026-12-04/windows-final.json)；[首次测量数据](tests/data/native-benchmark-2026-12-04/windows-first-run-errors.json)也一并保留。

社区与本机分面图采用各自坐标轴；统一排行和分面图均保留各自测量口径，不据此计算跨环境加速倍数。

## 首个生态应用：易笺 Yi Notes

[易笺源码与双语 README](ecosystem/yi-notes/README.md) · [在线使用手册](https://qinsx2002.github.io/laravel-yi/yi-notes.html)

个人 Markdown 知识工作台：三栏界面、分组搜索、编辑预览、置顶归档、回收站、版本冲突、导入导出。一个原生易语言 EXE 直接提供网页与 SQLite API；运行时不需要 Node、Python 或云服务。

![易笺工作台](ecosystem/yi-notes/docs/assets/workspace.png)

已完成 25 项原生回归和 41 项真实浏览器检查，含进程重启持久化及五档屏宽；[实测与请求耗时图表](ecosystem/yi-notes/docs/2026-12-04-实测结果.md)完整记录性能与限制。默认单人本机运行，MIT 开源。

## 功能范围

- 原生 Winsock HTTP 服务和 Windows 系统 SQLite。
- 静态路由、末段参数、GET / HEAD、404 / 405。
- 请求解析、JSON 响应、表单验证和中间件。
- Controller → Service → Repository 分层及参数化 SQL。
- `serve`、`migrate`、`route:list`、`about`、`help` 命令。
- 真实易语言 EXE HTTP 回归、SQLite 数据断言及进程重启持久化检查。

本项目是 Laravel 风格最小子集，不提供 PHP/Rust Laravel 包兼容、Eloquent、Blade、登录、Session、队列或异步服务。详细功能与限制见[在线文档](https://qinsx2002.github.io/laravel-yi/)及 [`docs/2026-12-04-参考与范围.md`](docs/2026-12-04-参考与范围.md)。

## 快速开始

目标环境是 Windows 10/11 和易语言 5.x 32 位控制台程序。源码使用易语言 IDE 与 [TextECode 0.2.4](https://github.com/OpenEpl/TextECode/releases/tag/v0.2.4) 构建。构建产物和运行库不随仓库分发，需自行准备编译环境。

在 Windows PowerShell 中：

```powershell
.\artisan.ps1 about
.\artisan.ps1 migrate
.\artisan.ps1 serve --host=127.0.0.1 --port=8000
```

另开终端访问：

```powershell
curl.exe http://127.0.0.1:8000/up
curl.exe -X POST http://127.0.0.1:8000/api/notes --data-urlencode "title=第一条笔记"
curl.exe http://127.0.0.1:8000/api/notes
```

开发检查依赖：

```powershell
python -m pip install -r requirements-dev.txt -r requirements-benchmark.txt
python tools/build_docs.py
python tests/check_docs.py
```

在 Windows 上从已发布的原始样本重画图表：

```powershell
python tools/plot_performance.py `
  --input .\tests\data\native-benchmark-2026-12-04\windows-final.json `
  --reference-data .\tests\data\laravel_rust_public_benchmarks.json `
  --output C:\Temp\laravel-yi-plots
```

## 文档与开源

- [在线文档站](https://qinsx2002.github.io/laravel-yi/)：安装、路由、请求、数据库、测试、实验和发布说明。
- [中文实验结果手册](docs/manual/2026-12-04-实验结果.md)与[公开数据快照](tests/data/laravel_rust_public_benchmarks.json)。
- 图表生成源码：[性能绘图脚本](tools/plot_performance.py)；原始 Windows 测量数据位于 `tests/data/native-benchmark-2026-12-04/`。
- 项目使用 [MIT License](LICENSE)。第三方来源见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)，贡献方式见 [CONTRIBUTING.md](CONTRIBUTING.md)。

Laravel 是其权利人的商标。本项目独立开发，与 Laravel 官方没有隶属或背书关系。
