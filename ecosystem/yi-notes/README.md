# 易笺 Yi Notes

[English](README.en.md) · [Laravel 易](../../README.md) · [在线手册](https://qinsx2002.github.io/laravel-yi/yi-notes.html)

**[打开在线演示 →](https://qinsx2002.github.io/laravel-yi/demo/yi-notes/)**

无需安装，可体验编辑、保存、搜索、归档和导入导出。演示使用当前浏览器的 IndexedDB，数据不上传，不与其他访客共享；清除站点数据会删除演示笔记。顶部「恢复演示」可在确认后恢复三篇指南。GitHub Pages 演示未运行易语言后端，不用于原生性能测试。

基于 **Laravel 易** 的个人 Markdown 知识工作台，验证易语言从 HTTP 框架走向真实 Web 应用的完整路径。一个原生 Windows 程序提供网页、API 和 SQLite 数据读写，运行时无需 Node、Python、PHP 或云服务。

![易笺工作台](docs/assets/workspace.png)

## 可以做什么

- 三栏工作台；手机在笔记列表与正文之间切换，支持明暗主题。
- Markdown 写作、清理后的阅读预览、标题 / 正文 / 分组搜索。
- 自定义笔记分组、置顶、归档、回收站还原及确认后永久删除。
- 显式保存、快捷键、未保存修改确认、多个窗口之间的版本冲突检测。
- 导入与导出 UTF-8 Markdown、下载全部已保存笔记的 JSON 备份。
- 根据真实数据库内容生成笔记分布图。空库不预置笔记，入门手册由用户主动添加。

## 在 Windows 上运行

需要 Windows 10/11 和已构建的 `build/yi-notes.exe`，普通编译还需相应的 `krnln.fnr`。编译器、授权文件和运行库不随 MIT 源码分发。

```powershell
cd ecosystem/yi-notes
.\serve.ps1
```

打开 <http://127.0.0.1:18765/>。启动脚本先执行幂等迁移，再启动原生程序；数据库默认位于 `storage/notes.sqlite`。终端中 Ctrl+C 停止服务。

自定义端口和数据库：

```powershell
.\serve.ps1 -Port 18770 -Database "C:\Data\my-notes.sqlite"
```

数据库的上级目录须已存在。程序直接报错，不悄悄切换到另一份数据库。

## 从源码构建

在完整 Laravel 易仓库中执行：

```powershell
python tools/prepare.py
```

它把框架 `src/framework` 与本应用 `native` 组合到忽略的 `build/src`，生成 `build/yi-notes.eproject`。用 **TextECode 0.2.4** 还原为易语言工程，再在易语言 5.x 的 32 位控制台工程中编译，将 EXE 放到本应用 `build/yi-notes.exe`。普通编译所需运行库放在同目录；运行目录的上一级必须是本应用目录。

若环境已提供兼容的 `eplc` 命令行编译器，可使用：

```powershell
.\tools\build.ps1 -TextECode "C:\Tools\TextECode.exe" -Compiler "C:\Tools\eplc.exe"
```

本次验收实际使用 TextECode 和 IDE 普通编译。`eplc`、静态编译和官方发行编译器未验证；本机工具来源限制沿用[框架验证说明](../../docs/2026-12-04-验证说明.md)。

## 验证

静态检查不需要 Windows：

```bash
python tools/check.py
node --check web/assets/app.js
```

原生回归须在 Windows 运行，输出目录必须新建，以免触碰已有数据库：

```powershell
python tests/native_regression.py --executable build/yi-notes.exe --output C:\Temp\yi-notes-check\native.json
```

浏览器回归需要空的测试数据库、已运行的原生服务、Node 22+ 和 Chrome；此脚本不提供模拟 API。应在 60 秒外层超时下执行原生测试。

```bash
CHROME_PATH=/usr/bin/google-chrome node tests/browser.mjs http://127.0.0.1:18765 /absolute/external/report-directory
```

接口、数据规则和实测结果见[使用与接口手册](docs/2026-12-04-使用与接口手册.md)；需求与数据流见[产品与实现设计](docs/2026-12-04-产品与实现设计.md)。

## 实测结果

原生回归 25 项、真实浏览器回归 41 项通过；桌面与手机页面性能检查 0 FAIL、0 WARN。

![原生请求耗时](docs/assets/native-request-times.svg)

[完整实测结果与边界](docs/2026-12-04-实测结果.md)。图中为功能回归的逐请求记录，不代表峰值吞吐。

## 数据与使用范围

面向单人、本机使用，默认只监听 `127.0.0.1`，沿用框架同步单线程、短连接实现。没有账号隔离、协同或 TLS，不作为多人公网服务交付。

原生版内容只存于 SQLite，`localStorage` 仅记录主题和选中笔记编号。停止程序后复制 SQLite 文件可完整备份与恢复；JSON 备份可读但本版没有 JSON 导入入口。Markdown 导入导出适合单篇迁移。页面不加载远程字体、脚本或 Markdown 图片。

本项目研究人工智能时代下旧易语言能力的 Web 表现。测试失败与性能局限同样是成果，不能用静态界面或虚构返回代替真实链路。

## 许可

[MIT](../../LICENSE)。第三方 Marked 15.0.12、DOMPurify 3.2.7、Host Grotesk 的原许可证均随 `web/assets` 保存，详见[第三方说明](THIRD-PARTY-NOTICES.md)。易笺为独立生态应用，与 Laravel 官方无隶属或背书关系。
