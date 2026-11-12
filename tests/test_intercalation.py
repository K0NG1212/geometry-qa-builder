"""intercalation_choice (F4, 2026-11-12): host geometry against known intercalation chemistry, and the generator against
the independent checker (checkers/intercalation.py, written from templates/family-specs/intercalation_choice.md alone)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import checkers  # noqa: E402
import enumerators  # noqa: E402
from task_families import intercalation  # noqa: E402

CRYSTALS = {c['cod']: c for c in enumerators.load_crystals(ROOT)}


def host(cod):
    return intercalation.Host(ROOT, CRYSTALS[cod]['asset'], CRYSTALS[cod]['name'])


class HostTests(unittest.TestCase):
    def test_lithium_in_tis2(self):
        # LiTiS2: c grows from 5.70 to 6.19 A (Whittingham 1978); the rigid hard-sphere bound is of the same size.
        self.assertAlmostEqual(host('1537865').expansion(0.76), 0.547, places=2)

    def test_copper_in_bi2se3_is_the_easy_case(self):
        self.assertLess(host('9011965').expansion(0.77), 0.2)            # CuxBi2Se3, the intercalated superconductor

    def test_corrugated_faces_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'Corrugated'):
            host('2310356')                                              # 1T'-MoTe2: face Te at two heights 0.61 A apart


class GeneratorAndCheckerTests(unittest.TestCase):
    def test_bi2se3_questions_pass_the_checker(self):
        built = 0
        for n, spec in enumerate(enumerators.intercalation_choice(ROOT, CRYSTALS['9011965'])):
            out = intercalation.build(dict(spec, target_position=1 + n % 4), ROOT, 'geobench-family-v1')
            packet = dict(id=spec['id'], family='intercalation_choice', ability='design', question=out['question'],
                          scope=out['scope'], inputs=out['inputs'], options=out['options'], response_format='one label: A/B/C/D')
            key = dict(id=spec['id'], family='intercalation_choice', correct_label=out['correct_label'],
                       input_hashes=out['input_hashes'], numeric_answer=None)
            self.assertEqual(checkers.check(packet, key)['status'], 'pass', checkers.check(packet, key).get('problem'))
            key['correct_label'] = next(l for l in 'ABCD' if l != key['correct_label'])
            self.assertEqual(checkers.check(packet, key)['status'], 'fail')
            built += 1
        self.assertGreater(built, 0)


if __name__ == '__main__':
    unittest.main()
