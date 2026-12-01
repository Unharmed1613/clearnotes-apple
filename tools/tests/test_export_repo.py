import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import export_repo as e


class ExportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / 'Apple'
        self.dest = Path(self.tmp.name) / 'out'
        (self.root / 'tools').mkdir(parents=True)
        (self.root / 'tools/allowlist.txt').write_text('tools/allowlist.txt\nCore/**/*\n')
        (self.root / 'Core').mkdir()
        (self.root / 'Core/a.swift').write_text('let a = 1')
        (self.root / 'secret.txt').write_text('x')

    def tearDown(self):
        self.tmp.cleanup()

    def test_only_allowlisted_files(self):
        self.assertEqual(e.export(self.root, self.dest), ['Core/a.swift', 'tools/allowlist.txt'])
        self.assertFalse((self.dest / 'secret.txt').exists())

    def test_removes_stale_files_but_keeps_git(self):
        (self.dest / '.git').mkdir(parents=True)
        (self.dest / '.git/HEAD').write_text('ref')
        (self.dest / 'old.txt').write_text('old')
        e.export(self.root, self.dest)
        self.assertFalse((self.dest / 'old.txt').exists())
        self.assertTrue((self.dest / '.git/HEAD').exists())

    def test_refuses_foreign_destination(self):
        self.dest.mkdir()
        (self.dest / 'someone-elses.txt').write_text('x')
        with self.assertRaises(SystemExit):
            e.export(self.root, self.dest)
        self.assertTrue((self.dest / 'someone-elses.txt').exists())

    def test_secret_stops_before_anything_is_written(self):
        (self.root / 'Core/k.txt').write_text('-----BEGIN ' + 'PRIVATE KEY-----')
        with self.assertRaises(SystemExit):
            e.export(self.root, self.dest)
        self.assertFalse(self.dest.exists())

    def test_forbidden_names(self):
        (self.root / 'Core/.codex').mkdir()
        (self.root / 'Core/.codex/n.md').write_text('x')
        with self.assertRaises(SystemExit):
            e.export(self.root, self.dest)

    def test_scan_patterns(self):
        for text in ('ghp_' + 'a' * 36, 'sb_secret_' + 'b' * 24, 'pdl_live_apikey_' + 'c' * 26, 'service' + '_role'):
            self.assertTrue(e.scan(text.encode()), text[:12])
        self.assertEqual(e.scan(b'startsWith("sb_publishable_")'), [])


if __name__ == '__main__':
    unittest.main()
