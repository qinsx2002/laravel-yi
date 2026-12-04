"""使用上游 TextECode 的实际 ANTLR 语法解析源码，不进行支持库符号解析。"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def parse_file(path, grammar):
    stream, lexer_type, token_stream, parser_type, listener_type = grammar
    errors = []

    class Listener(listener_type):
        def syntaxError(self, recognizer, symbol, line, column, message, error):
            errors.append(f"{path.relative_to(ROOT)}:{line}:{column} {message}")

    lexer = lexer_type(stream(path.read_text(encoding="utf-8-sig")))
    parser = parser_type(token_stream(lexer))
    listener = Listener()
    for item in (lexer, parser):
        item.removeErrorListeners()
        item.addErrorListener(listener)
    tree = parser.start()
    nodes = [tree]
    while nodes:
        node = nodes.pop()
        if isinstance(node, parser_type.InvaildStatementContext):
            errors.append(f"{path.relative_to(ROOT)}:{node.start.line} invalid statement: {node.getText()}")
        nodes.extend(getattr(node, "children", None) or [])
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parser-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.parser_dir.resolve()))
    from antlr4 import CommonTokenStream, InputStream
    from antlr4.error.ErrorListener import ErrorListener
    from EplLexer import EplLexer
    from EplParser import EplParser
    grammar = (InputStream, EplLexer, CommonTokenStream, EplParser, ErrorListener)
    files = sorted((ROOT / "src").rglob("*.ecode"))
    errors = [error for path in files for error in parse_file(path, grammar)]
    result = {"check": "textecode_grammar", "passed": not errors,
              "files": len(files), "failures": errors}
    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    raise SystemExit(0 if not errors else 1)


if __name__ == "__main__":
    main()

