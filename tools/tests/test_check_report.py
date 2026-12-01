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

    def keychain(self, value, lost=('keychain',), **more):
        return {**OK, 'verdict': 'lost', 'lost': list(lost), 'markers': {'keychain': value}, **more}

    def test_accepts_only_the_known_prompt(self):
        for code in ('error -25293', 'error -25308'):
            self.assertEqual(problems(self.keychain(code), 'kept', set(), accept_prompt=True), [])
            self.assertEqual(problems(self.keychain(code), 'kept', set()), ['lost: keychain'])

    def test_prompt_does_not_cover_real_loss(self):
        for value in ('missing', 'error -34018', 'OTHER-ID'):
            self.assertEqual(problems(self.keychain(value), 'kept', set(), accept_prompt=True), ['lost: keychain'])

    def test_prompt_does_not_cover_other_stores_or_checks(self):
        self.assertEqual(problems(self.keychain('error -25293', ('idb', 'keychain')), 'kept', set(), accept_prompt=True), ['lost: idb'])
        bad = self.keychain('error -25293', checks={**CHECKS, 'subtle': False})
        self.assertEqual(problems(bad, 'kept', set(), accept_prompt=True), ['check failed: subtle'])

    def test_prompt_on_first_start_is_not_accepted(self):
        self.assertEqual(problems(self.keychain('error -25293'), 'first', set(), accept_prompt=True), ['lost: keychain'])


if __name__ == '__main__':
    unittest.main()
