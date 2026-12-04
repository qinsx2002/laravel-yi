# 第三方来源与许可

Laravel 易源码按根目录 `LICENSE` 中的 MIT License 发布。下面列出随源码保留的第三方内容、仅供开发时安装的依赖和运行时由操作系统提供的组件。本项目没有复制 Laravel Rust 的实现代码。

## 随仓库保留的第三方文件

| 内容 | 来源 | 许可 | 范围 |
| --- | --- | --- | --- |
| `tools/grammar/EplLexer.g4`、`tools/grammar/EplParser.g4` | OpenEpl/TextECode，提交 `86d17b9b3afdcb1fb7affafcb5e29e6c27f347f8` | MIT，版权声明 OpenEpl，2022 | 仅用于开发期解析 TextECode 易语言文本语法；原文许可副本见 `tools/grammar/LICENSE.txt` |

## 开发期 Python 依赖

`requirements-dev.txt` 和 `requirements-benchmark.txt` 中的包由使用者按其各自上游许可独立安装。它们不属于本项目源码，也不会由运行中的易语言程序加载。

- `antlr4-python3-runtime`：ANTLR Project，BSD-3-Clause。
- `markdown-it-py`：Executable Books Project，MIT。
- `matplotlib`：Matplotlib Development Team，PSF-based license。
- 上述包的传递依赖及各自许可证以对应锁定版本的 PyPI 发布元数据和发行包为准。

## 操作系统与编译工具

- 易语言 IDE、`krnln.fne`/`.fnr`、TextECode、Windows `winsqlite3.dll`、Winsock 和系统运行库均不随源码发布。使用者须自行取得相应工具与系统组件，并遵守各自条款。
- `public/docs/` 是从本项目 Markdown 和模板生成的网页，不内嵌第三方字体、图标或 JavaScript 库。`assets/performance/` 中的 PNG/SVG 图由 `tools/plot_performance.py` 根据项目测试数据和下方注明的公开数字绘制，不是外部图片素材。
- `tests/data/native-benchmark-2026-12-04/` 保存经本机 Windows 程序采集的逐次测量数据。公开副本将工作区绝对路径改为相对路径，保留机器参数、成功测量和客户端错误详情。

## Laravel 项目名称与参考资料

本项目独立实现并参考 Laravel Rust 源码/文档及 Laravel PHP 文档的公开行为描述；没有复制其源文件、Logo、商标图像或文案。Laravel 和相关标识仍归其各自权利人所有。本项目与 Laravel 官方没有隶属或背书关系。

`tests/data/laravel_rust_public_benchmarks.json` 保存从公开报告抄录的性能数字和来源链接，不含外部程序代码：Laravel 官方基准文章/仓库，以及 `hzeeshan/laravel-rust-bench` 的独立 Hetzner 复测。数值按来源标注并用于绘图、说明环境；报告与图表不代表相关作者为 Laravel 易 背书。外部数据归其来源，遵循来源页面与仓库适用的权利声明。

上游快照及提交号记载于 `docs/2026-12-04-参考与范围.md` 和文档站。若后续新增 vendored 源码、素材或打包依赖，合并前必须将对应许可和版权声明补入本文件。

## 易笺生态应用

`ecosystem/yi-notes` 使用 Marked 15.0.12、DOMPurify 3.2.7 和 Host Grotesk，许可及来源见[应用第三方说明](ecosystem/yi-notes/THIRD-PARTY-NOTICES.md)。原许可文件随依赖保存，运行时不访问 CDN。
