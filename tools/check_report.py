"""usage: check_report.py <report.json> <first|kept> [--ignore keychain | --accept-prompt]"""
import json, sys
from pathlib import Path

REQUIRED = ('secureContext', 'subtle', 'module', 'font', 'inlineBlocked', 'networkBlocked')


# Owner decision 2026-12-01: after a Mac update macOS may ask before it releases the keychain entry.
# Without dialogs that shows up as one of these codes. Anything else is a real loss.
PROMPT = ('error -25293', 'error -25308')


def prompted(report):
    return 'keychain' in report['lost'] and report.get('markers', {}).get('keychain') in PROMPT


def problems(report, verdict, ignore, accept_prompt=False):
    if accept_prompt and verdict == 'kept' and prompted(report):
        ignore = ignore | {'keychain'}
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
    accept = sys.argv[3:] == ['--accept-prompt']
    if accept and prompted(data):
        print('::warning title=T5 known and accepted::The Mac keychain entry needs a prompt after an update.')
    if bad := problems(data, sys.argv[2], skip, accept):
        raise SystemExit('\n'.join(bad))
