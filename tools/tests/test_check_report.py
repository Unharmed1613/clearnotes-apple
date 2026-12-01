import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_report import problems

CHECKS = dict(secureContext=True, subtle=True, module=True, font=True, inlineBlocked=True, networkBlocked=True, persisted=False)
OK = {'verdict': 'kept', 'lost': [], 'checks': CHECKS}


class ReportTest(unittest.TestCase):
    def test_ok_and_persisted_is_informational(self):
        self.assertEqual(problems(OK, 'kept', set()), [])

    def test_failed_or_absent_check(self):
        self.assertEqual(problems({**OK, 'checks': {**CHECKS, 'subtle': False}}, 'kept', set()), ['check failed: subtle'])
        self.assertEqual(len(problems({**OK, 'checks': {}}, 'kept', set())), 6)

    def test_lost(self):
        self.assertEqual(problems({**OK, 'verdict': 'lost', 'lost': ['idb']}, 'kept', set()), ['lost: idb'])

    def test_ignored_loss(self):
        self.assertEqual(problems({**OK, 'verdict': 'lost', 'lost': ['keychain']}, 'kept', {'keychain'}), [])

    def test_first_instead_of_kept(self):
        self.assertEqual(problems({**OK, 'verdict': 'first'}, 'kept', set()), ['verdict is first, expected kept'])


if __name__ == '__main__':
    unittest.main()
