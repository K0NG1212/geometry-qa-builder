"""polyhedron_angle (F1, 2026-11-11): generator against known crystals and against the independent checker.

The checker (checkers/polyhedra.py) was written by another model from templates/family-specs/polyhedron_angle.md
alone; these tests pin that the two agree on real CIFs, that the spec's preconditions reject what they should, and
that a corrupted key is caught.
"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import checkers  # noqa: E402
import enumerators  # noqa: E402
from task_families import polyhedra  # noqa: E402

SEED = 'geobench-family-v1'
CRYSTALS = {c['cod']: c for c in enumerators.load_crystals(ROOT)}


def spec(cod, centre, partner, target=1):
    """The enumerator's proposal for the first symmetry-distinct centre of this element pair."""
    found = [s for s in enumerators.polyhedron_angle(ROOT, CRYSTALS[cod]) if s['centre'] == centre and s['partner'] == partner]
    return dict(found[0], target_position=target, strict_rank=False)


def packet_and_key(s, built):
    packet = dict(id=s['id'], family='polyhedron_angle', ability='perception', question=built['question'],
                  scope=built['scope'], inputs=built['inputs'], options=built['options'],
                  response_format='one label: A/B/C/D')
    key = dict(id=s['id'], family='polyhedron_angle', correct_label=built['correct_label'], input_hashes=built['input_hashes'],
               numeric_answer=dict(built['numeric']))
    return packet, key


class KnownCrystalTests(unittest.TestCase):
    def test_rutile_octahedron(self):
        s = spec('9004141', 'Ti', 'O')
        built = polyhedra.build_angle(s, ROOT, SEED)
        self.assertEqual(built['checks']['coordination_number'], 6)                 # 4 at 1.947 A + 2 at 1.982 A
        self.assertEqual(built['numeric']['value'], '81.1')                          # distorted TiO6, well below 90
        self.assertAlmostEqual(built['checks']['d1_A'], 1.9472, places=3)
        rules = {a['rule'] for a in built['option_audit']}
        self.assertEqual(len(rules), 4)
        self.assertIn('correct', rules)

    def test_undistorted_polyhedra_are_rejected(self):
        for cod, centre, partner in (('9008678', 'Na', 'Cl'), ('5000216', 'Cu', 'Cu')):   # 90.0 and 60.0 exactly
            with self.assertRaisesRegex(ValueError, "symmetry-fixed"):
                polyhedra.build_angle(spec(cod, centre, partner), ROOT, SEED)

    def test_only_the_first_coordination_shell_is_asked(self):
        # User L1, 2026-11-11: a Si "polyhedron" of Si around Si in quartz is second-neighbour geometry, not coordination.
        rows = polyhedra.environments(ROOT, CRYSTALS['5000035']['asset'])
        self.assertIn(('Si', 'O'), {r[:2] for r in rows})
        self.assertNotIn(('Si', 'Si'), {r[:2] for r in rows})
        _, base = enumerators.crystal_base(CRYSTALS['5000035'], 'polyhedron_angle', 'PANG-Si-Si-test')
        row = next(r[2] for r in rows if r[:2] == ('Si', 'O'))
        with self.assertRaisesRegex(ValueError, 'not the first coordination shell'):
            polyhedra.build_angle(dict(base, centre='Si', partner='Si', centre_row=row, ask='smallest'), ROOT, SEED)

    def test_symmetry_equivalent_centres_are_proposed_once(self):
        rows = [r for r in polyhedra.environments(ROOT, CRYSTALS['9004141']['asset']) if r[:2] == ('Ti', 'O')]
        self.assertEqual(len(rows), 1)                                               # both Ti of rutile are one site

    def test_answer_follows_the_printed_cell(self):
        cell = polyhedra.shown_cell(dict(a=4.961830, b=7.967, c=5.74, alpha=90, beta=90, gamma=90))
        self.assertEqual(cell.params['a'], 4.96183)


class IndependentCheckerTests(unittest.TestCase):
    def test_generator_and_checker_agree_on_three_crystals(self):
        for n, (cod, centre, partner) in enumerate((('9004141', 'Ti', 'O'), ('9004137', 'Ti', 'O'), ('4124624', 'Mo', 'S'))):
            s = spec(cod, centre, partner, target=1 + n)
            packet, key = packet_and_key(s, polyhedra.build_angle(s, ROOT, SEED))
            report = checkers.check(packet, key)
            self.assertEqual(report['status'], 'pass', report.get('problem'))

    def test_a_wrong_key_is_caught(self):
        s = spec('9004141', 'Ti', 'O')
        packet, key = packet_and_key(s, polyhedra.build_angle(s, ROOT, SEED))
        wrong = copy.deepcopy(key)
        wrong['correct_label'] = next(l for l in 'ABCD' if l != key['correct_label'])
        self.assertEqual(checkers.check(packet, wrong)['status'], 'fail')
        moved = copy.deepcopy(packet)
        right = next(o for o in moved['options'] if o['label'] == key['correct_label'])
        right['value'] = '%.1f' % (float(right['value']) + 0.2)
        self.assertEqual(checkers.check(moved, key)['status'], 'fail')


if __name__ == '__main__':
    unittest.main()
