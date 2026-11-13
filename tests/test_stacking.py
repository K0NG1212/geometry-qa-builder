"""stacking_sequence (F13, 2026-11-13): stacking of known structures, the canonical form, misreadings, enumeration rules
and the generator against the independent checker (checkers/stacking.py, written by another model from
templates/family-specs/stacking_sequence.md alone)."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import checkers  # noqa: E402
import enumerators  # noqa: E402
from checkers.common import CheckError  # noqa: E402
from task_families import stacking  # noqa: E402
from task_families.polyhedra import load  # noqa: E402

SEED = 'geobench-family-v1'
CRYSTALS = {c['cod']: c for c in enumerators.load_crystals(ROOT)}


def unit(cod, E):
    cell, rows, _, _ = load(dict(asset=CRYSTALS[cod]['asset'], name=''), ROOT)
    return stacking.answer(cell, rows, E)[1]


def spec(cod, E, target=1):
    _, s = enumerators.crystal_base(CRYSTALS[cod], 'stacking_sequence', 'STACK-%s' % E)
    return dict(s, element=E, target_position=target)


def run_checker(s, built, label=None):
    packet = dict(id=s['id'], family='stacking_sequence', ability='perception', question=built['question'],
                  scope=built['scope'], inputs=built['inputs'], options=built['options'],
                  response_format='one label: A/B/C/D')
    key = dict(id=s['id'], family='stacking_sequence', correct_label=label or built['correct_label'],
               input_hashes=built['input_hashes'], numeric_answer=None)
    return packet, key, checkers.CHECKERS['stacking_sequence'](packet, key)


class KnownStackings(unittest.TestCase):
    def test_metals(self):
        self.assertEqual(unit('9008506', 'Mg'), 'AB')          # hcp magnesium
        self.assertEqual(unit('4004108', 'Al'), 'ABC')         # fcc aluminium along [1 1 1]

    def test_polytypes(self):
        self.assertEqual(unit('9012191', 'W'), 'AB')           # 2H-WS2 metal layers
        self.assertEqual(unit('9012192', 'W'), 'ABC')          # 3R-WS2
        self.assertEqual(unit('9012191', 'S'), 'AABB')         # 2H: both S layers of a sandwich share a position
        self.assertEqual(unit('9012192', 'S'), 'AABBCC')
        self.assertEqual(unit('9013412', 'Zn'), 'AB')          # wurtzite

    def test_canonical_form(self):
        self.assertEqual(stacking.canonical('BC'), 'AB')
        self.assertEqual(stacking.canonical('BACBACBACBAC'), 'ABC')
        self.assertEqual(stacking.canonical('CCBB'), 'AABB')
        self.assertEqual(stacking.canonical('ACB'), 'ABC')

    def test_non_close_packed_sublattice_is_refused(self):
        cell, rows, _, _ = load(dict(asset=CRYSTALS['9008789']['asset'], name=''), ROOT)     # CsCl: simple cubic
        with self.assertRaises(ValueError):
            stacking.answer(cell, rows, 'Cs')


class EnumerationTests(unittest.TestCase):
    def test_ids_unique_and_one_element_per_answer(self):
        ids = [s['id'] for c in CRYSTALS.values() for s in enumerators.stacking_sequence(ROOT, c)]
        self.assertEqual(len(ids), len(set(ids)))
        plan = stacking.plan(ROOT, enumerators.load_crystals(ROOT))
        self.assertLessEqual(len(plan.get('9008678', [])), 1)            # NaCl: Na and Cl both ABC, asked once


class IndependentCheckerTests(unittest.TestCase):
    def test_checker_agrees(self):
        for k, (cod, E) in enumerate((('9012191', 'S'), ('9012192', 'W'), ('9008506', 'Mg'))):
            s = spec(cod, E, target=1 + k)
            built = stacking.build(s, ROOT, SEED)
            _, _, result = run_checker(s, built)
            self.assertEqual(result['label'], built['correct_label'])

    def test_wrong_label_fails(self):
        s = spec('9012191', 'W', target=2)
        built = stacking.build(s, ROOT, SEED)
        with self.assertRaises(CheckError):
            run_checker(s, built, label='A')

    def test_wrong_direction_fails(self):
        """A hexagonal cell described as cubic [1 1 1]: the checker must refuse."""
        s = spec('9008506', 'Mg')
        built = stacking.build(s, ROOT, SEED)
        packet, key, _ = run_checker(s, built)
        bad = copy.deepcopy(packet)
        bad['question'] = bad['question'].replace('c axis', '[1 1 1] direction of the cubic cell')
        with self.assertRaises(CheckError):
            checkers.CHECKERS['stacking_sequence'](bad, key)


class NeutralNameTests(unittest.TestCase):
    """Spec section 2 (L1 review, gpt-6.1-sol, 2026-11-13): COD titles such as 2H-WS2 give the stacking away."""

    def built(self, cod='9012191', E='S'):
        s = spec(cod, E)
        built = stacking.build(s, ROOT, SEED)
        packet, key, _ = run_checker(s, built)
        return packet, key

    def test_question_is_named_by_formula_and_cod_number(self):
        packet, _ = self.built()
        self.assertIn('of S2W (COD 9012191) (cell parameters', packet['question'])
        self.assertTrue(packet['inputs'][0]['text'].startswith('S2W (COD 9012191); cell a ='))
        self.assertEqual(stacking.neutral_name([('Cl', 0), ('Cu', 0), ('Cu', 0), ('H', 0)], '4100395'),
                         'ClCu2H (COD 4100395)')                 # no carbon: plain alphabetical order
        self.assertEqual(stacking.neutral_name([('Ca', 0), ('C', 0), ('O', 0), ('O', 0), ('O', 0)], '1547350'),
                         'CCaO3 (COD 1547350)')                  # carbon first, no hydrogen (calcite)

    def relabel(self, packet, name):
        bad = copy.deepcopy(packet)
        old = 'S2W (COD 9012191)'
        bad['question'] = bad['question'].replace(old, name)
        bad['inputs'][0]['text'] = bad['inputs'][0]['text'].replace(old, name, 1)
        return bad

    def test_polytype_labels_fail(self):
        packet, key = self.built()
        for name in ('2H-WS2', 'Tungstenite (2H-WS2)', '3R-WS2', '1T-WS2', "1T′-WS2", '4H-WS2', '6H-WS2',
                     'S2W (COD 9012191, 2H)'):
            with self.assertRaises(CheckError, msg=name):
                checkers.CHECKERS['stacking_sequence'](self.relabel(packet, name), key)

    def test_names_other_than_formula_and_cod_fail(self):
        packet, key = self.built()
        for name in ('tungstenite', 'WS2 (COD 9012191)', 'S2W (COD 9012192)', 'S2W'):
            with self.assertRaises(CheckError, msg=name):
                checkers.CHECKERS['stacking_sequence'](self.relabel(packet, name), key)


if __name__ == '__main__':
    unittest.main()
