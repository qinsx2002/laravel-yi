# TextECode 上游语法

`EplLexer.g4`、`EplParser.g4` 和 `LICENSE.txt` 原样取自
[OpenEpl/TextECode](https://github.com/OpenEpl/TextECode) 的 `main` 分支
`86d17b9b3afdcb1fb7affafcb5e29e6c27f347f8`，取得日期为 2026-12-04。
原作者及许可见 `LICENSE.txt`。它们只用于开发时的真实语法检查，不进入应用运行时。

生成 Python 解析器需要 Java 和 ANTLR 4.13.2：

```sh
python -m pip install antlr4-python3-runtime==4.13.2
cd tools/grammar
java -jar /path/to/antlr-4.13.2-complete.jar -Dlanguage=Python3 -o /tmp/laravel-yi-parser EplLexer.g4 EplParser.g4
cd ../..
python tools/check_syntax.py --parser-dir /tmp/laravel-yi-parser
```

ANTLR 下载地址：<https://www.antlr.org/download.html>。
解析器生成到项目外；Windows 可把 `/tmp/laravel-yi-parser` 换为自己的临时目录。
该检查不解析支持库命令、数据类型或 DLL 调用约定，不能替代原生编译与运行。
