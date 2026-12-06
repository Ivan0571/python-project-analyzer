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


def add_issue(result, code, line, message):
    result['issues'].append({'code': code, 'line': line, 'message': message})


def parse_source(path, name, result):
    """Read and validate source without executing it."""
    try:
        if path.stat().st_size > MAX_BYTES:
            add_issue(result, 'READ', 1, 'Файл превышает лимит 2 МБ')
            return None
        with tokenize.open(path) as source:
            text = source.read()
        result['lines'] = len(text.splitlines())
        tree = ast.parse(text, filename=name)
        compile(tree, name, 'exec')
        return tree
    except SyntaxError as error:
        add_issue(result, 'SYNTAX', error.lineno or 1, error.msg)
    except (OSError, UnicodeError, LookupError) as error:
        add_issue(result, 'READ', 1, str(error))
    return None


def analyze_function(node, result, max_lines, max_complexity):
    result['functions'] += 1
    length = node.end_lineno - node.lineno + 1
    complexity = FunctionComplexity()
    for statement in node.body:
        complexity.visit(statement)
    if length > max_lines:
        add_issue(result, 'LONG', node.lineno,
                  f'{node.name}: {length} строк (лимит {max_lines})')
    if complexity.value > max_complexity:
        add_issue(result, 'COMPLEX', node.lineno,
                  f'{node.name}: сложность {complexity.value} (лимит {max_complexity})')


def analyze_call(node, result):
    if isinstance(node.func, ast.Name) and node.func.id in {'eval', 'exec'}:
        add_issue(result, 'DYNAMIC', node.lineno,
                  f'Проверьте использование {node.func.id}()')


def analyze_exception(node, result):
    if node.type is None:
        add_issue(result, 'BARE_EXCEPT', node.lineno,
                  'Обработчик перехватывает все исключения')
    if all(isinstance(statement, ast.Pass) for statement in node.body):
        add_issue(result, 'EMPTY_EXCEPT', node.lineno,
                  'Обработчик исключения не выполняет никаких действий')


def analyze_file(path, name, max_lines, max_complexity):
    result = {'file': name, 'lines': 0, 'functions': 0, 'classes': 0, 'issues': []}
    tree = parse_source(path, name, result)
    if tree is None:
        return result
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            result['classes'] += 1
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            analyze_function(node, result, max_lines, max_complexity)
        elif isinstance(node, ast.Call):
            analyze_call(node, result)
        elif isinstance(node, ast.ExceptHandler):
            analyze_exception(node, result)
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


def esc(value):
    return html.escape(str(value))


def render_cards(summary):
    labels = {'files': 'Файлы', 'lines': 'Строки', 'functions': 'Функции',
              'classes': 'Классы', 'issues': 'Замечания'}
    return ''.join(f'<div class="metric">{label}<b>{summary[key]}</b></div>'
                   for key, label in labels.items())


def render_bars(counts):
    if not counts:
        return '<p>Замечаний нет.</p>'
    maximum = max(counts.values())
    return ''.join(f'<div>{esc(code)} <progress value="{count}" max="{maximum}">'
                   f'</progress> {count}</div>' for code, count in sorted(counts.items()))


def render_rows(files):
    rows = []
    for file in files:
        details = '<br>'.join(f'{esc(i["code"])} · строка {i["line"]}: {esc(i["message"])}'
                              for i in file['issues']) or 'Нет замечаний'
        rows.append(f'<tr><td>{esc(file["file"])}</td><td>{file["lines"]}</td>'
                    f'<td>{file["functions"]}</td><td>{file["classes"]}</td><td>{details}</td></tr>')
    return ''.join(rows)


def render_html(report):
    template = Path(__file__).with_name('report_template.html').read_text(encoding='utf-8')
    return template.format(cards=render_cards(report['summary']),
                           bars=render_bars(report['summary']['by_code']),
                           rows=render_rows(report['files']),
                           max_lines=report['limits']['max_lines'],
                           max_complexity=report['limits']['max_complexity'])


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


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=Path('dist'))
    parser.add_argument('--max-lines', type=int, default=50)
    parser.add_argument('--max-complexity', type=int, default=10)
    return parser


def main():
    parser = build_parser()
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
