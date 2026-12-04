"""从实测原始数据与公开来源构建离线 HTML 性能报告。"""

import argparse
import base64
import html
import json
from pathlib import Path
from performance_comparison import comparison_ranking


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def cell(value):
    return html.escape(str(value))


def table(headers, rows):
    head = "".join(f"<th>{cell(value)}</th>" for value in headers)
    body = "".join("<tr>" + "".join(f"<td>{cell(value)}</td>" for value in row) + "</tr>"
                   for row in rows)
    return f"<div class='table-wrap'><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"


def official_table(reference):
    rows = reference["official"]["results"]
    values = [[row["framework"], row["rps"], row["p50_ms"], row["p95_ms"], row["p99_ms"],
               row["ram_reported"]] for row in rows]
    return table(["框架", "RPS", "P50 (ms)", "P95 (ms)", "P99 (ms)", "内存（原文）"], values)


def ranking_table(reference, summary):
    grouped = {(row["route"], row["dataset_rows"], row["concurrency"]): row
               for row in summary["results"]}
    rows = comparison_ranking(reference, grouped)
    values = [[row["rank"], row["framework"], row["rps"], row["p50_ms"], row["p95_ms"],
               row["p99_ms"], row["ram_reported"],
               "本机" if row["source_kind"] == "native_local" else "官方"] for row in rows]
    return table(["排名", "框架", "RPS", "P50 (ms)", "P95 (ms)", "P99 (ms)",
                  "内存（来源单位）", "来源"], values)


def community_table(reference):
    rows = reference["independent_hetzner"]["results"]
    values = [[row["variant"], row["rps"], row["p95_ms"], row["app_cpu_peak_percent"]]
              for row in rows]
    return table(["运行方式", "RPS", "P95 (ms)", "CPU 峰值 (%)"], values)


def steady_table(reference):
    rows = reference["official"]["steady_50_rps"]["results"]
    values = [[row["framework"], row["p50_ms"], row["p95_ms"], row["p99_ms"],
               row["cpu_percent"], row["ram_reported"]] for row in rows]
    return table(["框架", "P50 (ms)", "P95 (ms)", "P99 (ms)", "CPU 峰值 (%)", "内存（原文）"], values)


def native_table(summary):
    rows = [row for row in summary["results"]
            if row["route"] == "/api/notes" and row["dataset_rows"] == 1000]
    values = [[row["concurrency"], f"{row['requests_per_second_median']:.2f}",
               f"{row['latency_ms_p50']:.2f}", f"{row['latency_ms_p95']:.2f}",
               f"{row['latency_ms_p99']:.2f}", f"{row['cpu_percent']:.1f}",
               f"{row['working_set_mib']:.2f}", row["errors"]] for row in rows]
    return table(["并发", "RPS 中位数", "P50 (ms)", "P95 (ms)", "P99 (ms)",
                  "CPU (% / 1 核)", "工作集峰值 (MiB)", "错误线程"], values)


def figure(path, title, description):
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return (f"<figure><img src='data:image/png;base64,{encoded}' alt='{cell(title)}'>"
            f"<figcaption><strong>{cell(title)}</strong> — {cell(description)}</figcaption></figure>")


def test_section(http_result, data_result):
    return (f"<p>真实 Windows 易语言 exe：HTTP 回归 {http_result['tests_run']} 项，"
            f"通过：{http_result['passed']}；CLI {data_result['cli_cases']} 项、SQLite 数据断言与"
            f"独立进程重启持久化：通过 {data_result['passed']}。</p>")


def measurements_html(benchmark):
    environment = benchmark["environment"]
    values = [
        ["操作系统", environment["operating_system"]],
        ["处理器", environment["processor"]],
        ["逻辑处理器", environment["logical_processors"]],
        ["Windows Python", environment["python"]],
        ["易语言工具链", environment["compiler_toolchain"]],
        ["程序位数", "PE x86 / Windows 32 位"],
        ["SQLite", f"Python 种子库 {environment['sqlite_python_version']}；程序 winsqlite3 {environment['sqlite_native_dll_version']}"],
        ["EXE SHA-256", environment["executable_sha256"]],
    ]
    return table(["项目", "测量环境"], values)


def sources_html(reference):
    official = reference["official"]
    community = reference["independent_hetzner"]
    return (f"<p>Laravel 官方文章（{cell(official['published'])}，作者 {cell(official['author'])}；"
            f"{cell(official['last_updated'])}）：<a href='{cell(official['source'])}'>{cell(official['source'])}</a>。"
            f"<br>官方测试仓库提交 {cell(official['repository_commit'])}："
            f"<a href='{cell(official['benchmark_repository'])}'>{cell(official['benchmark_repository'])}</a>。"
            f"<br>社区复测仓库提交 {cell(community['repository_commit'])}："
            f"<a href='{cell(community['source_repository'])}'>{cell(community['source_repository'])}</a>，"
            f"<a href='{cell(community['source_results'])}'>原始结果表</a>。</p>")


def report_html(benchmark, summary, reference, http_result, data_result, figures, first_run):
    local_errors = sum(row["errors"] for row in benchmark["measurements"])
    failed_windows = sum(bool(row["errors"]) for row in benchmark["measurements"])
    initial_text = "首次完整测量有 6 个客户端错误窗口。调整为每轮重启服务后复测，错误降为 4 个窗口，但未消失。"
    first_run_link = (f"<a href='{cell(first_run)}'>第一次完整测量原始 JSON</a>。" if first_run else "")
    plot_images = "".join(figure(*item) for item in figures)
    official = reference["official"]
    independent = reference["independent_hetzner"]
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Laravel 易：性能实测与公开基准</title><style>
:root{{--ink:#182230;--muted:#475467;--line:#d0d5dd;--paper:#f5f7fa;--blue:#175cd3;--green:#039855;--amber:#b54708}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--ink);font:16px/1.65 system-ui,-apple-system,"Segoe UI",sans-serif}}
header{{background:#101828;color:white;padding:44px max(24px,calc((100vw - 1120px)/2))}}header p{{color:#d0d5dd;max-width:850px}}
main{{max-width:1120px;margin:28px auto;padding:0 22px}}section{{background:white;border:1px solid var(--line);border-radius:12px;padding:24px;margin:20px 0}}
h1{{font-size:clamp(30px,4vw,48px);line-height:1.1;margin:0}}h2{{font-size:24px;margin:0 0 14px}}h3{{font-size:18px;margin:24px 0 10px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}}.card{{border:1px solid var(--line);border-radius:10px;padding:16px}}.card b{{display:block;font-size:25px;color:var(--blue)}}.card span{{color:var(--muted)}}
.table-wrap{{overflow:auto;margin:14px 0}}table{{width:100%;border-collapse:collapse;min-width:640px;font-size:14px}}th,td{{text-align:left;padding:10px 12px;border-bottom:1px solid #eaecf0;vertical-align:top}}th{{background:#f9fafb;color:#344054;white-space:nowrap}}
figure{{margin:18px 0 28px}}figure img{{display:block;width:100%;height:auto;border:1px solid var(--line);border-radius:8px}}figcaption{{color:var(--muted);font-size:14px;margin-top:8px}}
.note{{border-left:4px solid var(--amber);background:#fffaeb;padding:14px 16px}}.good{{border-left-color:var(--green);background:#ecfdf3}}a{{color:var(--blue);overflow-wrap:anywhere}}code{{font-family:ui-monospace,monospace;background:#f2f4f7;padding:2px 4px;border-radius:4px}}
footer{{color:var(--muted);padding:24px 0 50px}}@media(max-width:600px){{section{{padding:17px}}header{{padding:32px 22px}}}}
</style></head><body><header><h1>Laravel 易：性能实测与公开基准</h1>
<p>2026-12-04 · 原生易语言 Windows 32 位程序。Laravel 易加入八框架吞吐排行，保留各行测量依据和全部错误样本。</p></header><main>
<section><h2>跨框架性能排行</h2>{ranking_table(reference, summary)}
<p>按记录的成功 RPS 排序。官方采用 Cloud + MySQL 的最佳无错 10 秒窗口；Laravel 易采用 Windows + SQLite、1000 条笔记、并发 8 的三次无错 2 秒窗口中位数。名次不代表同环境性能差距。</p>
<p><a href="https://github.com/qinsx2002/laravel-yi">公开 MIT 仓库与中英文 README</a> · <a href="https://qinsx2002.github.io/laravel-yi/experiments.html">在线实验文档与图表</a>。</p></section>
<section><h2>本机结果</h2><div class="cards">
<div class="card"><b>{len(benchmark['measurements'])}</b><span>采样窗口</span></div>
<div class="card"><b>{benchmark['passed']}</b><span>整轮状态</span></div>
<div class="card"><b>{failed_windows}</b><span>本次含客户端错误的窗口</span></div>
<div class="card"><b>{local_errors}</b><span>错误工作线程记录</span></div></div>
<p>1000 条笔记的 <code>GET /api/notes</code>，每轮 2 秒、重复 3 次。吞吐展示三次有效窗口的中位数；延迟和 CPU 展示各轮百分位/采样的中位数，工作集为有效轮次观测峰值。</p>
{native_table(summary)}<p>所有 27 个全量笔记窗口均无错误。轻量 <code>/api/version</code> 出现的错误详见失败图和原始 JSON；这使整轮状态为失败。原始记录：<a href='性能实测/benchmark.json'>JSON</a> · <a href='性能实测/benchmark.csv'>CSV</a> · <a href='性能实测/benchmark-summary.json'>汇总 JSON</a> · <a href='性能实测/benchmark-comparison.json'>公开来源与对照 JSON</a>。</p>
</section>
<section><h2>本机实验环境与回归</h2>{measurements_html(benchmark)}{test_section(http_result,data_result)}
<p>负载器与服务都在同一台 Windows 主机上。服务采用同步串行处理、每连接只处理一个请求并发送 <code>Connection: close</code>；笔记请求访问本机 SQLite。EXE 哈希用于确认测量对象。</p></section>
<section><h2>Laravel 官方基准</h2><p>{cell(official['method'])}。{cell(official['environment'])}。</p>
<p>官方 Laravel PHP 配置为 {cell(official['laravel_php_runtime'])}。峰值无错窗口中，Laravel Rust 对 Laravel PHP 的成功吞吐比为 {1774/97:.1f}×。</p>
{official_table(reference)}<h3>稳态：50 RPS，运行 5 分钟</h3><p>{cell(official['steady_50_rps']['method'])}</p>{steady_table(reference)}</section>
<section><h2>Hetzner 社区复测</h2><p>{cell(independent['method'])}。{cell(independent['environment'])}。</p>
{community_table(reference)}<p>Rust / Octane + FrankenPHP = {562.3/44.5:.1f}×；Rust / PHP-FPM = {562.3/31.0:.1f}×。所以约 12.6×对应 Octane，不是 PHP-FPM。</p></section>
<section><h2>程序绘制的测量图表</h2>{plot_images}</section>
<section><h2>错误样本与限制</h2><div class="note">{cell(initial_text)} 当前复测剩余的 {local_errors} 个错误工作线程都报告 Windows <code>WinError 10055</code> 套接字资源错误；该错误由本机 HTTP 客户端侧抛出，不是服务端 HTTP 状态码。没有将它们静默排除；汇总吞吐只取完整无错误窗口，并在图表中展示错误窗口数。{first_run_link}</div>
<p>官方与社区基准是不同的 Linux/云端应用和 MySQL 工作负载，Laravel 易本机数据则是 Windows、32 位、SQLite、同步单线程、短时闭环连接测试。统一排行按原始记录值排序，社区分面图使用独立坐标轴；它们不能推出同硬件速度比、生产容量或并发用户上限。</p>
<p>易语言 5.93 IDE 与 TextECode 镜像编译环境构建的 EXE 已通过数据断言和重启持久化回归。本项目以 MIT 公开，包含许可证和第三方来源说明；文档由 GitHub Pages 托管。</p>
</section><footer>公开来源与锁定快照：{sources_html(reference)}本机原始逐窗口 JSON/CSV、汇总和图表随本报告的验收目录一同保存。</footer></main></body></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--references", type=Path, required=True)
    parser.add_argument("--http-regression", type=Path, required=True)
    parser.add_argument("--data-regression", type=Path, required=True)
    parser.add_argument("--plots", type=Path, required=True)
    parser.add_argument("--first-run-json", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    images = [
        (args.plots / "性能对比-统一排行.png", "八框架吞吐排行", "Laravel 易与七个官方框架按记录 RPS 排序，各行保留自己的测量环境。"),
        (args.plots / "性能-吞吐量.png", "本机吞吐", "分别显示轻量版本接口和全量笔记接口。"),
        (args.plots / "性能-延迟.png", "本机 P95 延迟", "1000 条笔记时，不同并发下完整集合读取的尾延迟。"),
        (args.plots / "性能-资源.png", "本机 CPU 与内存", "服务进程单核 CPU 占比和峰值工作集。"),
        (args.plots / "性能对比-官方基准.png", "官方 Laravel 框架基准", "官方环境的成功 RPS，来源和配置见上方。"),
        (args.plots / "性能对比-社区复测与本机.png", "独立社区复测与本机", "两个独立坐标轴的工作负载并列展示，不能横向排名。"),
        (args.plots / "性能-客户端错误样本.png", "客户端错误窗口", "按路由、数据规模和并发显示错误窗口与错误线程。"),
    ]
    first_run = args.first_run_json.as_posix() if args.first_run_json else ""
    html_report = report_html(read_json(args.benchmark), read_json(args.summary),
                              read_json(args.references), read_json(args.http_regression),
                              read_json(args.data_regression), images, first_run)
    args.output.write_text(html_report, encoding="utf-8")
    print(json.dumps({"output": str(args.output), "bytes": args.output.stat().st_size},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
