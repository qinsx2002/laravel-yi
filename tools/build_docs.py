"""从版本化 Markdown 构建可离线阅读的 Laravel 风格文档站。"""

import html
import json
import re
import shutil
from pathlib import Path
from string import Template

from markdown_it import MarkdownIt
from build_demo import build_demo

ROOT = Path(__file__).resolve().parents[1]
MANUAL = ROOT / "docs/manual"
OUTPUT = ROOT / "public/docs"
ASSETS = ROOT / "tools/docs"
BENCHMARKS = ROOT / "tests/data/laravel_rust_public_benchmarks.json"


def heading_ids(tokens):
    headings, seen = [], {}
    for index, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        title = tokens[index + 1].content
        base = re.sub(r"[^\w\u4e00-\u9fff]+", "-", title).strip("-").lower()
        seen[base] = seen.get(base, 0) + 1
        identifier = base if seen[base] == 1 else f"{base}-{seen[base]}"
        token.attrSet("id", identifier)
        if token.tag != "h1":
            headings.append((token.tag, title, identifier))
    return headings


def code_block(tokens, index, options, env):
    token = tokens[index]
    language = token.info.strip() or "text"
    return ('<div class="documentation-codeblock"><span class="documentation-code-language">'
            + html.escape(language) + '</span><button class="documentation-copy" type="button" '
            'aria-label="复制代码">复制</button><pre><code>' + html.escape(token.content) + '</code></pre></div>')


def render_markdown(content):
    renderer = MarkdownIt("commonmark", {"html": False}).enable("table")
    renderer.renderer.rules["fence"] = code_block
    tokens = renderer.parse(content)
    headings = heading_ids(tokens)
    article = renderer.renderer.render(tokens, renderer.options, {})
    article = article.replace("<table>", '<div class="documentation-table-wrap"><table>').replace("</table>", "</table></div>")
    article = re.sub(r'<h([123]) id="([^"]+)">([^<]+)</h\1>',
                     r'<h\1 id="\2"><a href="#\2">\3</a></h\1>', article)
    return article, headings


def sidebar(groups, active):
    blocks = []
    for group in groups:
        links = []
        for slug, title, _ in group["pages"]:
            current = ' aria-current="page"' if slug == active else ""
            links.append(f'<a href="{slug}.html"{current}>{html.escape(title)}</a>')
        blocks.append('<section class="documentation-sidebar-group"><h2>' + html.escape(group["title"])
                      + '</h2>' + ''.join(links) + '</section>')
    return ''.join(blocks)


def page_data(groups):
    pages = []
    for group in groups:
        for slug, title, filename in group["pages"]:
            content = (MANUAL / filename).read_text(encoding="utf-8")
            paragraph = next(line for line in content.splitlines() if line and not line.startswith(("#", "-", ">", "`")))
            pages.append({"slug": slug, "title": title, "group": group["title"],
                          "description": paragraph, "content": content})
    return pages


def pagination(pages, index):
    links = []
    for offset, label, css in ((-1, "上一章", ""), (1, "下一章", "documentation-pagination-next")):
        adjacent = index + offset
        if adjacent < 0 or adjacent >= len(pages):
            continue
        page = pages[adjacent]
        links.append(f'<a class="{css}" href="{page["slug"]}.html"><span>{label}</span>{html.escape(page["title"])}</a>')
    return ''.join(links)


def build():
    groups = json.loads((MANUAL / "navigation.json").read_text(encoding="utf-8"))
    pages = page_data(groups)
    template = Template((ASSETS / "template.html").read_text(encoding="utf-8"))
    assets_out = OUTPUT / "assets"
    assets_out.mkdir(parents=True, exist_ok=True)
    for name in ("documentation.css", "documentation.js"):
        shutil.copyfile(ASSETS / name, assets_out / name)
    shutil.copyfile(BENCHMARKS, assets_out / BENCHMARKS.name)
    shutil.copyfile(ROOT / "tests/data/framework_performance_ranking.json",
                    assets_out / "framework_performance_ranking.json")
    shutil.copytree(ROOT / "assets/performance", assets_out / "performance", dirs_exist_ok=True)
    shutil.copytree(ROOT / "tests/data/native-benchmark-2026-12-04",
                    assets_out / "native-benchmark-2026-12-04", dirs_exist_ok=True)
    shutil.copytree(ROOT / "ecosystem/yi-notes/docs/assets",
                    assets_out / "yi-notes", dirs_exist_ok=True)
    for index, page in enumerate(pages):
        article, headings = render_markdown(page["content"])
        toc = ''.join(f'<a class="documentation-toc-{tag}" href="#{identifier}">{html.escape(title)}</a>'
                      for tag, title, identifier in headings)
        result = template.substitute(title=html.escape(page["title"]), group=html.escape(page["group"]),
                                     description=html.escape(page["description"], quote=True), article=article,
                                     navigation=sidebar(groups, page["slug"]), toc=toc,
                                     pagination=pagination(pages, index))
        (OUTPUT / (page["slug"] + ".html")).write_text(result, encoding="utf-8")
    shutil.copyfile(OUTPUT / "installation.html", OUTPUT / "index.html")
    search = [{"title": p["title"], "url": p["slug"] + ".html", "description": p["description"],
               "text": p["title"] + " " + p["content"]} for p in pages]
    (assets_out / "search-index.js").write_text("window.LARAVEL_YI_SEARCH=" + json.dumps(search, ensure_ascii=False) + ";\n", encoding="utf-8")
    build_demo()
    print(json.dumps({"pages": len(pages), "output": str(OUTPUT)}, ensure_ascii=False))


if __name__ == "__main__":
    build()
