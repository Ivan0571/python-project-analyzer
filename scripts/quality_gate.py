"""Run independent checks and preserve every exit code."""

import json
import subprocess
import sys
from pathlib import Path

CHECKS = [
    ('lint', ['-m', 'ruff', 'check', 'src', 'scripts', 'tests']),
    ('tests-and-coverage', ['-m', 'coverage', 'run', '--source=src', '-m', 'pytest', '-v']),
    ('coverage-threshold', ['-m', 'coverage', 'report', '--fail-under=75']),
    ('hygiene', ['scripts/repo_hygiene.py']),
    ('ai-declaration', ['scripts/check_ai_declaration.py']),
]


def main():
    results = []
    Path('.coverage').unlink(missing_ok=True)
    for title, args in CHECKS:
        command = [sys.executable, *args]
        print(f'\n===== {title}: {" ".join(command)} =====', flush=True)
        status = subprocess.run(command, check=False).returncode
        results.append({'check': title, 'exit_code': status})
        print(f'{title}: exit_code={status}', flush=True)
    failed = any(item['exit_code'] for item in results)
    output = Path('reports/quality.json')
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps({'status': 'FAIL' if failed else 'PASS', 'checks': results},
                                 indent=2), encoding='utf-8')
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
