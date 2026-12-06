"""Verify report integrity and consistency after artifact transfer."""

import hashlib
import json
import sys
from pathlib import Path

from src.analyzer import render_html, summarize


def verify(directory):
    manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
    hashes = manifest['sha256']
    if set(hashes) != {'report.json', 'report.html'}:
        raise ValueError('Неверный список файлов')
    for name, digest in hashes.items():
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f'Нарушена целостность: {name}')
    report = json.loads((directory / 'report.json').read_text(encoding='utf-8'))
    if report['schema_version'] != 1 or not report['files']:
        raise ValueError('Некорректная структура отчёта')
    if report['summary'] != summarize(report['files']):
        raise ValueError('Статистика не соответствует деталям')
    if (directory / 'report.html').read_text(encoding='utf-8') != render_html(report):
        raise ValueError('HTML не соответствует JSON')
    print('Целостность и согласованность отчётов подтверждены')
    print(json.dumps(report['summary'], ensure_ascii=False))


if __name__ == '__main__':
    try:
        verify(Path(sys.argv[1]))
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        raise SystemExit(f'Ошибка проверки: {error}') from error
