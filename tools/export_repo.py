"""Copies the allowlisted part of Apple/ into the public repo folder. Never pushes."""
import re, shutil, sys
from pathlib import Path

FORBIDDEN = re.compile(r'(^|/)(\.codex|\.claude|backups?|keys?|node_modules|__pycache__)(/|$)'
                       r'|(^|/)TODO\.md$|\.(p12|pem|key|jks|keystore|env|bak|mobileprovision)$', re.I)
SECRETS = {
    'private key': rb'BEGIN [A-Z ]*PRIVATE KEY',
    'github token': rb'gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}',
    'supabase secret': rb'sb_secret_[A-Za-z0-9_-]{16,}',
    'service role': rb'service' rb'_role',
    'paddle key': rb'pdl_(live_|sdbx_)?apikey_[A-Za-z0-9_]{16,}',
    'mollie key': rb'\b(live|test)_[A-Za-z0-9]{28,}\b',
}


def select(root, patterns):
    files = set()
    for pattern in patterns:
        found = [p for p in root.glob(pattern) if p.is_file()]
        if not found:
            raise SystemExit(f'allowlist pattern matches nothing: {pattern}')
        files.update(p for p in found if '__pycache__' not in p.parts)
    return sorted(files)


def scan(data):
    return [name for name, pattern in SECRETS.items() if re.search(pattern, data)]


def export(root, dest):
    root, dest = Path(root), Path(dest)
    lines = (root / 'tools/allowlist.txt').read_text(encoding='utf-8').splitlines()
    files = select(root, [l.strip() for l in lines if l.strip() and not l.startswith('#')])
    names = [p.relative_to(root).as_posix() for p in files]
    problems = [f'forbidden path: {n}' for n in names if FORBIDDEN.search(n)]
    for path, name in zip(files, names):
        # The scanner and its test contain the patterns themselves.
        if name not in ('tools/export_repo.py', 'tools/tests/test_export_repo.py'):
            problems += [f'{hit}: {name}' for hit in scan(path.read_bytes())]
    if problems:
        raise SystemExit('export stopped:\n' + '\n'.join(problems))
    if dest.exists() and any(dest.iterdir()) and not (dest / '.git').exists():
        raise SystemExit(f'{dest} is not empty and not a git repo; refusing to clean it')
    dest.mkdir(parents=True, exist_ok=True)
    for entry in dest.iterdir():
        if entry.name != '.git':
            shutil.rmtree(entry) if entry.is_dir() else entry.unlink()
    for path, name in zip(files, names):
        (dest / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest / name)
    return names


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: export_repo.py <Apple> <dest>')
    print('\n'.join(export(sys.argv[1], sys.argv[2])))
