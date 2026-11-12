"""network_dimensionality (F9, 2026-11-12): dimensionality on known crystals, the preconditions, and the generator
against the independent checker (checkers/network.py, written by another model from
templates/family-specs/network_dimensionality.md alone)."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import checkers  # noqa: E402
import enumerators  # noqa: E402
from checkers.common import CheckError  # noqa: E402
from task_families import network  # noqa: E402

SEED = 'geobench-family-v1'
CRYSTALS = {c['cod']: c for c in enumerators.load_crystals(ROOT)}


def net(cod):
    return network.Network(ROOT, CRYSTALS[cod]['asset'], CRYSTALS[cod]['name'])


def spec(cod, mode='all', subset=None, target=1):
    _, s = enumerators.crystal_base(CRYSTALS[cod], 'network_dimensionality', 'NDIM-TEST')
    return dict(s, mode=mode, target_position=target, **({'subset': subset} if subset else {}))


def packet_and_key(s, built):
    packet = dict(id=s['id'], family='network_dimensionality', ability='perception', question=built['question'],
                  scope=built['scope'], inputs=built['inputs'], options=built['options'],
                  response_format='one label: A/B/C/D')
    key = dict(id=s['id'], family='network_dimensionality', correct_label=built['correct_label'],
               input_hashes=built['input_hashes'], numeric_answer=None)
    return packet, key


class DimensionTests(unittest.TestCase):
    def test_rank(self):
        self.assertEqual(network.rank([]), 0)
        self.assertEqual(network.rank([(1, 0, 0), (2, 0, 0)]), 1)
        self.assertEqual(network.rank([(1, 0, 0), (0, 1, 0), (1, 1, 0)]), 2)
        self.assertEqual(network.rank([(1, 0, 0), (0, 1, 0), (0, 0, 2)]), 3)

    def test_known_crystals(self):
        self.assertEqual(network.answer(net('9008678'), 'all'), 3)       # halite: ionic contacts count as bonds
        self.assertEqual(network.answer(net('4124624'), 'all'), 2)       # MoS2 layers
        self.assertEqual(network.answer(net('9011073'), 'all'), 0)       # C60 molecules
        self.assertEqual(network.answer(net('1535012'), 'all'), 1)       # polymerised C70 chains (Science 2001)

    def test_variants(self):
        self.assertEqual(network.answer(net('1547350'), 'subset', ['C', 'O']), 0)       # calcite: CO3 islands
        self.assertEqual(network.answer(net('9014501'), 'subset', ['O', 'Si']), 0)      # wadsleyite: Si2O7
        self.assertEqual(network.answer(net('4123005'), 'subset', ['As', 'Fe']), 2)     # BaFe2As2: FeAs layers
        self.assertEqual(network.answer(net('1527502'), 'subset', ['Cu', 'F']), 2)      # K2CuF4: CuF2 layers
        self.assertEqual(network.answer(net('1556577'), 'hbond'), 2)                    # alpha-glycine H-bonded layers

    def test_variant_that_changes_nothing_is_refused(self):
        with self.assertRaises(ValueError):                                             # SrTiO3: Ti-O alone is 3-D too
            network.check_variant(net('1574067'), 'subset', ['O', 'Ti'])

    def test_single_cell_reading_is_always_finite(self):
        wrong = network.misread(net('9008678'), 'all', None, 3)
        self.assertEqual(wrong['single_cell'], 0)
        self.assertEqual(wrong['metal_ligand_bonds_missed'], 0)


class EnumerationTests(unittest.TestCase):
    def test_isotypes_and_duplicates_kept_once(self):
        plan = network.plan(ROOT, enumerators.load_crystals(ROOT))
        rock_salt = [c for c in ('9008678', '1000053', '9006482', '9006483', '4320505', '4320508', '9008618')
                     if ('all', None) in plan.get(c, [])]
        self.assertEqual(len(rock_salt), 1)
        ids = [s['id'] for c in CRYSTALS.values() for s in enumerators.network_dimensionality(ROOT, c)]
        self.assertEqual(len(ids), len(set(ids)))


class IndependentCheckerTests(unittest.TestCase):
    def check(self, s):
        built = network.build(s, ROOT, SEED)
        packet, key = packet_and_key(s, built)
        result = checkers.CHECKERS['network_dimensionality'](packet, key)
        self.assertEqual(result['label'], built['correct_label'])
        return packet, key, built

    def test_every_variant_agrees(self):
        self.check(spec('4124624', target=2))
        self.check(spec('1547350', 'subset', ['C', 'O'], target=3))
        self.check(spec('1556577', 'hbond', target=4))

    def test_wrong_label_fails(self):
        packet, key, _ = self.check(spec('1535012'))
        bad = dict(key, correct_label='B' if key['correct_label'] != 'B' else 'C')
        with self.assertRaises(CheckError):
            checkers.CHECKERS['network_dimensionality'](packet, bad)

    def test_variant_equal_to_every_bond_answer_fails(self):
        packet, key, built = self.check(spec('1547350', 'subset', ['C', 'O']))
        n = network.Network(ROOT, CRYSTALS['1574067']['asset'], CRYSTALS['1574067']['name'])
        s = spec('1574067', 'subset', ['O', 'Ti'])
        packet = copy.deepcopy(packet)
        packet['question'] = network.question_text(n, s['name'], 'subset', ['O', 'Ti'])
        packet['inputs'] = [dict(packet['inputs'][0], text=n.text)]
        three = next(o['label'] for o in packet['options'] if o['value'].startswith('3 '))
        key = dict(key, correct_label=three, input_hashes={s['asset']: n.digest})
        with self.assertRaises(CheckError):
            checkers.CHECKERS['network_dimensionality'](packet, key)


if __name__ == '__main__':
    unittest.main()
