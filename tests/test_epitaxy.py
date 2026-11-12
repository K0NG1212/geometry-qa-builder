"""epitaxy_match (F2, 2026-11-11): lattice helpers on known crystals, and generator against the independent checker.

The checker (checkers/epitaxy.py) was written by another model from templates/family-specs/epitaxy_match.md alone.
"""
import copy
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import checkers  # noqa: E402
import enumerators  # noqa: E402
from task_families import epitaxy  # noqa: E402

SEED = 'geobench-family-v1'
CRYSTALS = {c['cod']: c for c in enumerators.load_crystals(ROOT)}


def crystal(cod):
    return epitaxy.Crystal(ROOT, CRYSTALS[cod]['asset'], CRYSTALS[cod]['name'])


def first_spec(cod, plane, target=1):
    found = [s for s in enumerators.epitaxy_match(ROOT, CRYSTALS[cod]) if s['plane'] == list(plane)]
    return dict(found[0], target_position=target)


def packet_and_key(s, built):
    packet = dict(id=s['id'], family='epitaxy_match', ability='design', question=built['question'], scope=built['scope'],
                  inputs=built['inputs'], options=built['options'], response_format='one label: A/B/C/D')
    key = dict(id=s['id'], family='epitaxy_match', correct_label=built['correct_label'], input_hashes=built['input_hashes'],
               numeric_answer=None)
    return packet, key


class LatticeTests(unittest.TestCase):
    def test_fcc_centring_shrinks_the_001_mesh(self):
        nacl = crystal('9008678')                                  # halite, a = 5.64 A
        self.assertEqual(len(nacl.centring), 3)                    # (0 1/2 1/2), (1/2 0 1/2), (1/2 1/2 0)
        f1, f2, g = nacl.mesh((0, 0, 1))
        self.assertAlmostEqual(f1, nacl.cell.params['a'] / math.sqrt(2), places=4)
        self.assertAlmostEqual(f2, f1, places=6)
        self.assertAlmostEqual(g, 90.0, places=6)
        c1, _, _ = nacl.mesh((0, 0, 1), conventional=True)         # the conventional_cell_mesh misreading
        self.assertAlmostEqual(c1, nacl.cell.params['a'], places=4)

    def test_hexagonal_basal_mesh(self):
        f1, f2, g = crystal('2300112').mesh((0, 0, 1))             # ZnO: a = b at 60 degrees in the basal plane
        self.assertAlmostEqual(f1, f2, places=6)
        self.assertAlmostEqual(g, 60.0, places=6)

    def test_mismatch_definition(self):
        self.assertTrue(math.isinf(epitaxy.mismatch((3, 3, 90), (3, 3, 60))))
        self.assertAlmostEqual(epitaxy.mismatch((4, 4, 90), (4.1, 3.9, 89)), 0.025)


class IndependentCheckerTests(unittest.TestCase):
    def test_nacl_001_and_the_checker_agrees(self):
        # The answer was SrTiO3 (001) at 2.07% until S4 (2026-11-11) added BaFe2As2, whose (001) mesh fits NaCl better;
        # pin the rule (the correct option has the smallest mismatch), not one crystal.
        s = first_spec('9008678', (0, 0, 1))
        built = epitaxy.build(s, ROOT, SEED)
        right = next(a for a in built['option_audit'] if a['is_correct'])
        cands = built['checks']['candidates']
        fits = {'Table %d' % c['table']: c['mismatch'] for c in cands if c['mismatch'] is not None}
        best_table = min(fits, key=fits.get)
        self.assertTrue(right['value'].startswith(best_table + ':'))
        self.assertLessEqual(fits[best_table], epitaxy.MAX_MISMATCH)
        rules = {a['rule'] for a in built['option_audit'] if not a['is_correct']}
        self.assertGreaterEqual(len(rules & {r for r, _, _ in epitaxy.MISREADINGS}), 2)
        packet, key = packet_and_key(s, built)
        self.assertEqual(checkers.check(packet, key)['status'], 'pass', checkers.check(packet, key).get('problem'))
        wrong = copy.deepcopy(key)
        wrong['correct_label'] = next(l for l in 'ABCD' if l != key['correct_label'])
        self.assertEqual(checkers.check(packet, wrong)['status'], 'fail')

    def test_table_numbers_do_not_follow_the_answer(self):
        s = first_spec('9008678', (0, 0, 1))
        labels = set()
        for target in (1, 2, 3, 4):
            built = epitaxy.build(dict(s, target_position=target), ROOT, SEED)
            labels.add(built['correct_label'])
            self.assertEqual([i['name'].rsplit('-', 1)[-1] for i in built['inputs']], ['film.txt', '2.txt', '3.txt', '4.txt', '5.txt'])
        self.assertEqual(labels, set('ABCD'))


if __name__ == '__main__':
    unittest.main()
