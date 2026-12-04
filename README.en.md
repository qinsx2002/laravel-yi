# Laravel Yi

[English](README.en.md) · [简体中文（默认）](README.md)

[Try Yi Notes online](https://qinsx2002.github.io/laravel-yi/demo/yi-notes/): edit, save and export notes directly in your browser. This GitHub Pages demo stores data in your browser; it does not run the native E language backend.

[![Documentation deployment](https://github.com/qinsx2002/laravel-yi/actions/workflows/pages.yml/badge.svg)](https://github.com/qinsx2002/laravel-yi/actions/workflows/pages.yml) · [Online documentation](https://qinsx2002.github.io/laravel-yi/)

Laravel Yi is a small Laravel-style web framework implemented in native Yi (E language). It explores how an older language runtime performs with synchronous networking and SQLite on 32-bit Windows. Version `0.1.0` provides a runnable HTTP request pipeline and a notes API.

## Performance data

### Framework performance ranking

Laravel Yi joins the seven frameworks in Laravel's [official benchmark post](https://laravel.com/blog/laravel-rust-benchmark), sorted by recorded successful throughput. Its native executable was measured returning 1,000 notes at concurrency 8. Matplotlib generates the chart from the [versioned ranking data](tests/data/framework_performance_ranking.json).

![Eight-framework throughput ranking including Laravel Yi](assets/performance/framework-throughput-ranking.png)

| Rank | Framework | Successful RPS | P50 (ms) | P95 (ms) | P99 (ms) | Memory (source units) | Source |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Laravel Rust | 1,774 | 65 | 112 | 137 | 179M | Official |
| 2 | Rocket | 1,623 | 110 | 173 | 213 | 146M | Official |
| 3 | Beego | 1,596 | 275 | 685 | 940 | 159M | Official |
| 4 | Laravel Go | 1,294 | 120 | 220 | 299 | 380M | Official |
| 5 | Rails | 253 | 121 | 264 | 283 | 252M | Official |
| 6 | Django | 183 | 689 | 946 | 987 | 147M | Official |
| 7 | Laravel PHP | 97 | 1,995 | 2,634 | 2,707 | 481M | Official |
| 8 | **Laravel Yi 0.1.0** | **43.62** | **180.82** | **196.64** | **205.10** | **11.41 MiB** | Local |

The official apps used Laravel Cloud Canada Central 1 vCPU / 4 GiB Pro instances, separate MySQL 8.4 Pro databases, and a 2 vCPU / 8 GiB load generator. k6 ramped from 1 to 2,000 RPS over 20 minutes; each result is the best complete error-free 10-second window. Laravel PHP used Laravel 13, Eloquent, Octane + FrankenPHP, and PHP 8.5. Laravel Yi used local Windows + SQLite, with the median of three error-free 2-second windows and peak working-set memory. Ranks sort recorded values; see the [experiment notes](https://qinsx2002.github.io/laravel-yi/experiments.html) for environment and workload differences.

An independent [Hetzner replication](https://github.com/hzeeshan/laravel-rust-bench) reports 562.3 RPS for Laravel Rust, 44.5 for Octane + FrankenPHP, and 31.0 for nginx + PHP-FPM on a 1 vCPU / 961 MiB profile. The Rust-to-Octane ratio is about 12.6×; Rust-to-PHP-FPM is about 18.1×. The app, nginx, and MySQL shared one Linux VPS, so this setup differs from both the official test and Laravel Yi.

### Laravel Yi native Windows measurements

The test ran the 32-bit Windows executable against local SQLite. `GET /api/notes` returned all 1,000 rows. The chart and table report the median of three error-free windows:

![Laravel Yi and independent Hetzner results in separate panels](assets/performance/community-and-native-results.png)

| Concurrency | Median RPS | P50 (ms) | P95 (ms) | P99 (ms) | CPU (% of one core) | Peak working set (MiB) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 29.72 | 27.53 | 50.21 | 57.82 | 72.2% | 11.35 |
| 4 | 41.20 | 95.46 | 107.51 | 115.30 | 97.3% | 11.36 |
| 8 | 43.62 | 180.82 | 196.64 | 205.10 | 99.4% | 11.41 |

![Laravel Yi throughput across data sizes and concurrency](assets/performance/native-throughput.png)

The full experiment contains 54 windows: three data sizes, two routes, three concurrency levels, and three repetitions. Four `/api/version` windows at concurrency 8 recorded Windows client socket error `WinError 10055`, so the overall run is marked as failed. All 27 `/api/notes` windows completed without errors. Raw details are preserved in the [rerun data](tests/data/native-benchmark-2026-12-04/windows-final.json) and the [initial run](tests/data/native-benchmark-2026-12-04/windows-first-run-errors.json).

The community and local panels use independent axes. Both the combined ranking and separate panels retain each source's measurement method; they do not establish speedup ratios across environments.

## Scope

- Native Winsock HTTP server and the Windows system SQLite library.
- Static routes, one trailing route parameter, GET / HEAD, 404 / 405.
- Request parsing, JSON responses, form validation, and middleware.
- Controller → Service → Repository layers with parameterized SQL.
- `serve`, `migrate`, `route:list`, `about`, and `help` commands.
- HTTP regression against the real executable, SQLite data assertions, and process-restart persistence checks.

This is a small Laravel-inspired subset. It does not provide compatibility with PHP/Rust Laravel packages, Eloquent, Blade, authentication, sessions, queues, or an asynchronous server. See the [online docs](https://qinsx2002.github.io/laravel-yi/) and [scope notes](docs/2026-12-04-参考与范围.md).

## Quick start

The target environment is Windows 10/11 with a 32-bit Yi language 5.x console application. Build the source with the Yi IDE and [TextECode 0.2.4](https://github.com/OpenEpl/TextECode/releases/tag/v0.2.4). The executable and runtime libraries are not distributed in this repository; prepare the compiler environment yourself.

In Windows PowerShell:

```powershell
.\artisan.ps1 about
.\artisan.ps1 migrate
.\artisan.ps1 serve --host=127.0.0.1 --port=8000
```

In another terminal:

```powershell
curl.exe http://127.0.0.1:8000/up
curl.exe -X POST http://127.0.0.1:8000/api/notes --data-urlencode "title=First note"
curl.exe http://127.0.0.1:8000/api/notes
```

Install development dependencies and verify the docs with:

```powershell
python -m pip install -r requirements-dev.txt -r requirements-benchmark.txt
python tools/build_docs.py
python tests/check_docs.py
```

On Windows, redraw the figures from the published raw sample:

```powershell
python tools/plot_performance.py `
  --input .\tests\data\native-benchmark-2026-12-04\windows-final.json `
  --reference-data .\tests\data\laravel_rust_public_benchmarks.json `
  --output C:\Temp\laravel-yi-plots
```

## Docs and license

- [Online documentation](https://qinsx2002.github.io/laravel-yi/) covers installation, routing, requests, databases, tests, experiments, and release steps.
- [Experiment notes](docs/manual/2026-12-04-实验结果.md) and [public benchmark data](tests/data/laravel_rust_public_benchmarks.json).
- Chart source: [`tools/plot_performance.py`](tools/plot_performance.py). Raw Windows measurements are under `tests/data/native-benchmark-2026-12-04/`.
- Licensed under the [MIT License](LICENSE). See [third-party notices](THIRD-PARTY-NOTICES.md) and [contribution guide](CONTRIBUTING.md).

Laravel is a trademark of its respective owner. This is an independent project and is not affiliated with or endorsed by Laravel.

## Ecosystem: Yi Notes

[Yi Notes](ecosystem/yi-notes/README.en.md) is a personal Markdown workspace with responsive reading and editing, notebook groups, search, pinning, archives, recoverable trash, revision conflicts and file import/export. One native E language executable serves the interface and SQLite API, with no Node or Python runtime server.

![Yi Notes workspace](ecosystem/yi-notes/docs/assets/workspace.png)

Verified with 25 native regression checks and 41 real-browser checks, including process restart persistence and five viewport sizes. The application targets single-user local use under MIT. [Measured results and request-time chart](ecosystem/yi-notes/docs/2026-12-04-实测结果.md) include actual limitations.
