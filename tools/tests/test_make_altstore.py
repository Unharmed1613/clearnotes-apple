import plistlib, sys, tempfile, unittest, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_altstore as m

INFO = {'CFBundleIdentifier': 'eu.clearnotes.probe', 'CFBundleShortVersionString': '1.0', 'CFBundleVersion': '1',
        'MinimumOSVersion': '16.4', 'UIDeviceFamily': [1, 2], 'CFBundleExecutable': 'p'}


class AltStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def ipa(self, name='a.ipa', extra=(), **change):
        path = Path(self.tmp.name) / name
        with zipfile.ZipFile(path, 'w') as z:
            z.writestr('Payload/p.app/Info.plist', plistlib.dumps({**INFO, **change}))
            z.writestr('Payload/p.app/p', b'\xcf\xfa\xed\xfe')
            for entry in extra:
                z.writestr(entry, b'x')
        return path

    def test_valid(self):
        self.assertEqual(m.inspect(self.ipa())['CFBundleVersion'], '1')

    def test_refuses_extension_profile_and_wrong_floor(self):
        for path in (self.ipa('b.ipa', ['Payload/p.app/PlugIns/x.appex/x']),
                     self.ipa('c.ipa', ['Payload/p.app/embedded.mobileprovision']),
                     self.ipa('d.ipa', MinimumOSVersion='17.0'), self.ipa('e.ipa', UIDeviceFamily=[1])):
            with self.assertRaises(SystemExit):
                m.inspect(path)

    def test_source(self):
        new, old = self.ipa('v2.ipa', CFBundleShortVersionString='2.0', CFBundleVersion='2'), self.ipa('v1.ipa')
        app = m.source([new, old], 'https://example.org/p', '2026-12-01')['apps'][0]
        self.assertEqual([v['version'] for v in app['versions']], ['2.0', '1.0'])
        self.assertEqual(app['versions'][0]['downloadURL'], 'https://example.org/p/v2.ipa')
        self.assertEqual(app['versions'][0]['size'], new.stat().st_size)
        self.assertEqual(app['appPermissions'], {'entitlements': [], 'privacy': {}})

    def test_privacy_comes_from_the_ipa(self):
        app = m.source([self.ipa(NSCameraUsageDescription='Scan')], 'https://example.org', '2026-12-01')['apps'][0]
        self.assertEqual(app['appPermissions']['privacy'], {'NSCameraUsageDescription': 'Scan'})

    def test_order_must_be_newest_first(self):
        with self.assertRaises(SystemExit):
            m.source([self.ipa('v1.ipa'), self.ipa('v2.ipa', CFBundleVersion='2')], 'https://example.org', '2026-12-01')


if __name__ == '__main__':
    unittest.main()
