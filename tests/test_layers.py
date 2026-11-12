"""layer_gap (F3, 2026-11-12): layer analysis on known van der Waals crystals, and the generator against the independent
checker (checkers/layers.py, written from templates/family-specs/layer_gap.md alone)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import checkers  # noqa: E402
import enumerators  # noqa: E402
from task_families import layers, polyhedra  # noqa: E402

CRYSTALS = {c['cod']: c for c in enumerators.load_crystals(ROOT)}


def analyse(cod):
    cell, rows, _, _ = polyhedra.load(dict(asset=CRYSTALS[cod]['asset'], name=''), ROOT)
    return layers.analyse(cell, rows)


class LayerTests(unittest.TestCase):
    def test_bi2se3_quintuple_layers(self):
        a = analyse('9011965')
        self.assertEqual((a['hkl'], a['n']), ((0, 0, 1), 3))              # three quintuple layers per hexagonal cell
        self.assertAlmostEqual(a['spacing'], 9.545, places=2)
        self.assertAlmostEqual(a['gap'], 2.579, places=2)                  # literature van der Waals gap ~2.57 A

    def test_2h_ws2_and_1t_tis2(self):
        ws2 = analyse('9012191')
        self.assertEqual(ws2['n'], 2)
        self.assertAlmostEqual(ws2['spacing'], 6.162, places=2)
        self.assertEqual(analyse('1537865')['n'], 1)                       # 1T: one layer per cell

    def test_unequal_layers_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'differ in thickness'):
            analyse('4107570')                                             # LaFeAsO: LaO and FeAs layers alternate


class GeneratorAndCheckerTests(unittest.TestCase):
    def test_questions_pass_the_checker(self):
        built = 0
        for cod in ('9011965', '9012191'):
            for n, spec in enumerate(enumerators.layer_gap(ROOT, CRYSTALS[cod])):
                for target in (1, 2, 3, 4):
                    try:
                        out = layers.build(dict(spec, target_position=target), ROOT, 'geobench-family-v1')
                    except ValueError:
                        continue
                    built += 1
                    packet = dict(id=spec['id'], family='layer_gap', ability='perception', question=out['question'],
                                  scope=out['scope'], inputs=out['inputs'], options=out['options'],
                                  response_format='one label: A/B/C/D')
                    key = dict(id=spec['id'], family='layer_gap', correct_label=out['correct_label'],
                               input_hashes=out['input_hashes'], numeric_answer=dict(out['numeric']))
                    self.assertEqual(checkers.check(packet, key)['status'], 'pass', checkers.check(packet, key).get('problem'))
                    key['correct_label'] = next(l for l in 'ABCD' if l != key['correct_label'])
                    self.assertEqual(checkers.check(packet, key)['status'], 'fail')
                    break
        self.assertGreaterEqual(built, 4)


if __name__ == '__main__':
    unittest.main()
