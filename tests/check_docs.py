"""验证生成文档的章节、全部本地链接、锚点和搜索索引。"""

import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "public/docs"


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids, self.references, self.failures = set(), [], []
        self.headings = self.current = 0
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        identifier = values.get("id")
        if identifier in self.ids:
            self.failures.append(f"Duplicate id: {identifier}")
        if identifier:
            self.ids.add(identifier)
        self.headings += tag == "h1"
        self.current += values.get("aria-current") == "page"
        for attribute in ("href", "src"):
            if attribute in values:
                self.references.append(values[attribute])


def check_links(path, document, documents):
    failures = []
    for reference in document.references:
        url = urlsplit(reference)
        if url.scheme or url.netloc:
            continue
        target = (path.parent / unquote(url.path)).resolve() if url.path else path
        if not target.is_file():
            failures.append(f"{path.name}: missing {reference}")
        elif url.fragment and (target not in documents or unquote(url.fragment) not in documents[target].ids):
            failures.append(f"{path.name}: missing anchor {reference}")
    return failures


def check():
    groups = json.loads((ROOT / "docs/manual/navigation.json").read_text(encoding="utf-8"))
    expected = {page[0] + ".html" for group in groups for page in group["pages"]}
    files = sorted(SITE.glob("*.html"))
    documents = {path: Document(path.read_text(encoding="utf-8")) for path in files}
    failures = []
    if {path.name for path in files} != expected | {"index.html"}:
        failures.append("Generated chapter set differs from navigation")
    for path, document in documents.items():
        failures.extend(f"{path.name}: {error}" for error in document.failures)
        failures.extend(check_links(path, document, documents))
        if document.headings != 1 or document.current != 1:
            failures.append(f"{path.name}: expected one h1 and one active chapter")
    source = (SITE / "assets/search-index.js").read_text(encoding="utf-8")
    index = json.loads(source.removeprefix("window.LARAVEL_YI_SEARCH=").rstrip(";\n"))
    if {page["url"] for page in index} != expected or len(index) != len(expected):
        failures.append("Search index differs from navigation")
    return {"passed": not failures, "chapters": len(expected), "html_pages": len(files),
            "local_references": sum(len(doc.references) for doc in documents.values()), "failures": failures}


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
