"""polyhedral_linkage (F12, 2026-11-13): textbook linkage counts, preconditions, enumeration rules, and the generator
against the independent checker (checkers/linkage.py, written by another model from
templates/family-specs/polyhedral_linkage.md alone)."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import checkers  # noqa: E402
import enumerators  # noqa: E402
from checkers.common import CheckError  # noqa: E402
from task_families import linkage  # noqa: E402

SEED = 'geobench-family-v1'
CRYSTALS = {c['cod']: c for c in enumerators.load_crystals(ROOT)}


def crystal(cod):
    return linkage.Crystal(ROOT, CRYSTALS[cod]['asset'], CRYSTALS[cod]['name'])


def first_row(cr, X):
    return next(i + 1 for i, (e, _) in enumerate(cr.rows) if e == X)


def counts(cod, X):
    cr = crystal(cod)
    return linkage.answer(cr, X, first_row(cr, X))[2]


def spec(cod, X, row, target=1):
    _, s = enumerators.crystal_base(CRYSTALS[cod], 'polyhedral_linkage', 'LINK-%s-%d' % (X, row))
    return dict(s, centre=X, row=row, target_position=target)


def run_checker(s, built, label=None):
    packet = dict(id=s['id'], family='polyhedral_linkage', ability='perception', question=built['question'],
                  scope=built['scope'], inputs=built['inputs'], options=built['options'],
                  response_format='one label: A/B/C/D')
    key = dict(id=s['id'], family='polyhedral_linkage', correct_label=label or built['correct_label'],
               input_hashes=built['input_hashes'], numeric_answer=None)
    return packet, key, checkers.CHECKERS['polyhedral_linkage'](packet, key)


class TextbookTests(unittest.TestCase):
    def test_known_linkages(self):
        self.assertEqual(counts('9004141', 'Ti'), (8, 2, 0))       # rutile: 2 edges along c, 8 corners
        self.assertEqual(counts('9007496', 'Al'), (9, 3, 1))       # corundum: 1 face, 3 edges, 9 corners
        self.assertEqual(counts('1574067', 'Ti'), (6, 0, 0))       # perovskite: corner-sharing octahedra
        self.assertEqual(counts('5000035', 'Si'), (4, 0, 0))       # alpha-quartz: corner-sharing tetrahedra
        self.assertEqual(counts('9007060', 'Ca'), (0, 12, 0))      # fluorite: CaF8 cubes share edges

    def test_edge_counted_as_two_corners(self):
        cr = crystal('9004141')
        wrong = linkage.misread(cr, 'Ti', 'O', first_row(cr, 'Ti'), (8, 2, 0))
        self.assertEqual(wrong['edge_as_two_corners'], (12, 0, 0))

    def test_intermetallic_partner_is_refused(self):
        with self.assertRaises(ValueError):
            crystal('9008802').partner('Al')                      # AlNi: first shell is Ni, not an anion


class EnumerationTests(unittest.TestCase):
    def test_isotypes_kept_once(self):
        plan = linkage.plan(ROOT, enumerators.load_crystals(ROOT))
        rock_salt = [c for c in ('9008678', '1000053', '9006482', '9006483', '4320505', '4320508', '9008618') if c in plan]
        self.assertLessEqual(len(rock_salt), 1)
        ids = [s['id'] for c in CRYSTALS.values() for s in enumerators.polyhedral_linkage(ROOT, c)]
        self.assertEqual(len(ids), len(set(ids)))


class IndependentCheckerTests(unittest.TestCase):
    def test_checker_agrees(self):
        for k, (cod, X) in enumerate((('9004141', 'Ti'), ('9007496', 'Al'), ('1574067', 'Ti'))):
            cr = crystal(cod)
            s = spec(cod, X, first_row(cr, X), target=1 + k)
            built = linkage.build(s, ROOT, SEED)
            _, _, result = run_checker(s, built)
            self.assertEqual(result['label'], built['correct_label'])

    def test_wrong_label_fails(self):
        cr = crystal('9004141')
        s = spec('9004141', 'Ti', first_row(cr, 'Ti'), target=2)
        built = linkage.build(s, ROOT, SEED)
        with self.assertRaises(CheckError):
            run_checker(s, built, label='A')

    def test_row_of_an_anion_fails(self):
        """The question names an O row as the Ti atom: the checker must refuse."""
        cr = crystal('9004141')
        s = spec('9004141', 'Ti', first_row(cr, 'Ti'))
        built = linkage.build(s, ROOT, SEED)
        packet, key, _ = run_checker(s, built)
        bad = copy.deepcopy(packet)
        o_row = first_row(cr, 'O')
        bad['question'] = bad['question'].replace('row %d of the table' % first_row(cr, 'Ti'), 'row %d of the table' % o_row)
        with self.assertRaises(CheckError):
            checkers.CHECKERS['polyhedral_linkage'](bad, key)


if __name__ == '__main__':
    unittest.main()
