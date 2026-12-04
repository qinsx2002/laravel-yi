"""组合本仓库的 Laravel 易核心与易笺应用；不复制编译器或修改核心。"""
import json
import shutil
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
FRAMEWORK = APP.parents[1]


def prepare():
    source = APP / "build" / "src"
    if source.exists():
        shutil.rmtree(source)
    shutil.copytree(FRAMEWORK / "src" / "framework", source / "framework")
    shutil.copytree(APP / "native", source / "app")
    project = json.loads((FRAMEWORK / "laravel-yi.eproject").read_text(encoding="utf-8"))
    project.update(Name="易笺 Yi Notes", SourceSet="src", OutFile="yi-notes.exe")
    (APP / "build" / "yi-notes.eproject").write_text(
        json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Prepared {len(list(source.rglob('*.ecode')))} native files in {source}")


if __name__ == "__main__":
    prepare()
