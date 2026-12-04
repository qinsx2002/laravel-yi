"""合并官方基准与本机原始样本的汇总，保留各行测量依据。"""

NATIVE_PROFILE = ("/api/notes", 1000, 8)
NATIVE_SOURCE = "tests/data/native-benchmark-2026-12-04/windows-final.json"
COMPARISON_NOTE = "按记录的成功 RPS 排序；官方云端与本机工作负载不同，名次不代表同环境性能差距。"


def comparison_ranking(reference, summary):
    official = reference["official"]
    rows = [{**row, "source_kind": "official", "source": official["source"],
             "aggregation": "best complete error-free 10-second window"}
            for row in official["results"]]
    native = summary[NATIVE_PROFILE]
    rows.append({
        "framework": "Laravel 易", "rps": round(native["requests_per_second_median"], 2),
        "p50_ms": round(native["latency_ms_p50"], 2),
        "p95_ms": round(native["latency_ms_p95"], 2),
        "p99_ms": round(native["latency_ms_p99"], 2),
        "ram_reported": f"{native['working_set_mib']:.2f} MiB",
        "source_kind": "native_local", "source": NATIVE_SOURCE,
        "aggregation": "median of three error-free 2-second windows; peak working set",
        "route": NATIVE_PROFILE[0], "dataset_rows": NATIVE_PROFILE[1],
        "concurrency": NATIVE_PROFILE[2], "samples": native["samples"], "errors": native["errors"],
    })
    ordered = sorted(rows, key=lambda row: row["rps"], reverse=True)
    return [{"rank": index, **row} for index, row in enumerate(ordered, start=1)]
