"""substitution_site (F8, 2026-11-11 night): the rutile Ti site against Shannon radii, and the generator against the
independent checker (checkers/substitution.py, written from templates/family-specs/substitution_site.md alone)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import checkers  # noqa: E402
import enumerators  # noqa: E402
from task_families import polyhedra, substitution  # noqa: E402

CRYSTALS = {c['cod']: c for c in enumerators.load_crystals(ROOT)}
TI, GE, SI, ZR = 'Ti\u2074\u207a', 'Ge\u2074\u207a', 'Si\u2074\u207a', 'Zr\u2074\u207a'


class SiteTests(unittest.TestCase):
    def test_rutile_ti_site_and_why_the_host_is_never_a_candidate(self):
        cell, rows, _, _ = polyhedra.load(dict(asset=CRYSTALS['9004141']['asset'], name=''), ROOT)
        ti = next(i for i, (e, _) in enumerate(rows) if e == 'Ti')
        s = substitution.site(cell, rows, ti)
        self.assertEqual(s['cn'], 6)
        self.assertAlmostEqual(s['observed'], (4 * 1.9472 + 2 * 1.9818) / 6, places=3)
        fits = {x['ion']: x['misfit'] for x in substitution.scores(s, [TI, GE, SI, ZR])}
        # The size rule is good to a few percent only: Ge4+ (1.93 A expected) beats the host Ti4+ (2.005 A) at the
        # observed 1.959 A, so the site's own element is never offered (spec section 6).
        self.assertEqual(min(fits, key=fits.get), GE)
        self.assertAlmostEqual(fits[TI], 0.0236, places=3)
        for _, ions in substitution.candidate_sets(cell, rows, ti):
            self.assertFalse(any(ion.startswith('Ti') for ion in ions))

    def test_the_radius_table_is_shannons(self):
        self.assertEqual(substitution.IONS['Mg\u00b2\u207a']['radii'], {4: '0.57', 6: '0.72', 8: '0.89'})
        self.assertEqual(substitution.IONS['La\u00b3\u207a']['radii'][12], '1.36')


class AnswerShareTests(unittest.TestCase):
    def test_no_ion_answers_more_than_a_quarter_of_the_family(self):
        plan = enumerators.substitution_plan(ROOT)                     # user, 2026-11-12 (was Ni2+ 36 of 103)
        answers = [four[0] for four in plan.values()]
        top = max(answers.count(a) for a in set(answers))
        self.assertLessEqual(top, substitution.ANSWER_SHARE * len(answers))
        self.assertGreater(len(answers), 100)


class GeneratorAndCheckerTests(unittest.TestCase):
    def test_questions_on_three_crystals_pass_the_checker(self):
        built = 0
        for cod in ('9004141', '2300112', '9007496'):
            for n, spec in enumerate(enumerators.substitution_site(ROOT, CRYSTALS[cod])):
                try:
                    out = substitution.build(dict(spec, target_position=1 + n % 4), ROOT, 'geobench-family-v1')
                except ValueError:
                    continue
                built += 1
                packet = dict(id=spec['id'], family='substitution_site', ability='design', question=out['question'],
                              scope=out['scope'], inputs=out['inputs'], options=out['options'], response_format='one label: A/B/C/D')
                key = dict(id=spec['id'], family='substitution_site', correct_label=out['correct_label'],
                           input_hashes=out['input_hashes'], numeric_answer=None)
                self.assertEqual(checkers.check(packet, key)['status'], 'pass', checkers.check(packet, key).get('problem'))
                key['correct_label'] = next(l for l in 'ABCD' if l != key['correct_label'])
                self.assertEqual(checkers.check(packet, key)['status'], 'fail')
        self.assertGreater(built, 0)


if __name__ == '__main__':
    unittest.main()
