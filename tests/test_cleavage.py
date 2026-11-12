"""cleavage_plane (F6, 2026-11-11 night): the broken-bond model on textbook cleavages, and the generator against the
independent checker (checkers/cleavage.py, written from templates/family-specs/cleavage_plane.md alone)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import checkers  # noqa: E402
import enumerators  # noqa: E402
from task_families import cleavage, polyhedra  # noqa: E402

CRYSTALS = {c['cod']: c for c in enumerators.load_crystals(ROOT)}


def cheapest(cod):
    cell, rows, _, _ = polyhedra.load(dict(asset=CRYSTALS[cod]['asset'], name=''), ROOT)
    bond_list, _ = cleavage.bonds(cell, rows)
    costs = sorted((round(cleavage.density(cell, rows, bond_list, h)[0], 9), h) for h in cleavage.planes())
    return costs[0][0], {h for c, h in costs if c == costs[0][0]}


class TextbookTests(unittest.TestCase):
    def test_textbook_cleavages(self):
        cost, best = cheapest('9008678')                              # halite {100}
        self.assertIn((0, 0, 1), best)
        self.assertAlmostEqual(cost, 0.1257, places=4)
        self.assertIn((1, 1, 1), cheapest('9008565')[1])              # silicon {111}
        self.assertIn((1, 1, 1), cheapest('9007060')[1])              # fluorite {111}: F-F (2.73 A) is not a bond
        self.assertEqual(cheapest('9009148'), (0.0, {(0, 0, 1)}))      # MoS2: the van der Waals gap cuts nothing


class ExcludedClassTests(unittest.TestCase):
    def kind(self, cod):
        cell, rows, _, _ = polyhedra.load(dict(asset=CRYSTALS[cod]['asset'], name=''), ROOT)
        return cleavage.excluded_class(cell, rows)

    def test_polar_tetrahedral_binaries_and_bcc_metals_are_excluded(self):
        self.assertEqual(self.kind('1100043'), 'tetrahedral_binary')          # sphalerite ZnS: real cleavage {110}
        self.assertEqual(self.kind('2300112'), 'tetrahedral_binary')          # wurtzite ZnO
        self.assertEqual(self.kind('9000657'), 'bcc_metal')                   # alpha-Fe: real cleavage {100}
        self.assertIsNone(self.kind('9008565'))                               # silicon: one element, not polar
        self.assertIsNone(self.kind('4329645'))                               # FeSe: layered, cleaves at the vdW gap
        self.assertEqual(list(enumerators.cleavage_plane(ROOT, CRYSTALS['1100043'])), [])


class GeneratorAndCheckerTests(unittest.TestCase):
    def test_every_halite_question_passes_the_checker(self):
        specs = list(enumerators.cleavage_plane(ROOT, CRYSTALS['9008678']))
        built = 0
        for n, spec in enumerate(specs):
            try:
                out = cleavage.build(dict(spec, target_position=1 + n % 4), ROOT, 'geobench-family-v1')
            except ValueError:
                continue
            built += 1
            packet = dict(id=spec['id'], family='cleavage_plane', ability='inference', question=out['question'],
                          scope=out['scope'], inputs=out['inputs'], options=out['options'], response_format='one label: A/B/C/D')
            key = dict(id=spec['id'], family='cleavage_plane', correct_label=out['correct_label'],
                       input_hashes=out['input_hashes'], numeric_answer=None)
            self.assertEqual(checkers.check(packet, key)['status'], 'pass')
            key['correct_label'] = next(l for l in 'ABCD' if l != key['correct_label'])
            self.assertEqual(checkers.check(packet, key)['status'], 'fail')
        self.assertGreater(built, 0)


if __name__ == '__main__':
    unittest.main()
