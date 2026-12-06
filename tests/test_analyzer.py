import json
from pathlib import Path

import pytest

from scripts.verify_result import verify
from src.analyzer import analyze, render_html, write_report


def test_counts(tmp_path):
    (tmp_path / 'a.py').write_text('class A:\n    def f(self):\n        return 1\n')
    report = analyze(tmp_path)
    assert report['summary'] == dict(files=1, lines=3, functions=1, classes=1,
                                     issues=0, by_code={})


@pytest.mark.parametrize('source', ['def broken(:\n', 'return 1\n'])
def test_syntax(tmp_path, source):
    (tmp_path / 'bad.py').write_text(source)
    assert analyze(tmp_path)['summary']['by_code'] == {'SYNTAX': 1}


def test_rules(tmp_path):
    (tmp_path / 'a.py').write_text('def f(x):\n    if x and x > 1:\n        eval(x)\n'
                                   '    try:\n        exec(x)\n    except:\n        pass\n')
    report = analyze(tmp_path, 3, 2)
    assert report['summary']['by_code'] == {'LONG': 1, 'COMPLEX': 1, 'DYNAMIC': 2,
                                            'BARE_EXCEPT': 1, 'EMPTY_EXCEPT': 1}


def test_nested_complexity(tmp_path):
    (tmp_path / 'a.py').write_text('def outer():\n    def inner(x):\n        if x:\n'
                                   '            return 1\n        return 0\n    return inner\n')
    issues = analyze(tmp_path, 50, 1)['files'][0]['issues']
    assert len(issues) == 1 and issues[0]['line'] == 2


def test_excluded(tmp_path):
    hidden = tmp_path / '.venv'
    hidden.mkdir()
    (hidden / 'bad.py').write_text('broken!!!')
    (tmp_path / 'ok.py').write_text('x = 1')
    assert analyze(tmp_path)['summary']['files'] == 1


def test_no_execution(tmp_path):
    (tmp_path / 'a.py').write_text('raise RuntimeError("never execute")')
    assert analyze(tmp_path)['summary']['issues'] == 0


def test_invalid_input(tmp_path):
    with pytest.raises(ValueError):
        analyze(tmp_path)
    with pytest.raises(ValueError):
        analyze(tmp_path / 'missing')
    with pytest.raises(ValueError):
        analyze(tmp_path, 0)


def test_html_escaping(tmp_path):
    report = {'summary': {'files': 1, 'lines': 1, 'functions': 0, 'classes': 0,
                          'issues': 0, 'by_code': {}},
              'limits': {'max_lines': 50, 'max_complexity': 10},
              'files': [{'file': '<script>.py', 'lines': 1, 'functions': 0,
                         'classes': 0, 'issues': []}]}
    assert '&lt;script&gt;.py' in render_html(report)
    assert '<script>' not in render_html(report)


def test_artifact(tmp_path):
    (tmp_path / 'a.py').write_text('x = 1')
    output = tmp_path / 'dist'
    write_report(analyze(tmp_path), output)
    verify(output)
    report = json.loads((output / 'report.json').read_text(encoding='utf-8'))
    assert report['summary']['files'] == 1
    (output / 'report.html').write_text('tampered')
    with pytest.raises(ValueError, match='целостность'):
        verify(output)


def test_demo():
    report = analyze(Path('data/demo'))
    assert report['summary']['files'] == 2
    assert report['summary']['by_code'] == {'DYNAMIC': 1, 'EMPTY_EXCEPT': 1}


@pytest.mark.parametrize('body', ['    pass\n', '    pass\n    pass\n'])
def test_empty_except(tmp_path, body):
    (tmp_path / 'example.py').write_text(
        'try:\n    value = 10 / 0\nexcept ZeroDivisionError:\n' + body
    )
    report = analyze(tmp_path)
    assert report['summary']['by_code'] == {'EMPTY_EXCEPT': 1}
    assert report['files'][0]['issues'][0]['line'] == 3


def test_non_empty_except(tmp_path):
    (tmp_path / 'example.py').write_text(
        'try:\n    value = 10 / 0\nexcept ZeroDivisionError:\n    value = 0\n'
    )
    assert analyze(tmp_path)['summary']['issues'] == 0
