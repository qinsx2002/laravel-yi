# 参与 Laravel 易

Laravel 易是一个用于测量与讨论的独立实验项目：它探寻在易语言、Windows 32 位、同步 Winsock 与 SQLite 约束下，Laravel 风格请求链能做到什么，以及性能会在哪些地方变差。数据和失败同样是项目结果。

## 复现检查

提交代码前请根据改动运行源码检查、上游语法解析、对应原生回归和文档检查。易语言行为变化需要在原生 Windows exe 上复测；只通过 PHP、Rust、Python 参考实现或语法检查不算通过。

完整的真实程序回归：

```powershell
.\tools\verify_native.ps1 -Python python -OutputDirectory "C:\Temp\laravel-yi-tests"
```

性能测量会运行多个易语言服务实例并产生流量，请在空闲的隔离 Windows 环境执行。命令会自行生成 SQLite 基准库，不会连接开发库：

```powershell
python -m pip install -r requirements-dev.txt -r requirements-benchmark.txt
$env:PYTHONUTF8 = "1"
python .\tests\benchmark_native.py `
  --executable .\build\laravel-yi.exe `
  --output C:\Temp\laravel-yi-benchmark `
  --dataset-sizes 0,100,1000 `
  --concurrency 1,4,8 `
  --duration-seconds 2 `
  --repetitions 3
python .\tools\plot_performance.py `
  --input C:\Temp\laravel-yi-benchmark\benchmark.json `
  --output C:\Temp\laravel-yi-benchmark
```

报告至少保留 `benchmark.json`、CSV、运行元数据、生成图表及控制台错误。不要手工删除失败点或只引用最好的一次。跨机器、编译器、操作系统或构建类型比较时，分别记录硬件、工具链、运行库、测量命令与版本；没有同机、同负载的 Laravel Rust 实测数据时，不得写相对性能结论。

## 数据安全与报告

测试使用独立临时数据库，测试程序结束会停止其启动的服务并清理临时数据。任何测试失败都要保留原始响应、异常、命令退出码和数据库状态，不能改为固定通过输出。

代码与随仓库保留的语法文件按各自许可证分发。新的第三方代码、字体、图片、编译产物或运行库必须先核对许可，并更新 `THIRD-PARTY-NOTICES.md`。不要把编译器、授权、`.fnr` 或 Windows DLL 加入项目仓库。

目前仓库还没有确定的 GitHub issue、PR 模板、维护人地址和版本发布策略；公开仓库前应由维护人补上合适的联络与协作方式。
