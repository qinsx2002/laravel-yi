"""显式构建 GitHub Pages 浏览器演示，复用原生工作台，不改变原生 API。"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'ecosystem/yi-notes'
OUTPUT = ROOT / 'public/docs/demo/yi-notes'


def replace(path, original, replacement):
    text = path.read_text(encoding='utf-8')
    if original not in text:
        raise ValueError(f'Demo build expected text missing in {path.name}: {original}')
    path.write_text(text.replace(original, replacement), encoding='utf-8')


def build_demo():
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    shutil.copytree(APP / 'web', OUTPUT)
    assets = OUTPUT / 'assets'
    shutil.copyfile(assets / 'api.js', assets / 'native-api.js')
    for source, target in [('api.js', 'api.js'), ('storage.js', 'demo-storage.js'),
                           ('seed.js', 'demo-seed.js'), ('controls.js', 'demo-controls.js'), ('demo.css', 'demo.css')]:
        shutil.copyfile(APP / 'demo' / source, assets / target)
    transform_assets(assets)
    transform_page(OUTPUT / 'index.html')
    print(f'Built browser demo: {OUTPUT}')


def transform_assets(assets):
    replace(assets / 'workspace.css', "url('/assets/", "url('./")
    replacements = {'src="/assets/': 'src="./assets/', '本机知识工作台': '浏览器演示空间',
                    '本机存储': '仅此浏览器保存', '本机 SQLite': '浏览器 IndexedDB',
                    'Laravel 易驱动': '原生版使用手册', '工作台连接中断': '浏览器存储不可用'}
    for original, replacement in replacements.items():
        replace(assets / 'render.js', original, replacement)
    replace(assets / 'workspace.js', "import { starterNotes } from './markdown.js';",
            "import { starterNotesForDemo as starterNotes } from './demo-seed.js';")
    replace(assets / 'workspace.js', '笔记已保存到本机', '笔记已保存到此浏览器')
    replace(assets / 'workspace.js', "'yi-notes-", "'yi-notes-demo-")
    replace(assets / 'render.js', 'https://qinsx2002.github.io/laravel-yi/"',
            'https://qinsx2002.github.io/laravel-yi/yi-notes.html"')
    with (assets / 'app.js').open('a', encoding='utf-8') as target:
        target.write("\nroot.dataset.panel = 'editor';\ndocument.addEventListener('yi-notes-demo-reset', () => {\n"
                     "  workspace.change({ dirty: false, selected: null, draft: null, view: 'all', notebook: null, query: '', mode: 'preview' });\n"
                     "  localStorage.removeItem('yi-notes-demo-selected');\n"
                     "  root.dataset.panel = 'editor';\n  void workspace.refresh();\n});\n")


def transform_page(page):
    replace(page, '/assets/', './assets/')
    replace(page, '<title>易笺 · 个人知识工作台</title>', '<title>易笺 Yi Notes · 在线演示</title>')
    replace(page, '笔记存储在本机 SQLite 中。', '演示笔记仅保存在当前浏览器中。')
    replace(page, '</head>', '  <link rel="stylesheet" href="./assets/demo.css">\n'
            '  <script type="module" src="./assets/demo-controls.js"></script>\n</head>')
    replace(page, '<body>', '<body>\n<aside class="yi-notes-demo-bar" aria-label="在线演示说明">'
            '<strong class="yi-notes-demo-label">在线演示</strong>'
            '<span>内容仅保存在此浏览器 · 未运行易语言后端</span>'
            '<nav aria-label="演示操作"><a href="../../yi-notes.html">使用手册</a>'
            '<button type="button" data-demo-reset>恢复演示</button></nav>'
            '<p id="yi-notes-demo-error" role="alert" hidden></p></aside>')


if __name__ == '__main__':
    build_demo()
