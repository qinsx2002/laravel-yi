"""对真实 exe 验证命令行和跨进程重启持久化，整轮 60 秒硬超时。"""

import argparse
from contextlib import closing
import json
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

HARD_TIMEOUT_SECONDS = 60
IO_TIMEOUT_SECONDS = 3
READY_TIMEOUT_SECONDS = 5


def invoke(executable, arguments):
    return subprocess.run([str(executable), *arguments], capture_output=True, timeout=IO_TIMEOUT_SECONDS)


def check_commands(executable):
    about = invoke(executable, ["about"])
    assert about.returncode == 0 and b"Laravel Yi 0.1.0" in about.stdout
    routes = invoke(executable, ["route:list"])
    assert routes.returncode == 0 and len(json.loads(routes.stdout)) == 9
    help_result = invoke(executable, ["help"])
    assert help_result.returncode == 0 and b"serve" in help_result.stdout
    for argument in ("unknown", "--port=0", "--port=65536", "--port=abc", "--unknown=1"):
        result = invoke(executable, [argument])
        assert result.returncode != 0 and result.stderr, argument
    return 8


def start_server(executable, database):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = subprocess.Popen([str(executable), "serve", f"--port={port}", f"--database={database}"])
    origin = f"http://127.0.0.1:{port}"
    try:
        deadline = time.monotonic() + READY_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            assert server.poll() is None, "Native server exited during startup"
            try:
                with urllib.request.urlopen(origin + "/up", timeout=IO_TIMEOUT_SECONDS) as response:
                    assert json.load(response) == {"status": "ok"}
                return server, origin
            except urllib.error.URLError:
                time.sleep(0.05)
        raise TimeoutError("Native server did not become ready")
    except BaseException:
        server.terminate()
        server.wait(timeout=IO_TIMEOUT_SECONDS)
        raise


def check_persistence(executable, directory):
    database = directory / "persistence.sqlite"
    result = invoke(executable, ["migrate", f"--database={database}"])
    assert result.returncode == 0, result.stderr
    title = '重启持久化 中文😀 "SQL\'"'
    server, origin = start_server(executable, database)
    try:
        body = urllib.parse.urlencode({"title": title}).encode()
        with urllib.request.urlopen(origin + "/api/notes", data=body, timeout=IO_TIMEOUT_SECONDS) as response:
            assert response.status == 201
            note = json.load(response)["data"]
    finally:
        server.terminate()
        server.wait(timeout=IO_TIMEOUT_SECONDS)
    server, origin = start_server(executable, database)
    try:
        target = origin + f"/api/notes/{note['id']}"
        with urllib.request.urlopen(target, timeout=IO_TIMEOUT_SECONDS) as response:
            assert json.load(response)["data"] == note and note["title"] == title
        with urllib.request.urlopen(urllib.request.Request(target, method="DELETE"), timeout=IO_TIMEOUT_SECONDS) as response:
            assert response.status == 204
    finally:
        server.terminate()
        server.wait(timeout=IO_TIMEOUT_SECONDS)
    return {"passed": True, "record": note, "restarted": True}


def database_fixture():
    return [(f"seed-{index:03d} 中文😀" if index != 7 else 'quote " slash \\ newline\n SQL; DROP TABLE notes;--',)
            for index in range(1, 101)]


def seed_database(database):
    fixture = database_fixture()
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.executemany("INSERT INTO notes (title) VALUES (?)", fixture)
        expected = connection.execute("SELECT id, title FROM notes ORDER BY id").fetchall()
        assert connection.execute("SELECT COUNT(*) FROM notes").fetchone()[0] == 100
    return expected


def create_notes(origin):
    titles = ["新增 甲😀", '引号 " 与反斜线 \\', "换行\n保留", "SQL'); DROP TABLE notes;--"]
    created = []
    for title in titles:
        body = urllib.parse.urlencode({"title": title}).encode()
        with urllib.request.urlopen(origin + "/api/notes", data=body, timeout=IO_TIMEOUT_SECONDS) as response:
            assert response.status == 201
            item = json.load(response)["data"]
        assert item["title"] == title
        created.append(item)
    return titles, created


def assert_created_notes(database, titles, created):
    with closing(sqlite3.connect(database)) as connection, connection:
        count = connection.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
        for item in created:
            row = connection.execute("SELECT id, title FROM notes WHERE id = ?", (item["id"],)).fetchone()
            assert row == (item["id"], item["title"])
        tables = connection.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='notes'").fetchone()[0]
    assert count == 100 + len(titles)
    assert tables == 1


def delete_note(origin, database, note_id):
    target = origin + f"/api/notes/{note_id}"
    with urllib.request.urlopen(urllib.request.Request(target, method="DELETE"),
                                timeout=IO_TIMEOUT_SECONDS) as response:
        assert response.status == 204
    with closing(sqlite3.connect(database)) as connection, connection:
        count = connection.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
        present = connection.execute("SELECT COUNT(*) FROM notes WHERE id = ?", (note_id,)).fetchone()[0]
    assert count == 100 + 4 - 1 and present == 0
    try:
        urllib.request.urlopen(target, timeout=IO_TIMEOUT_SECONDS)
        raise AssertionError("Deleted note still appears in the HTTP API")
    except urllib.error.HTTPError as error:
        assert error.code == 404


def check_database_assertions(executable, directory):
    database = directory / "database-assertions.sqlite"
    migrated = invoke(executable, ["migrate", f"--database={database}"])
    assert migrated.returncode == 0, migrated.stderr
    expected = seed_database(database)
    server, origin = start_server(executable, database)
    try:
        with urllib.request.urlopen(origin + "/api/notes", timeout=IO_TIMEOUT_SECONDS) as response:
            listed = json.load(response)["data"]
        assert listed == [{"id": row[0], "title": row[1]} for row in expected]
        titles, created = create_notes(origin)
        assert_created_notes(database, titles, created)
        delete_note(origin, database, created[1]["id"])
    finally:
        server.terminate()
        server.wait(timeout=IO_TIMEOUT_SECONDS)
    return {"passed": True, "seeded_rows": 100, "created_rows": len(titles),
            "rows_after_delete": 103, "assertions": ["ordered full collection matches SQLite",
                                                        "each inserted row exists with exact UTF-8 title",
                                                        "row count changes from 100 to 104 to 103",
                                                        "SQL-shaped titles remain data and notes table remains",
                                                        "deleted row is missing in SQLite and HTTP returns 404"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.worker:
        command = [sys.executable, __file__, *sys.argv[1:], "--worker"]
        raise SystemExit(subprocess.run(command, timeout=HARD_TIMEOUT_SECONDS).returncode)
    count = check_commands(args.executable.resolve())
    with tempfile.TemporaryDirectory(prefix="laravel-yi-process-") as directory:
        directory = Path(directory)
        database = check_database_assertions(args.executable.resolve(), directory)
        persistence = check_persistence(args.executable.resolve(), directory)
    result = {"passed": True, "cli_cases": count, "database_assertions": database,
              "persistence": persistence}
    text = json.dumps(result, ensure_ascii=True, indent=2)
    print(text)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
