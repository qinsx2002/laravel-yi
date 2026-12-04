"""独立核对公开排行与原始窗口、官方来源及中英文文档的一致性。"""

import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
MIB_BYTES = 1024 ** 2


def read_json(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def check_native(row):
    data = read_json(row["source"])
    samples = [sample for sample in data["measurements"]
               if (sample["route"], sample["dataset_rows"], sample["concurrency"])
               == (row["route"], row["dataset_rows"], row["concurrency"])]
    assert len(samples) == row["samples"] == 3
    assert sum(sample["errors"] for sample in samples) == row["errors"] == 0
    metrics = {"rps": "requests_per_second", "p50_ms": "latency_ms_p50",
               "p95_ms": "latency_ms_p95", "p99_ms": "latency_ms_p99"}
    for output, source in metrics.items():
        assert row[output] == round(median(sample[source] for sample in samples), 2), output
    peak = max(sample["peak_working_set_bytes"] for sample in samples) / MIB_BYTES
    assert row["ram_reported"] == f"{peak:.2f} MiB"
    assert data["passed"] is False and sum(bool(sample["errors"]) for sample in data["measurements"]) == 4


def check_documents(row):
    paths = ("README.md", "README.en.md", "docs/manual/2026-12-04-实验结果.md")
    values = [f"{row[key]:.2f}" for key in ("rps", "p50_ms", "p95_ms", "p99_ms")]
    for relative in paths:
        source = (ROOT / relative).read_text(encoding="utf-8")
        line = next(line for line in source.splitlines() if line.startswith("| 8 |"))
        assert all(value in line for value in [*values, row["ram_reported"]]), relative
        assert "framework-throughput-ranking.png" in source, relative


def main():
    rows = read_json("tests/data/framework_performance_ranking.json")["ranking"]
    official = read_json("tests/data/laravel_rust_public_benchmarks.json")["official"]
    assert len(rows) == len(official["results"]) + 1 == 8
    assert [row["rank"] for row in rows] == list(range(1, len(rows) + 1))
    assert [row["rps"] for row in rows] == sorted((row["rps"] for row in rows), reverse=True)
    for expected in official["results"]:
        actual = next(row for row in rows if row["framework"] == expected["framework"])
        assert all(actual[key] == value for key, value in expected.items())
        assert actual["source_kind"] == "official" and actual["source"] == official["source"]
    native = next(row for row in rows if row["source_kind"] == "native_local")
    check_native(native)
    check_documents(native)
    print(json.dumps({"passed": True, "ranked_frameworks": len(rows),
                      "native_rps": native["rps"], "native_windows": native["samples"],
                      "documents_checked": 3, "failed_windows_preserved": 4}, ensure_ascii=False))


if __name__ == "__main__":
    main()
