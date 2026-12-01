"""Checks unsigned IPAs and writes the AltStore source from what is really inside them."""
import json, plistlib, re, sys, zipfile
from pathlib import Path


def inspect(ipa):
    with zipfile.ZipFile(ipa) as z:
        names = z.namelist()
        plists = [n for n in names if re.fullmatch(r'Payload/[^/]+\.app/Info\.plist', n)]
        if len(plists) != 1:
            raise SystemExit(f'{ipa}: expected one app, found {len(plists)}')
        info = plistlib.loads(z.read(plists[0]))
    for bad in ('/PlugIns/', '/Extensions/', 'embedded.mobileprovision', 'archived-expanded-entitlements'):
        if any(bad in n for n in names):
            raise SystemExit(f'{ipa}: must not contain {bad}')
    want = {'CFBundleIdentifier': 'eu.clearnotes.probe', 'MinimumOSVersion': '16.4', 'UIDeviceFamily': [1, 2]}
    for key, value in want.items():
        if info.get(key) != value:
            raise SystemExit(f'{ipa}: {key} is {info.get(key)!r}, expected {value!r}')
    return info


def source(ipas, base_url, date):
    infos = [inspect(p) for p in ipas]
    builds = [int(i['CFBundleVersion']) for i in infos]
    if builds != sorted(set(builds), reverse=True):
        raise SystemExit('IPAs must be given newest first')
    privacy = {k: v for k, v in infos[0].items() if k.endswith('UsageDescription')}
    return {
        'name': 'clearnotes probe',
        'apps': [{
            'name': 'clearnotes probe', 'bundleIdentifier': infos[0]['CFBundleIdentifier'], 'developerName': 'clearnotes',
            'localizedDescription': 'Testet, ob Daten eine Erneuerung überstehen. Keine Notizen-App.',
            'iconURL': 'https://clearnotes.eu/favicon.ico',
            'versions': [{'version': i['CFBundleShortVersionString'], 'buildVersion': i['CFBundleVersion'], 'date': date,
                          'downloadURL': f'{base_url}/{Path(p).name}', 'size': Path(p).stat().st_size, 'minOSVersion': i['MinimumOSVersion']}
                         for p, i in zip(ipas, infos)],
            'appPermissions': {'entitlements': [], 'privacy': privacy},
        }],
    }


if __name__ == '__main__':
    if len(sys.argv) < 5:
        raise SystemExit('usage: make_altstore.py <base_url> <date> <out.json> <ipa>...')
    result = source([Path(p) for p in sys.argv[4:]], sys.argv[1], sys.argv[2])
    Path(sys.argv[3]).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
