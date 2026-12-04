"""检查原生源码的结构、名称引用和工程约束；不代替易语言编译器。"""

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_FUNCTION_LINES = 50
MAX_FILE_LINES = 500
MAX_NESTING = 3
MAX_COMPLEXITY = 10
MAX_ARGUMENTS = 3
BUILTIN_CALLS = frozenset("""
返回 标准输出 取命令行 取当前目录 取运行目录 改变目录 读入文件
取数组成员数 加入成员 取文本长度 取文本左边 取文本右边 取文本中间
寻找文本 分割文本 到小写 到大写 删首尾空 字符 取代码 到文本 到整数
到长整数 到字节 到字节集 取空白字节集 取字节集左边 取字节集右边
取字节集中间 取字节集长度 寻找字节集 指针到文本 取整 求余数
""".split())
BUILTIN_CONSTANTS = frozenset({"换行符", "标准错误设备"})
DECLARATION = re.compile(r"^\.(?:子程序|DLL命令|常量|程序集|数据类型)\s+([^,\s]+)")
BLOCKS = {".如果真": ".如果真结束", ".如果": ".如果结束",
          ".判断开始": ".判断结束", ".计次循环首": ".计次循环尾",
          ".变量循环首": ".变量循环尾", ".判断循环首": ".判断循环尾",
          ".循环判断首": ".循环判断尾"}


def code_only(line):
    return re.sub(r'["“][^"”]*["”]', '""', line).strip()


def function_metrics(lines):
    body = [line for line in lines if line.strip() and not line.lstrip().startswith("'")]
    code = [code_only(line) for line in body]
    branches = sum(bool(re.match(r"\.(如果真|如果|判断开始|判断|计次循环首|变量循环首|判断循环首|循环判断首)\s", line))
                   for line in code)
    booleans = sum(len(re.findall(r"\s(?:且|或)\s", line)) for line in code)
    return {"lines": len(body), "arguments": sum(x.startswith(".参数 ") for x in code),
            "complexity": 1 + branches + booleans}


def inspect_functions(path, lines):
    failures, functions = [], []
    starts = [i for i, line in enumerate(lines) if line.startswith(".子程序 ")]
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(lines)
        metrics = function_metrics(lines[start:end])
        name = lines[start].split(",")[0].split()[1]
        functions.append({"name": name, **metrics})
        for key, maximum in (("lines", MAX_FUNCTION_LINES), ("arguments", MAX_ARGUMENTS),
                             ("complexity", MAX_COMPLEXITY)):
            if metrics[key] > maximum:
                failures.append(f"{path}:{start + 1} {name}: {key}={metrics[key]} > {maximum}")
    return functions, failures


def inspect_blocks(path, lines):
    stack, failures = [], []
    for number, raw in enumerate(lines, 1):
        line = code_only(raw)
        if not line or line.startswith("'"):
            continue
        token = line.split()[0]
        if token in BLOCKS:
            stack.append(BLOCKS[token])
            if len(stack) > MAX_NESTING:
                failures.append(f"{path}:{number} nesting exceeds {MAX_NESTING}")
        elif token in BLOCKS.values():
            if not stack or stack.pop() != token:
                failures.append(f"{path}:{number} unmatched {token}")
    if stack:
        failures.append(f"{path}: unclosed blocks {stack}")
    return failures


def inspect_references(path, lines, symbols):
    failures = []
    for number, raw in enumerate(lines, 1):
        line = code_only(raw)
        if not line or line.startswith(("'", ".")):
            continue
        for name in re.findall(r"(?<![\w.])([\w]+)\s*\(", line):
            if name not in symbols and name not in BUILTIN_CALLS:
                failures.append(f"{path}:{number} unknown call {name}")
        for name in re.findall(r"#(\w+)", line):
            if name not in symbols and name not in BUILTIN_CONSTANTS:
                failures.append(f"{path}:{number} unknown constant {name}")
    return failures


def check():
    project = json.loads((ROOT / "laravel-yi.eproject").read_text())
    files = sorted((ROOT / project["SourceSet"]).rglob("*.ecode"))
    sources = {p: p.read_text(encoding="utf-8-sig").splitlines() for p in files}
    symbols = {match[1] for lines in sources.values() for line in lines
               if (match := DECLARATION.match(line))}
    failures, functions = [], []
    for path, lines in sources.items():
        relative = path.relative_to(ROOT)
        if len(lines) > MAX_FILE_LINES:
            failures.append(f"{relative}: file exceeds {MAX_FILE_LINES} lines")
        metrics, errors = inspect_functions(relative, lines)
        functions.extend(metrics)
        failures.extend(errors + inspect_blocks(relative, lines))
        failures.extend(inspect_references(relative, lines, symbols))
    return {"check": "source_structure", "passed": not failures,
            "files": len(files), "functions": len(functions),
            "max_function_lines": max(x["lines"] for x in functions),
            "max_complexity": max(x["complexity"] for x in functions),
            "failures": failures}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = check()
    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    raise SystemExit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()

