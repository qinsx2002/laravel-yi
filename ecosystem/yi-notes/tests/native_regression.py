"""在 Windows 启动真实 EXE，校验 HTTP / SQLite / 冲突与重启持久化。"""
import argparse
import json
import sqlite3
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CHECKS = []
TIMINGS = []
BASE_DOCUMENT = {"title": "中文与 emoji 📝", "body": "# 正文\n\n' OR 1=1; --\n<script>alert(1)</script>",
                 "notebook": "开发 / 记录", "pinned": 0, "status": "active"}


def check(name, condition):
    assert condition, name
    CHECKS.append(name)


def request(origin, method, path, data=None, headers=None):
    started = time.perf_counter()
    payload = None if data is None else urllib.parse.urlencode(data).encode()
    values = {"Content-Type": "application/x-www-form-urlencoded", **(headers or {})}
    try:
        response = urllib.request.urlopen(urllib.request.Request(origin + path, payload, values, method=method), timeout=5)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        body = response.read()
        TIMINGS.append({'method': method, 'path': path, 'status': response.status,
                        'elapsed_ms': round((time.perf_counter() - started) * 1000, 3),
                        'request_bytes': len(payload or b''), 'response_bytes': len(body)})
        return response.status, body, dict(response.headers)


def start(options, log):
    process = subprocess.Popen([str(options.executable), "serve", f"--port={options.port}",
                                f"--database={options.database}"], stdout=log, stderr=log)
    origin = f"http://127.0.0.1:{options.port}"
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Native service exited {process.returncode}")
        try:
            if request(origin, "GET", "/up")[0] == 200:
                return process, origin
        except (OSError, urllib.error.URLError):
            time.sleep(0.05)
    process.kill()
    process.wait()
    raise TimeoutError("Native service failed to become ready")


def api_cases(origin):
    status, body, headers = request(origin, "GET", "/")
    check("原生服务返回真实 HTML 与安全响应头", status == 200 and b'workspace-root' in body and 'text/html' in headers['Content-Type'] and 'Content-Security-Policy' in headers)
    status, body, headers = request(origin, "HEAD", "/assets/workspace.css")
    check("HEAD 静态资源不发送正文", status == 200 and body == b'' and int(headers['Content-Length']) > 0)
    check("禁止读取数据库和任意文件", request(origin, "GET", "/database.sql")[0] == 404 and request(origin, "GET", "/assets/../database.sql")[0] == 404)
    check("拒绝错误方法与非法路由参数", request(origin, "POST", "/")[0] == 405 and request(origin, "PUT", "/api/documents/abc", BASE_DOCUMENT)[0] == 404)
    check("空库读取", json.loads(request(origin, "GET", "/api/documents")[1])['data'] == [])
    empty = json.loads(request(origin, "POST", "/api/documents", {**BASE_DOCUMENT, 'body': '', 'notebook': '', 'status': 'trashed'})[1])['data'][0]
    check("空正文空分组保持为空文本而非NULL", empty['body'] == '' and empty['notebook'] == '')
    check("清理本轮空文本测试记录", request(origin, "DELETE", f"/api/documents/{empty['id']}?revision=1")[0] == 204)
    status, body, _ = request(origin, "POST", "/api/documents", BASE_DOCUMENT)
    note = json.loads(body)['data'][0]
    check("中文 emoji 引号换行 SQL 形状正文逐字段往返", status == 201 and all(note[key] == value for key, value in BASE_DOCUMENT.items()))
    check("创建时间与初始版本", note['revision'] == 1 and note['created_at'].endswith('Z'))
    check("活动笔记不能永久删除", request(origin, "DELETE", f"/api/documents/{note['id']}?revision=1")[0] == 409)
    check("空标题验证", request(origin, "POST", "/api/documents", {**BASE_DOCUMENT, 'title': '  '})[0] == 422)
    check("状态和置顶验证", all(request(origin, "POST", "/api/documents", {**BASE_DOCUMENT, **patch})[0] == 422 for patch in [{'pinned': 3}, {'status': 'other'}]))
    check("浏览器跨站写入被拒绝", request(origin, "POST", "/api/documents", BASE_DOCUMENT, {'Origin': 'https://untrusted.example'})[0] == 400)
    check("Sec-Fetch-Site 跨站写入被拒绝", request(origin, "POST", "/api/documents", BASE_DOCUMENT, {'Sec-Fetch-Site': 'cross-site'})[0] == 400)
    large_body = '中文📝\n' * 1800
    updated = {**note, 'title': '更新后的标题', 'body': large_body, 'pinned': 1}
    status, body, _ = request(origin, "PUT", f"/api/documents/{note['id']}", updated)
    saved = json.loads(body)['data'][0]
    check("跨多个网络缓冲区的正文完整保存", status == 200 and saved['body'] == large_body and saved['revision'] == 2)
    check("旧版本更新返回409", request(origin, "PUT", f"/api/documents/{note['id']}", note)[0] == 409)
    actual = json.loads(request(origin, "GET", "/api/documents")[1])['data'][0]
    check("冲突后保留较新正文", actual == saved)
    return lifecycle_cases(origin, saved)


def lifecycle_cases(origin, note):
    for status_name in ['archived', 'active', 'trashed', 'active']:
        status, body, _ = request(origin, "PUT", f"/api/documents/{note['id']}", {**note, 'status': status_name})
        note = json.loads(body)['data'][0]
        check(f"状态变更 {status_name} / revision {note['revision']}", status == 200 and note['status'] == status_name)
    created = json.loads(request(origin, "POST", "/api/documents", {**BASE_DOCUMENT, 'status': 'trashed'})[1])['data'][0]
    check("永久删除校验版本", request(origin, "DELETE", f"/api/documents/{created['id']}?revision=999")[0] == 409)
    check("回收站笔记永久删除", request(origin, "DELETE", f"/api/documents/{created['id']}?revision=1")[0] == 204)
    return note


def run(options):
    options.database = options.output.parent / 'regression.sqlite'
    assert not options.database.exists(), "Use a fresh output directory; existing data is never removed"
    subprocess.run([str(options.executable), 'migrate', f'--database={options.database}'], check=True, timeout=10)
    process = None
    with (options.output.parent / 'native.log').open('wb') as log:
        try:
            process, origin = start(options, log)
            expected = api_cases(origin)
            process.terminate()
            process.wait(timeout=5)
            with sqlite3.connect(options.database) as connection:
                actual = connection.execute('SELECT title,body,notebook,pinned,status,revision FROM documents').fetchall()
            check('独立 SQLite 逐字段与总数断言', actual == [tuple(expected[key] for key in ['title', 'body', 'notebook', 'pinned', 'status', 'revision'])])
            process, origin = start(options, log)
            check('原生进程重启持久化', json.loads(request(origin, 'GET', '/api/documents')[1])['data'] == [expected])
        finally:
            if process and process.poll() is None:
                process.terminate()
                process.wait(timeout=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--port', type=int, default=18766)
    options = parser.parse_args()
    options.output.parent.mkdir(parents=True, exist_ok=True)
    result = {'passed': False, 'checks': CHECKS, 'timings': TIMINGS}
    try:
        run(options)
        result['passed'] = True
    except Exception as error:
        result['error'] = repr(error)
        raise
    finally:
        options.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(result, ensure_ascii=True))


if __name__ == '__main__':
    main()
