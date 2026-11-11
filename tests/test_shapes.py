"""polyhedron_type (F5, 2026-11-11 night; stopped at the probe, not in CRYSTAL_ENUMERATORS): the shape measure against
literature values, and generator against the independent checker (checkers/shapes.py, written from the spec alone)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import checkers  # noqa: E402
import enumerators  # noqa: E402
from task_families import shapes  # noqa: E402

SEED = 'geobench-family-v1'
CRYSTALS = {c['cod']: c for c in enumerators.load_crystals(ROOT)}


class MeasureTests(unittest.TestCase):
    def test_literature_values(self):
        ref = {n: v for k in shapes.SHAPES for n, v in shapes.SHAPES[k]}
        oc, tp = ref['regular octahedron (6 vertices)'], ref['trigonal prism (6 vertices, all edges equal)']
        self.assertAlmostEqual(shapes.measure(oc, oc), 0.0, places=9)
        self.assertAlmostEqual(shapes.measure(tp, oc), 16.737, places=3)      # SHAPE: OC-6 vs TPR-6 = 16.74
        t4, sp4 = ref['regular tetrahedron (4 vertices)'], ref['square (4 vertices, planar)']
        self.assertAlmostEqual(shapes.measure(sp4, t4), 33.333, places=3)     # SHAPE: T-4 vs SP-4 = 33.33


class GeneratorAndCheckerTests(unittest.TestCase):
    def build(self, cod, centre, partner):
        spec = next(s for s in enumerators.polyhedron_type(ROOT, CRYSTALS[cod]) if (s['centre'], s['partner']) == (centre, partner))
        return spec, shapes.build(dict(spec, target_position=2), ROOT, SEED)

    def test_mos2_is_trigonal_prismatic_and_the_checker_agrees(self):
        spec, built = self.build('9009148', 'Mo', 'S')
        right = next(a for a in built['option_audit'] if a['is_correct'])
        self.assertEqual(right['value'], 'trigonal prism (6 vertices, all edges equal)')
        packet = dict(id=spec['id'], family='polyhedron_type', ability='perception', question=built['question'],
                      scope=built['scope'], inputs=built['inputs'], options=built['options'], response_format='one label: A/B/C/D')
        key = dict(id=spec['id'], family='polyhedron_type', correct_label=built['correct_label'],
                   input_hashes=built['input_hashes'], numeric_answer=None)
        self.assertEqual(checkers.check(packet, key)['status'], 'pass')
        key['correct_label'] = next(l for l in 'ABCD' if l != key['correct_label'])
        self.assertEqual(checkers.check(packet, key)['status'], 'fail')


if __name__ == '__main__':
    unittest.main()
