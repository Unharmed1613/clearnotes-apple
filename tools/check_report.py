"""usage: check_report.py <report.json> <first|kept> [--ignore keychain]"""
import json, sys
from pathlib import Path

REQUIRED = ('secureContext', 'subtle', 'module', 'font', 'inlineBlocked', 'networkBlocked')


def problems(report, verdict, ignore):
    found = [f'check failed: {c}' for c in REQUIRED if report['checks'].get(c) is not True]
    lost = [l for l in report['lost'] if l not in ignore]
    if lost:
        found.append('lost: ' + ','.join(lost))
    elif report['verdict'] != verdict and not (report['verdict'] == 'lost' and report['lost']):
        found.append(f"verdict is {report['verdict']}, expected {verdict}")
    return found


if __name__ == '__main__':
    data = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    skip = set(sys.argv[4].split(',')) if len(sys.argv) > 4 and sys.argv[3] == '--ignore' else set()
    print(json.dumps(data, indent=2, ensure_ascii=False))
    if bad := problems(data, sys.argv[2], skip):
        raise SystemExit('\n'.join(bad))
