"""使用原生回归的逐请求记录绘图，并生成可离线阅读的 HTML 验收报告。"""
import argparse
import base64
import html
import json
import statistics
from pathlib import Path

APP = Path(__file__).resolve().parents[1]


def draw(native, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    records = native['timings']
    groups = [
        ('Create document', [r['elapsed_ms'] for r in records if r['method'] == 'POST' and r['status'] == 201]),
        ('Conflict response', [r['elapsed_ms'] for r in records if r['method'] == 'PUT' and r['status'] == 409]),
        ('List with long text', [r['elapsed_ms'] for r in records if r['method'] == 'GET' and r['response_bytes'] > 20000]),
        ('Save ~59.6 KB form', [r['elapsed_ms'] for r in records if r['method'] == 'PUT' and r['status'] == 200]),
    ]
    figure, axes = plt.subplots(figsize=(10, 3.8), layout='constrained')
    values = [statistics.median(v) for _, v in groups]
    axes.barh([k for k, _ in groups], values, color=['#a3a39c'] * 3 + ['#d92b21'], height=.5)
    axes.invert_yaxis()
    axes.set_xlabel('Median request time (ms) · local Windows / native E language / SQLite')
    axes.set_title('Yi Notes: real requests from the regression run', loc='left', pad=20)
    axes.set_xlim(0, max(values) * 1.25)
    axes.spines[['top', 'right', 'left']].set_visible(False)
    axes.tick_params(axis='y', length=0)
    for index, value in enumerate(values):
        axes.text(value + max(values) * .02, index, f'{value:.1f} ms (n={len(groups[index][1])})', va='center', fontsize=10)
    figure.savefig(output / '原生请求耗时.svg')
    svg = output / '原生请求耗时.svg'
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines()) + '\n')
    figure.savefig(output / '原生请求耗时.png', dpi=150)
    plt.close(figure)
    return dict(zip((k for k, _ in groups), values))


def embedded(path):
    media = 'image/svg+xml' if path.suffix == '.svg' else 'image/png'
    return f'<img src="data:{media};base64,{base64.b64encode(path.read_bytes()).decode()}" alt="{html.escape(path.stem)}">'


def build_report(output, timings):
    native = json.loads((output / '原生回归.json').read_text())
    browser = json.loads((output / '浏览器回归.json').read_text())
    perf = json.loads((output / '页面性能.json').read_text())
    checks = ''.join(f'<li>{html.escape(name)}</li>' for name in native['checks'] + browser['checks'])
    rows = ''.join(f'<tr><td>{html.escape(name)}</td><td>{value:.2f} ms</td></tr>' for name, value in timings.items())
    failures = [r for size in perf['results'] for r in size['rows'] if r['verdict'] == 'FAIL']
    passed = native['passed'] and browser['passed'] and not failures
    page = f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>易笺 Web MVP 验收</title>
<style>body{{font:16px/1.9 system-ui,sans-serif;color:#242422;background:#f7f7f5;margin:0}}main{{max-width:1120px;margin:auto;padding:48px 24px}}h1,h2{{font-weight:600}}h1{{font-size:36px}}h2{{margin-top:48px}}img{{max-width:100%;height:auto;border:1px solid #e8e8e4;border-radius:8px;background:white;margin:20px 0}}table{{width:100%;border-collapse:collapse;background:white}}td,th{{border-bottom:1px solid #ddd;padding:12px;text-align:left}}.status{{border-left:4px solid #d92b21;padding:16px 24px;background:white}}code{{background:#eee;padding:3px 6px}}a{{color:#c82b23}}li{{margin-bottom:8px}}.mobile{{max-width:390px}}</style><main>
<p>Laravel 易生态 · 2026-12-04 · MIT</p><h1>易笺 Web MVP 验收</h1><div class="status">结论：{'通过' if passed else '未通过'}。真实原生回归 {len(native['checks'])} 项，真实浏览器回归 {len(browser['checks'])} 项；页面性能检查 {'0 FAIL' if not failures else '存在失败'}。源码位于 ecosystem/yi-notes。</div>
<p>一个易语言 EXE 直接提供工作台、API 与 SQLite 存储。完成 Markdown 写作、搜索、分组、置顶、归档、回收站、版本冲突、导入导出和真实笔记分布图。实际运行无需 Node/Python 服务。</p>
<h2>产品界面</h2>{embedded(output / '工作台-1440.png')}<div class="mobile">{embedded(output / '工作台-390.png')}</div>
<h2>真实请求耗时</h2><p>这是同一次功能回归中的逐请求记录，按类别取中位数，并非 k6 压测或跨框架性能排名。环境为 Windows 10、易语言 5.93 x86、SQLite 3.51.1，单线程短连接。长正文请求约 59.6 KB，包含中文、emoji 和换行。</p>{embedded(output / '原生请求耗时.svg')}<table><tr><th>请求</th><th>中位耗时</th></tr>{rows}</table>
<h2>页面性能与布局</h2><p>单个无头 Chrome、CPU 渲染，桌面 1440 与手机 390，各 3 次加载；详见页面性能.json。五档布局为 1440 / 1024 / 820 / 768 / 390px，均无横向溢出，阅读正文和保存按钮可见。页面为应用工作台，没有营销页的 hero、section 或 .wrap；Taste 通用布局检查因此给出 no .wrap，不计作通过，采用实际应用布局断言和截图验收。</p>
<h2>回归覆盖</h2><ul>{checks}</ul>
<h2>发现并修复的问题</h2><p>首轮长正文超过 5 秒超时，保留原始失败记录；按字段读取并改用预分配字节缓冲区解码，去除整份表单反复解码。易语言空文本指针会绑定为 SQL NULL，改为显式非空缓冲区绑定空文本。修复了新建笔记刷新后的选中恢复。测试工具还修正导航等待与下载完成等待，避免在页面未加载或文件未写完时错误判断。</p>
<h2>验证边界</h2><p>本次真实验证 TextECode 0.2.4 与 IDE 普通编译。工具来源沿用框架已有本机镜像限制，不代表官方发行编译器、静态编译、eplc 或其他 Windows 版本兼容性已验证；不发布编译器、运行库和授权文件。无账号、多用户、附件、TLS。JSON 备份本版没有恢复界面，完整恢复需在停止程序后替换 SQLite。</p>
<p>没有修改框架生产源码。原框架性能排名保持原始测量口径，易笺请求耗时不替换框架压测数据。所有本轮临时原生服务、IDE 与 Chrome 在交付前关闭。</p>
</main></html>'''
    (output / '2026-12-04-易笺WebMVP验收.html').write_text(page, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    options = parser.parse_args()
    native = json.loads((options.output / '原生回归.json').read_text())
    timings = draw(native, options.output)
    build_report(options.output, timings)
    print(json.dumps(timings, ensure_ascii=False))


if __name__ == '__main__':
    main()
