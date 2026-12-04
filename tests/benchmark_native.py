"""对真实 Windows 易语言 exe 测量本机 HTTP 吞吐、延迟、CPU 与工作集。"""

import argparse
import concurrent.futures
import csv
import ctypes
import hashlib
import http.client
import json
import math
import os
import platform
import socket
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

HARD_TIMEOUT_SECONDS = 360
IO_TIMEOUT_SECONDS = 15
SAMPLER_INTERVAL_SECONDS = 0.025
DEFAULT_DATASET_SIZES = (0, 100, 1000)
DEFAULT_CONCURRENCY = (1, 4, 8)
NOTES_PATH = "/api/notes"
CONTROL_PATH = "/api/version"
NOTE_SQL = "INSERT INTO notes (title) VALUES (?)"


class FILETIME(ctypes.Structure):
    _fields_ = [("low", wintypes.DWORD), ("high", wintypes.DWORD)]


class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]


def windows_process_api():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.GetProcessTimes.argtypes = [wintypes.HANDLE, ctypes.POINTER(FILETIME),
                                         ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME),
                                         ctypes.POINTER(FILETIME)]
    kernel32.GetProcessTimes.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE,
                                           ctypes.POINTER(PROCESS_MEMORY_COUNTERS), wintypes.DWORD]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    return kernel32, psapi


def filetime_value(value):
    return (value.high << 32) | value.low


class ProcessMonitor:
    def __init__(self, process_id):
        if os.name != "nt":
            raise OSError("Native process monitoring requires Windows")
        self.kernel32, self.psapi = windows_process_api()
        self.handle = self.kernel32.OpenProcess(0x0410, False, process_id)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        self.stop_event = threading.Event()
        self.peak_working_set = 0
        self.samples = 0
        self.failures = []
        self.thread = threading.Thread(target=self._sample, daemon=True)

    def _memory(self):
        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(counters)
        if not self.psapi.GetProcessMemoryInfo(self.handle, ctypes.byref(counters), counters.cb):
            raise ctypes.WinError(ctypes.get_last_error())
        return counters.WorkingSetSize

    def _cpu(self):
        created, exited, kernel, user = FILETIME(), FILETIME(), FILETIME(), FILETIME()
        if not self.kernel32.GetProcessTimes(self.handle, ctypes.byref(created), ctypes.byref(exited),
                                             ctypes.byref(kernel), ctypes.byref(user)):
            raise ctypes.WinError(ctypes.get_last_error())
        return filetime_value(kernel) + filetime_value(user)

    def __enter__(self):
        self.start_cpu = self._cpu()
        self.start_working_set = self._memory()
        self.peak_working_set = self.start_working_set
        self.started_at = time.perf_counter()
        self.thread.start()
        return self

    def _sample(self):
        while not self.stop_event.wait(SAMPLER_INTERVAL_SECONDS):
            try:
                self.peak_working_set = max(self.peak_working_set, self._memory())
                self.samples += 1
            except OSError as error:
                self.failures.append(str(error))
                self.stop_event.set()

    def __exit__(self, error_type, error, traceback):
        self.finished_at = time.perf_counter()
        self.stop_event.set()
        self.thread.join()
        self.end_cpu = self._cpu()
        if not self.kernel32.CloseHandle(self.handle):
            raise ctypes.WinError(ctypes.get_last_error())
        if self.failures:
            raise OSError("Process sampling failed: " + "; ".join(self.failures))

    def values(self):
        elapsed = self.finished_at - self.started_at
        cpu_seconds = (self.end_cpu - self.start_cpu) / 10_000_000
        return {"elapsed_seconds": elapsed, "server_cpu_seconds": cpu_seconds,
                "server_cpu_one_core_percent": cpu_seconds / elapsed * 100,
                "start_working_set_bytes": self.start_working_set,
                "peak_working_set_bytes": self.peak_working_set,
                "working_set_delta_bytes": self.peak_working_set - self.start_working_set,
                "memory_samples": self.samples}


def read_http(host, port, path):
    connection = http.client.HTTPConnection(host, port, timeout=IO_TIMEOUT_SECONDS)
    try:
        started = time.perf_counter()
        connection.request("GET", path, headers={"Connection": "close"})
        response = connection.getresponse()
        payload = response.read()
        duration = time.perf_counter() - started
        if response.status != 200:
            raise RuntimeError(f"GET {path}: HTTP {response.status}: {payload[:256]!r}")
        expected_length = response.getheader("Content-Length")
        if expected_length is None or int(expected_length) != len(payload):
            raise RuntimeError(f"GET {path}: content length differs from received bytes")
        if response.getheader("X-Laravel-Yi") != "0.1.0":
            raise RuntimeError(f"GET {path}: response did not come from Laravel Yi 0.1.0")
        return duration, len(payload)
    finally:
        connection.close()


def reserve_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def start_server(executable, project_root, database):
    port = reserve_port()
    server = subprocess.Popen([str(executable), "serve", f"--host=127.0.0.1", f"--port={port}",
                               f"--database={database}"], cwd=project_root,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise RuntimeError(f"Native server exited during startup: {server.returncode}")
        try:
            read_http("127.0.0.1", port, "/up")
            return server, port
        except (OSError, RuntimeError):
            time.sleep(0.05)
    server.terminate()
    server.wait(timeout=IO_TIMEOUT_SECONDS)
    raise TimeoutError("Native service did not become ready within 10 seconds")


def migrate_and_seed(executable, database, count):
    migration = subprocess.run([str(executable), "migrate", f"--database={database}"],
                               capture_output=True, timeout=IO_TIMEOUT_SECONDS)
    if migration.returncode:
        raise RuntimeError(f"Native migration failed: {migration.stderr!r}")
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.executemany(NOTE_SQL, ((f"Laravel Yi benchmark {index:06d} 中文😀",)
                                          for index in range(1, count + 1)))
        actual = connection.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
    if actual != count:
        raise AssertionError(f"Seed count mismatch: expected {count}, got {actual}")


def percentile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, math.ceil(len(ordered) * fraction) - 1)
    return ordered[index]


def load_worker(host, port, path, start_barrier, deadline, results, index):
    start_barrier.wait()
    durations, payload_sizes, error = [], [], None
    while time.perf_counter() < deadline:
        try:
            elapsed, size = read_http(host, port, path)
            durations.append(elapsed)
            payload_sizes.append(size)
        except Exception as failure:
            error = f"worker {index}: {type(failure).__name__}: {failure}"
            break
    results[index] = (durations, payload_sizes, error)


def measure_sample(executable, project_root, database, data_size, path, concurrency,
                   duration_seconds, repetition):
    server, port = start_server(executable, project_root, database)
    try:
        for _ in range(10):
            read_http("127.0.0.1", port, path)
        results = [None] * concurrency
        barrier = threading.Barrier(concurrency + 1)
        deadline = time.perf_counter() + duration_seconds
        with ProcessMonitor(server.pid) as monitor:
            with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
                futures = [executor.submit(load_worker, "127.0.0.1", port, path, barrier,
                                          deadline, results, index) for index in range(concurrency)]
                barrier.wait()
                for future in futures:
                    future.result(timeout=IO_TIMEOUT_SECONDS + duration_seconds + 15)
        stats = monitor.values()
        latencies = [duration for worker in results for duration in worker[0]]
        byte_counts = [size for worker in results for size in worker[1]]
        errors = [worker[2] for worker in results if worker[2]]
        request_count = len(latencies)
        elapsed = stats["elapsed_seconds"]
        return {
            "route": path, "dataset_rows": data_size, "concurrency": concurrency,
            "repetition": repetition, "duration_target_seconds": duration_seconds,
            "measurement_seconds": elapsed, "requests": request_count,
            "requests_per_second": request_count / elapsed if elapsed else None,
            "errors": len(errors), "error_details": errors,
            "response_bytes_median": statistics.median(byte_counts) if byte_counts else None,
            "latency_ms_p50": percentile(latencies, 0.50) * 1000 if latencies else None,
            "latency_ms_p95": percentile(latencies, 0.95) * 1000 if latencies else None,
            "latency_ms_p99": percentile(latencies, 0.99) * 1000 if latencies else None,
            "latency_ms_max": max(latencies) * 1000 if latencies else None,
            **stats,
        }
    finally:
        server.terminate()
        server.wait(timeout=IO_TIMEOUT_SECONDS)


def measure(executable, project_root, database, data_size, path, concurrency, duration_seconds, repetitions):
    return [measure_sample(executable, project_root, database, data_size, path, concurrency,
                           duration_seconds, repetition)
            for repetition in range(1, repetitions + 1)]


def pe_machine(executable):
    with executable.open("rb") as binary:
        if binary.read(2) != b"MZ":
            return None
        binary.seek(0x3C)
        offset = int.from_bytes(binary.read(4), "little")
        binary.seek(offset)
        if binary.read(4) != b"PE\0\0":
            return None
        return int.from_bytes(binary.read(2), "little")


def native_sqlite_version():
    sqlite = ctypes.WinDLL("winsqlite3.dll")
    sqlite.sqlite3_libversion.restype = ctypes.c_void_p
    return ctypes.string_at(sqlite.sqlite3_libversion()).decode("ascii")


def environment(executable, project_root, compiler_label, build_type):
    version = subprocess.run([str(executable), "about"], capture_output=True, timeout=IO_TIMEOUT_SECONDS)
    return {"timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "operating_system": platform.platform(), "python": platform.python_version(),
            "machine": platform.machine(), "processor": platform.processor(), "logical_processors": os.cpu_count(),
            "project_root": str(project_root), "executable": str(executable),
            "executable_sha256": hashlib.sha256(executable.read_bytes()).hexdigest(),
            "application_about": version.stdout.decode("ascii", errors="replace").strip(),
            "exe_pe_machine": pe_machine(executable),
            "sqlite_python_version": sqlite3.sqlite_version,
            "sqlite_native_dll_version": native_sqlite_version(),
            "compiler_toolchain": compiler_label,
            "build_type": build_type,
            "server_logs": "stdout and stderr discarded during the timed requests"}


def run_worker(args):
    executable = Path(args.executable).resolve()
    project_root = Path(args.project_root).resolve()
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    if not executable.is_file():
        raise FileNotFoundError(executable)
    records = []
    with tempfile.TemporaryDirectory(prefix="laravel-yi-bench-") as temp:
        for row_count in args.dataset_sizes:
            database = Path(temp) / f"notes-{row_count}.sqlite"
            migrate_and_seed(executable, database, row_count)
            for path in (CONTROL_PATH, NOTES_PATH):
                for concurrency in args.concurrency:
                    rows = measure(executable, project_root, database, row_count, path,
                                   concurrency, args.duration_seconds, args.repetitions)
                    records.extend(rows)
                    print(json.dumps({"route": path, "dataset_rows": row_count,
                                      "concurrency": concurrency, "samples": len(rows),
                                      "errors": sum(row["errors"] for row in rows)}, ensure_ascii=True),
                          flush=True)
    data = {"benchmark": "laravel-yi-native-http", "passed": all(not row["errors"] for row in records),
            "method": {"load_model": "fixed-duration concurrent GET loops; one HTTP connection per request",
                       "warmup_requests_per_sample": 10, "sampler_interval_seconds": SAMPLER_INTERVAL_SECONDS,
                       "server_lifecycle": "restart server for each repetition and allocate a fresh localhost port",
                       "cpu_percent_denominator": "one logical processor",
                       "routes": {CONTROL_PATH: "small framework/control response",
                                  NOTES_PATH: "full SQLite-backed note collection response"},
                       "dataset_note": "Python sqlite3 only seeds a disposable SQLite file; requests and responses run through the native executable"},
            "parameters": {"dataset_sizes": args.dataset_sizes, "concurrency": args.concurrency,
                           "duration_seconds": args.duration_seconds, "repetitions": args.repetitions,
                           "io_timeout_seconds": IO_TIMEOUT_SECONDS},
            "environment": environment(executable, project_root, args.compiler_label, args.build_type),
            "measurements": records}
    json_path = output / "benchmark.json"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    csv_path = output / "benchmark.csv"
    fields = [key for key in records[0] if key != "error_details"]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for record in records:
            writer.writerow({key: record[key] for key in fields})
    print(json.dumps({"passed": data["passed"], "benchmark_json": str(json_path),
                      "measurements": len(records), "failed_samples": sum(row["errors"] for row in records)},
                     ensure_ascii=True))
    return 0 if data["passed"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", required=True)
    parser.add_argument("--project-root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--output", required=True)
    parser.add_argument("--dataset-sizes", type=lambda value: [int(x) for x in value.split(",")],
                        default=list(DEFAULT_DATASET_SIZES))
    parser.add_argument("--concurrency", type=lambda value: [int(x) for x in value.split(",")],
                        default=list(DEFAULT_CONCURRENCY))
    parser.add_argument("--duration-seconds", type=float, default=2)
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--compiler-label", default="not recorded")
    parser.add_argument("--build-type", default="not recorded")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.worker:
        command = [sys.executable, str(Path(__file__).resolve()), *sys.argv[1:], "--worker"]
        raise SystemExit(subprocess.run(command, timeout=HARD_TIMEOUT_SECONDS).returncode)
    if os.name != "nt":
        parser.error("Run this benchmark with Windows Python against the Windows native executable")
    if not args.dataset_sizes or any(count < 0 for count in args.dataset_sizes):
        parser.error("dataset sizes must be a comma-separated list of nonnegative integers")
    if not args.concurrency or any(count < 1 for count in args.concurrency):
        parser.error("concurrency must be a comma-separated list of positive integers")
    if args.duration_seconds <= 0 or args.repetitions < 1:
        parser.error("duration-seconds and repetitions must be positive")
    raise SystemExit(run_worker(args))


if __name__ == "__main__":
    main()
