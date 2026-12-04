"""组装使用同一生产源码的原生 IDE 集成测试工程，只替换配置入口。"""

import argparse
import json
import shutil
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]


def prepare(output, windows_path, port):
    output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "src", output / "src", dirs_exist_ok=True)
    shutil.copytree(ROOT / "database", output / "database", dirs_exist_ok=True)
    shutil.copyfile(ROOT / "tests/native/入口.ecode", output / "src/00_console/入口.ecode")
    constants = {"测试项目目录": str(windows_path),
                 "测试数据库路径": str(windows_path / "notes.sqlite"),
                 "测试错误路径": str(windows_path / "native-error.txt")}
    content = ''.join(f'.常量 {name}, "“{value}”", 公开\n' for name, value in constants.items())
    content += f'.常量 测试监听端口, "{port}", 公开\n'
    (output / "src/00_console/测试配置.ecode").write_text(content, encoding="utf-8")
    project = json.loads((ROOT / "laravel-yi.eproject").read_text(encoding="utf-8"))
    project["Name"] = "Laravel 易原生回归"
    project["OutFile"] = "native-test.exe"
    (output / "native-test.eproject").write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copyfile(ROOT / "laravel-yi.eproject.order", output / "native-test.eproject.order")
    return {"project": str(output / "native-test.eproject"), "windows_directory": str(windows_path), "port": port}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--windows-path", required=True)
    parser.add_argument("--port", type=int, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.output_dir, PureWindowsPath(args.windows_path), args.port), ensure_ascii=False))


if __name__ == "__main__":
    main()
