"""从 benchmark.json 生成可复现的性能图表 PNG 与 SVG。"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from performance_comparison import COMPARISON_NOTE, comparison_ranking

COLORS = ("#B42318", "#175CD3", "#039855", "#7A5AF8", "#DC6803")


def configure_font(font_path):
    if font_path:
        font_manager.fontManager.addfont(font_path)
        family = font_manager.FontProperties(fname=font_path).get_name()
        plt.rcParams["font.family"] = family
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.facecolor"] = "#F7F8FA"
    plt.rcParams["axes.facecolor"] = "white"
    plt.rcParams["axes.edgecolor"] = "#D0D5DD"
    plt.rcParams["grid.color"] = "#EAECF0"
    plt.rcParams["text.color"] = "#344054"
    plt.rcParams["axes.labelcolor"] = "#344054"
    plt.rcParams["xtick.color"] = "#475467"
    plt.rcParams["ytick.color"] = "#475467"


def grouped_measurements(data):
    groups = defaultdict(list)
    for sample in data["measurements"]:
        groups[(sample["route"], sample["dataset_rows"], sample["concurrency"])].append(sample)
    summary = {}
    for key, samples in groups.items():
        good = [sample for sample in samples if not sample["errors"]]
        summary[key] = {
            "requests_per_second": sum(sample["requests"] for sample in good)
            / sum(sample["measurement_seconds"] for sample in good) if good else None,
            "requests_per_second_median": median([sample["requests_per_second"] for sample in good]),
            "latency_ms_p50": median([sample["latency_ms_p50"] for sample in good]),
            "latency_ms_p95": median([sample["latency_ms_p95"] for sample in good]),
            "latency_ms_p99": median([sample["latency_ms_p99"] for sample in good]),
            "cpu_percent": median([sample["server_cpu_one_core_percent"] for sample in good]),
            "working_set_mib": max(sample["peak_working_set_bytes"] for sample in good) / 1024**2 if good else None,
            "errors": sum(sample["errors"] for sample in samples),
            "error_details": [detail for sample in samples for detail in sample.get("error_details", [])],
            "samples": len(samples),
        }
    return summary


def median(values):
    values = sorted(value for value in values if value is not None)
    if not values:
        return None
    middle = len(values) // 2
    return values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) / 2


def finish_figure(figure, path, use_tight_layout=True):
    if use_tight_layout:
        figure.tight_layout(pad=2)
    figure.savefig(path.with_suffix(".png"), dpi=170, bbox_inches="tight")
    figure.savefig(path.with_suffix(".svg"), bbox_inches="tight")
    plt.close(figure)


def plot_throughput(summary, dataset_sizes, concurrency, output):
    figure, axes = plt.subplots(1, 2, figsize=(13, 5.7))
    control = [summary.get(("/api/version", 0, level), {}) for level in concurrency]
    axes[0].plot(concurrency, [row.get("requests_per_second_median") for row in control],
                 marker="o", color=COLORS[0], linewidth=2.6, label="/api/version")
    axes[0].set_title("轻量响应：并发与吞吐")
    axes[0].set_xlabel("并发请求工作线程")
    axes[0].set_ylabel("成功响应 / 秒（三次中位数）")
    axes[0].set_xticks(concurrency)
    axes[0].grid(axis="y", alpha=.7)
    axes[0].legend(frameon=False)
    for index, row_count in enumerate(dataset_sizes):
        rows = [summary.get(("/api/notes", row_count, level), {}) for level in concurrency]
        axes[1].plot(concurrency, [row.get("requests_per_second_median") for row in rows],
                     marker="o", linewidth=2.4, color=COLORS[index % len(COLORS)],
                     label=f"notes 表记录数：{row_count}")
    axes[1].set_title("全量笔记接口：并发与吞吐")
    axes[1].set_xlabel("并发请求工作线程")
    axes[1].set_ylabel("成功响应 / 秒（三次中位数）")
    axes[1].set_xticks(concurrency)
    axes[1].grid(axis="y", alpha=.7)
    axes[1].legend(frameon=False)
    finish_figure(figure, output / "性能-吞吐量")


def plot_latency(summary, dataset_sizes, concurrency, output):
    figure, axes = plt.subplots(figsize=(8.8, 5.8))
    for index, level in enumerate(concurrency):
        rows = [summary.get(("/api/notes", count, level), {}) for count in dataset_sizes]
        axes.plot(dataset_sizes, [row.get("latency_ms_p95") for row in rows],
                  marker="o", linewidth=2.6, color=COLORS[index % len(COLORS)],
                  label=f"并发 {level}")
        for count, row in zip(dataset_sizes, rows):
            if row.get("errors"):
                axes.scatter([count], [row.get("latency_ms_p95") or 0], marker="x", s=90,
                             linewidth=2.5, color="#D92D20", zorder=4)
    axes.set_title("读取完整笔记集合：数据量与 P95 延迟")
    axes.set_xlabel("SQLite notes 表记录数")
    axes.set_ylabel("P95 延迟（毫秒；含客户端传输读取）")
    axes.set_xticks(dataset_sizes)
    axes.grid(axis="y", alpha=.7)
    axes.legend(frameon=False)
    finish_figure(figure, output / "性能-延迟")


def plot_resources(summary, dataset_sizes, concurrency, output):
    figure, axes = plt.subplots(1, 2, figsize=(13, 5.7))
    for index, level in enumerate(concurrency):
        rows = [summary.get(("/api/notes", count, level), {}) for count in dataset_sizes]
        axes[0].plot(dataset_sizes, [row.get("cpu_percent") for row in rows],
                     marker="o", linewidth=2.4, color=COLORS[index % len(COLORS)], label=f"并发 {level}")
        axes[1].plot(dataset_sizes, [row.get("working_set_mib") for row in rows],
                     marker="o", linewidth=2.4, color=COLORS[index % len(COLORS)], label=f"并发 {level}")
    axes[0].set_title("服务进程 CPU")
    axes[0].set_ylabel("单逻辑处理器占用（%）")
    axes[1].set_title("服务进程工作集峰值")
    axes[1].set_ylabel("峰值工作集（MiB）")
    for axis in axes:
        axis.set_xlabel("SQLite notes 表记录数")
        axis.set_xticks(dataset_sizes)
        axis.grid(axis="y", alpha=.7)
        axis.legend(frameon=False)
    finish_figure(figure, output / "性能-资源")


def plot_official_reference(reference, output):
    results = reference["official"]["results"]
    labels = [row["framework"] for row in results]
    values = [row["rps"] for row in results]
    colors = ["#175CD3" if row["framework"] == "Laravel Rust"
              else "#DC6803" if row["framework"] == "Laravel PHP"
              else "#98A2B3" for row in results]
    figure, axis = plt.subplots(figsize=(10, 6.1))
    bars = axis.barh(labels, values, color=colors, height=.66)
    axis.invert_yaxis()
    axis.set_xlim(0, max(values) * 1.18)
    axis.set_title("Laravel 官方跨框架基准：无 HTTP 错误的峰值窗口")
    axis.set_xlabel("成功请求 / 秒（RPS）")
    axis.grid(axis="x", alpha=.7)
    axis.set_axisbelow(True)
    axis.bar_label(bars, labels=[f"{value:,}" for value in values], padding=5, fontsize=9)
    figure.text(.1, .02,
                "k6：1→2,000 RPS / 20 分钟；选 10 秒完整无错窗口；应用 1 vCPU / 4 GiB。"
                "Laravel PHP 使用 Octane + FrankenPHP。来源：Laravel 官方博文与基准仓库。",
                fontsize=8.5, color="#475467", wrap=True)
    finish_figure(figure, output / "性能对比-官方基准")


def plot_framework_ranking(ranking, output):
    labels = [f"{row['rank']}. {row['framework']}" for row in ranking]
    values = [row["rps"] for row in ranking]
    colors = ["#039855" if row["source_kind"] == "native_local" else "#175CD3"
              if row["framework"] == "Laravel Rust" else "#DC6803"
              if row["framework"] == "Laravel PHP" else "#98A2B3" for row in ranking]
    figure, axis = plt.subplots(figsize=(10.6, 6.9))
    bars = axis.barh(labels, values, color=colors, height=.66)
    axis.invert_yaxis()
    axis.set_xlim(0, max(values) * 1.18)
    axis.set_title("跨框架吞吐排行 · Laravel 易 0.1.0 加入", pad=16)
    axis.set_xlabel("成功请求 / 秒（RPS）")
    axis.grid(axis="x", alpha=.7)
    axis.set_axisbelow(True)
    axis.bar_label(bars, labels=[f"{value:,.2f}".rstrip("0").rstrip(".")
                                if isinstance(value, float) else f"{value:,}"
                                for value in values], padding=5, fontsize=10)
    figure.text(.04, .085, "灰 / 蓝 / 橙：Laravel 官方 Cloud + MySQL，最佳无错 10 秒窗口。",
                fontsize=9, color="#475467")
    figure.text(.04, .055, "绿色：Laravel 易 本机 Windows + SQLite，1000 条笔记、并发 8，三次中位数。",
                fontsize=9, color="#039855")
    figure.text(.04, .025, COMPARISON_NOTE, fontsize=9, color="#475467")
    figure.tight_layout(pad=2, rect=(0, .11, 1, 1))
    finish_figure(figure, output / "性能对比-统一排行", use_tight_layout=False)


def plot_independent_and_native(reference, summary, output):
    community = reference["independent_hetzner"]["results"]
    native = [summary.get(("/api/notes", 1000, level), {}) for level in (1, 4, 8)]
    figure, axes = plt.subplots(1, 2, figsize=(13, 6), gridspec_kw={"width_ratios": [1.2, 1]})
    community_labels = [row["variant"] for row in community]
    community_values = [row["rps"] for row in community]
    community_bars = axes[0].barh(community_labels, community_values,
                                  color=("#175CD3", "#7A5AF8", "#DC6803"), height=.62)
    axes[0].invert_yaxis()
    axes[0].set_xlim(0, 640)
    axes[0].set_title("Hetzner 社区复测 · 1 vCPU / 961 MiB")
    axes[0].set_xlabel("RPS · 官方应用与 k6 负载；中位数 3 轮")
    axes[0].grid(axis="x", alpha=.7)
    axes[0].set_axisbelow(True)
    axes[0].bar_label(community_bars, labels=[f"{value:g}" for value in community_values], padding=4)

    native_labels = [f"并发 {level}" for level in (1, 4, 8)]
    native_values = [row.get("requests_per_second_median") or 0 for row in native]
    native_bars = axes[1].barh(native_labels, native_values,
                               color=("#039855", "#039855", "#039855"), height=.62)
    axes[1].invert_yaxis()
    axes[1].set_xlim(0, max(native_values + [1]) * 1.35)
    axes[1].set_title("Laravel 易 本机 · 1000 条笔记")
    axes[1].set_xlabel("RPS · GET /api/notes 全量读取")
    axes[1].grid(axis="x", alpha=.7)
    axes[1].set_axisbelow(True)
    axes[1].bar_label(native_bars,
                      labels=[f"{value:.1f} · 错误 {row.get('errors', 0)}"
                              for value, row in zip(native_values, native)], padding=4, fontsize=9)
    figure.suptitle("不同环境与工作负载的结果并列展示；两侧数据不可直接比较", y=.98, fontsize=14)
    figure.text(.08, .02,
                "社区结果含 nginx 与 MySQL，同机运行并使用 Linux；本机结果为 Windows 32 位易语言程序、SQLite、"
                "同步单线程与每请求新建并关闭连接。两组不是同一应用或同一测试环境。",
                fontsize=8.5, color="#475467", wrap=True)
    finish_figure(figure, output / "性能对比-社区复测与本机")


def plot_client_errors(data, output):
    parameters = data["parameters"]
    sizes, concurrency = parameters["dataset_sizes"], parameters["concurrency"]
    routes = list(data["method"]["routes"])
    figure, axes = plt.subplots(1, len(routes), figsize=(12.4, 5.7), squeeze=False)
    for axis, route in zip(axes[0], routes):
        cells = []
        labels = []
        for size in sizes:
            counts = []
            for level in concurrency:
                rows = [sample for sample in data["measurements"]
                        if sample["route"] == route and sample["dataset_rows"] == size
                        and sample["concurrency"] == level]
                failed_windows = sum(bool(row["errors"]) for row in rows)
                failed_workers = sum(row["errors"] for row in rows)
                counts.append((failed_windows, failed_workers, len(rows)))
            cells.append(counts)
            labels.append(str(size))
        matrix = [[cell[0] for cell in row] for row in cells]
        axis.imshow(matrix, cmap="Reds", vmin=0, vmax=max(1, parameters["repetitions"]))
        for row_index, row in enumerate(cells):
            for column_index, (failed, workers, total) in enumerate(row):
                axis.text(column_index, row_index, f"{failed}/{total} 窗口\n{workers} 个错误线程",
                          ha="center", va="center", fontsize=8, color="#344054")
        axis.set_xticks(range(len(concurrency)), [str(value) for value in concurrency])
        axis.set_yticks(range(len(sizes)), labels)
        axis.set_xlabel("并发工作线程")
        axis.set_ylabel("SQLite 数据行数")
        axis.set_title(route, fontsize=11, pad=14)
        axis.set_xticks([value - .5 for value in range(1, len(concurrency))], minor=True)
        axis.set_yticks([value - .5 for value in range(1, len(sizes))], minor=True)
        axis.grid(which="minor", color="white", linewidth=2)
        axis.tick_params(which="minor", bottom=False, left=False)
    figure.suptitle("失败样本完整保留：客户端/窗口错误（不等同 HTTP 错误）", y=.97, fontsize=13)
    figure.text(.08, .035,
                "本轮错误均记录在原始 JSON 的 error_details 中；WinError 10055 是 Windows 客户端套接字资源错误，"
                "不是服务端 HTTP 状态码。",
                fontsize=8.5, color="#475467", wrap=True)
    figure.subplots_adjust(left=.08, right=.98, bottom=.18, top=.78, wspace=.22)
    finish_figure(figure, output / "性能-客户端错误样本", use_tight_layout=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--font", type=Path)
    parser.add_argument("--reference-data", type=Path,
                        default=Path(__file__).resolve().parents[1] / "tests/data/laravel_rust_public_benchmarks.json")
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    args.output.mkdir(parents=True, exist_ok=True)
    configure_font(str(args.font) if args.font else None)
    summary = grouped_measurements(data)
    parameters = data["parameters"]
    sizes, levels = parameters["dataset_sizes"], parameters["concurrency"]
    plot_throughput(summary, sizes, levels, args.output)
    plot_latency(summary, sizes, levels, args.output)
    plot_resources(summary, sizes, levels, args.output)
    reference = json.loads(args.reference_data.read_text(encoding="utf-8"))
    ranking = comparison_ranking(reference, summary)
    plot_framework_ranking(ranking, args.output)
    ranking_data = {"interpretation": COMPARISON_NOTE, "ranking": ranking}
    (args.output / "framework_performance_ranking.json").write_text(
        json.dumps(ranking_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    plot_official_reference(reference, args.output)
    plot_independent_and_native(reference, summary, args.output)
    plot_client_errors(data, args.output)
    comparison = {"interpretation": COMPARISON_NOTE, "ranking": ranking,
                  "reference_sources": reference,
                  "native_local": [
                      {"route": key[0], "dataset_rows": key[1], "concurrency": key[2], **value}
                      for key, value in sorted(summary.items()) if key[0] == "/api/notes"
                  ]}
    (args.output / "benchmark-comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary_data = {"benchmark": data["benchmark"], "passed": data["passed"],
                    "parameters": parameters,
                    "results": [{"route": key[0], "dataset_rows": key[1], "concurrency": key[2], **value}
                                for key, value in sorted(summary.items())]}
    (args.output / "benchmark-summary.json").write_text(
        json.dumps(summary_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": data["passed"], "plots": ["性能-吞吐量.png", "性能-延迟.png", "性能-资源.png",
                                                               "性能对比-统一排行.png", "性能对比-官方基准.png", "性能对比-社区复测与本机.png",
                                                               "性能-客户端错误样本.png"],
                      "failed_samples": sum(row["errors"] for row in data["measurements"])},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
