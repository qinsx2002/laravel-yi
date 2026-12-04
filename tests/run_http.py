"""执行真实 HTTP 验收，整个测试进程强制 60 秒超时。"""

import argparse
import json
import multiprocessing
import queue
import traceback
import unittest
from pathlib import Path
from urllib.parse import urlsplit

HARD_TIMEOUT_SECONDS = 60


def execute_suite(base_url, result_queue):
    try:
        from http_cases import HttpCases
        url = urlsplit(base_url)
        HttpCases.host = url.hostname
        HttpCases.port = url.port or 80
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(HttpCases))
        result_queue.put({"passed": result.wasSuccessful(), "tests_run": result.testsRun,
                          "failures": [(str(test), error) for test, error in result.failures],
                          "errors": [(str(test), error) for test, error in result.errors]})
    except Exception:
        result_queue.put({"passed": False, "errors": [traceback.format_exc()]})


def run_suite(base_url):
    context = multiprocessing.get_context("spawn")
    result_queue = context.Queue()
    process = context.Process(target=execute_suite, args=(base_url, result_queue))
    process.start()
    process.join(HARD_TIMEOUT_SECONDS)
    if process.is_alive():
        process.terminate()
        process.join()
        return {"passed": False, "error": "HTTP tests exceeded the 60-second hard timeout"}
    try:
        return result_queue.get(timeout=1)
    except queue.Empty:
        return {"passed": False, "error": f"Test process exited without results: {process.exitcode}"}
    finally:
        result_queue.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    url = urlsplit(args.base_url)
    if url.scheme != "http" or not url.hostname or url.path not in ("", "/"):
        parser.error("--base-url must be an http://host:port origin")
    result = {"check": "native_executable_http", "base_url": args.base_url, **run_suite(args.base_url)}
    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    raise SystemExit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()

