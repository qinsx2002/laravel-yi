"""复用项目工程质量检查，核对应用源码和静态资源；不代替原生测试。"""
import argparse
import json
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP.parents[1] / 'tools'))
from check_source import inspect_blocks, inspect_functions


def check():
    errors, functions = [], []
    sources = list((APP / 'native').glob('*.ecode'))
    for source in sources:
        lines = source.read_text(encoding='utf-8').splitlines()
        metrics, failures = inspect_functions(source, lines)
        functions.extend(metrics)
        errors.extend(failures + inspect_blocks(source, lines))
        if len(lines) > 500:
            errors.append(f'{source.name}: file exceeds 500 lines')
    assets = list((APP / 'web/assets').glob('*.js')) + [APP / 'web/assets/workspace.css',
              APP / 'web/assets/brand.svg', APP / 'web/assets/host-grotesk.ttf']
    routes = (APP / 'native/应用.ecode').read_text()
    for asset in assets:
        if f'/assets/{asset.name}' not in routes:
            errors.append(f'Missing static route: {asset.name}')
    for name in ['marked-LICENSE.md', 'dompurify-LICENSE', 'host-grotesk-OFL.txt']:
        if not (APP / 'web/assets' / name).is_file():
            errors.append(f'Missing license: {name}')
    return {'passed': not errors, 'native_files': len(sources), 'functions': len(functions),
            'max_function_lines': max(f['lines'] for f in functions),
            'max_complexity': max(f['complexity'] for f in functions), 'failures': errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    options = parser.parse_args()
    result = check()
    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)
    if options.output:
        options.output.write_text(text, encoding='utf-8')
    raise SystemExit(0 if result['passed'] else 1)


if __name__ == '__main__':
    main()
