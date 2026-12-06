"""Static Python analysis without importing or executing target code."""

import argparse
import ast
import hashlib
import html
import json
import tokenize
from pathlib import Path

EXCLUDED = {'.git', '.venv', 'venv', '__pycache__', 'dist', 'build', 'node_modules'}
MAX_BYTES = 2_000_000


class FunctionComplexity(ast.NodeVisitor):
    """Approximate cyclomatic complexity, excluding nested scopes."""

    def __init__(self):
        self.value = 1

    def generic_visit(self, node):
        if isinstance(node, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.IfExp,
                             ast.ExceptHandler, ast.comprehension)):
            self.value += 1
        if isinstance(node, ast.BoolOp):
            self.value += len(node.values) - 1
        if isinstance(node, ast.comprehension):
            self.value += len(node.ifs)
        if isinstance(node, ast.Match):
            self.value += max(0, len(node.cases) - 1)
            self.value += sum(case.guard is not None for case in node.cases)
        super().generic_visit(node)

    def visit_FunctionDef(self, node):
        pass

    visit_AsyncFunctionDef = visit_FunctionDef
    visit_ClassDef = visit_FunctionDef
    visit_Lambda = visit_FunctionDef


def analyze_file(path, name, max_lines, max_complexity):
    result = {'file': name, 'lines': 0, 'functions': 0, 'classes': 0, 'issues': []}

    def issue(code, line, message):
        result['issues'].append({'code': code, 'line': line, 'message': message})

    try:
        if path.stat().st_size > MAX_BYTES:
            issue('READ', 1, 'Файл превышает лимит 2 МБ')
            return result
        with tokenize.open(path) as source:
            text = source.read()
        result['lines'] = len(text.splitlines())
        tree = ast.parse(text, filename=name)
        compile(tree, name, 'exec')  # Validate context; never execute code.
    except SyntaxError as error:
        issue('SYNTAX', error.lineno or 1, error.msg)
        return result
    except (OSError, UnicodeError, LookupError) as error:
        issue('READ', 1, str(error))
        return result

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            result['classes'] += 1
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            result['functions'] += 1
            length = node.end_lineno - node.lineno + 1
            complexity = FunctionComplexity()
            for statement in node.body:
                complexity.visit(statement)
            if length > max_lines:
                issue('LONG', node.lineno, f'{node.name}: {length} строк (лимит {max_lines})')
            if complexity.value > max_complexity:
                issue('COMPLEX', node.lineno,
                      f'{node.name}: сложность {complexity.value} (лимит {max_complexity})')
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in {'eval', 'exec'}:
                issue('DYNAMIC', node.lineno, f'Проверьте использование {node.func.id}()')
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            issue('BARE_EXCEPT', node.lineno, 'Обработчик перехватывает все исключения')
    result['issues'].sort(key=lambda item: (item['line'], item['code']))
    return result


def summarize(files):
    counts = {}
    for file in files:
        for issue in file['issues']:
            code = issue['code']
            counts[code] = counts.get(code, 0) + 1
    return {'files': len(files), **{key: sum(f[key] for f in files)
            for key in ('lines', 'functions', 'classes')}, 'issues': sum(counts.values()),
            'by_code': counts}


def analyze(root, max_lines=50, max_complexity=10):
    if not root.is_dir():
        raise ValueError(f'Каталог не существует: {root}')
    if min(max_lines, max_complexity) < 1:
        raise ValueError('Лимиты должны быть положительными')
    files = []
    for path in sorted(root.rglob('*.py')):
        relative = path.relative_to(root)
        if EXCLUDED.intersection(relative.parts) or path.is_symlink() or not path.is_file():
            continue
        if not path.resolve().is_relative_to(root.resolve()):
            continue
        files.append(analyze_file(path, relative.as_posix(), max_lines, max_complexity))
    if not files:
        raise ValueError('Python-файлы не найдены')
    return {'schema_version': 1, 'limits': {'max_lines': max_lines,
            'max_complexity': max_complexity}, 'summary': summarize(files), 'files': files}


def render_html(report):
    def esc(value):
        return html.escape(str(value))
    summary = report['summary']
    labels = {'files': 'Файлы', 'lines': 'Строки', 'functions': 'Функции',
              'classes': 'Классы', 'issues': 'Замечания'}
    cards = ''.join(f'<div class="metric">{label}<b>{summary[key]}</b></div>'
                    for key, label in labels.items())
    counts = summary['by_code']
    bars = ''.join(f'<div>{esc(code)} <progress value="{count}" max="{max(counts.values())}"></progress> {count}</div>'
                   for code, count in sorted(counts.items())) or '<p>Замечаний нет.</p>'
    rows = []
    for file in report['files']:
        details = '<br>'.join(f'{esc(i["code"])} · строка {i["line"]}: {esc(i["message"])}'
                              for i in file['issues']) or 'Нет замечаний'
        rows.append(f'<tr><td>{esc(file["file"])}</td><td>{file["lines"]}</td>'
                    f'<td>{file["functions"]}</td><td>{file["classes"]}</td><td>{details}</td></tr>')
    return f'''<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Python Project Analyzer</title><style>
body{{font:16px system-ui;color:#172638;background:#f4f7fa;margin:0}}main{{max-width:1100px;margin:auto;padding:32px}}
header{{border-bottom:3px solid #197d83}}.metrics{{display:flex;flex-wrap:wrap;gap:12px;margin:24px 0}}
.metric{{background:white;padding:18px;border-radius:10px;flex:1;min-width:100px}}b{{display:block;font-size:30px;color:#197d83}}
section{{background:white;padding:20px;margin:20px 0;border-radius:10px;overflow:auto}}table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:12px;border-bottom:1px solid #ddd;vertical-align:top}}progress{{accent-color:#197d83}}small{{color:#52657a}}
</style></head><body><main><header><h1>Python Project Analyzer</h1><p>Статический анализ исходного кода</p></header>
<div class="metrics">{cards}</div><section><h2>Типы замечаний</h2>{bars}</section>
<section><h2>Результаты по файлам</h2><table><thead><tr><th>Файл</th><th>Строки</th><th>Функции</th><th>Классы</th><th>Диагностика</th></tr></thead><tbody>{''.join(rows)}</tbody></table></section>
<small>Лимиты: {report['limits']['max_lines']} строк на функцию, сложность {report['limits']['max_complexity']}. Замечания требуют ручной оценки; это не аудит безопасности.</small></main></body></html>'''


def write_report(report, output):
    output.mkdir(parents=True, exist_ok=True)
    files = {'report.json': json.dumps(report, ensure_ascii=False, indent=2) + '\n',
             'report.html': render_html(report)}
    hashes = {}
    for name, content in files.items():
        data = content.encode('utf-8')
        (output / name).write_bytes(data)
        hashes[name] = hashlib.sha256(data).hexdigest()
    (output / 'manifest.json').write_text(json.dumps({'sha256': hashes}, indent=2), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=Path('dist'))
    parser.add_argument('--max-lines', type=int, default=50)
    parser.add_argument('--max-complexity', type=int, default=10)
    args = parser.parse_args()
    try:
        report = analyze(args.input, args.max_lines, args.max_complexity)
        write_report(report, args.output)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(report['summary'], ensure_ascii=False, indent=2))
    print(f'Отчёты: {args.output}')


if __name__ == '__main__':
    main()
