"""polymorph_comparison (F7, 2026-11-12): density ratio and coordination change of polymorph pairs, the polymorph
rule (phases, extended solids, exclusions), and the generator against the independent checker (checkers/polymorph.py,
written by another model from templates/family-specs/polymorph_comparison.md alone)."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import checkers  # noqa: E402
import enumerators  # noqa: E402
from checkers.common import CheckError  # noqa: E402
from task_families import polymorph  # noqa: E402

SEED = 'geobench-family-v1'
CRYSTALS = {c['cod']: c for c in enumerators.load_crystals(ROOT)}


def phase(cod, k=1):
    return polymorph.Phase(ROOT, CRYSTALS[cod], k)


def spec(cod1, cod2, ask, centre=None, target=1):
    tag = 'POLY-%s-%s' % (cod2, 'DENS' if ask == 'density_ratio' else 'CN-' + centre)
    _, s = enumerators.crystal_base(CRYSTALS[cod1], 'polymorph_comparison', tag)
    other = dict(cod=cod2, asset=CRYSTALS[cod2]['asset'], name=CRYSTALS[cod2]['name'])
    return dict(s, other=other, ask=ask, target_position=target, **({'centre': centre} if centre else {}))


def run_checker(s, built):
    packet = dict(id=s['id'], family='polymorph_comparison', ability='inference', question=built['question'],
                  scope=built['scope'], inputs=built['inputs'], options=built['options'],
                  response_format='one label: A/B/C/D')
    key = dict(id=s['id'], family='polymorph_comparison', correct_label=built['correct_label'],
               input_hashes=built['input_hashes'],
               numeric_answer=built['numeric'])                       # the pipeline passes the numeric dict
    return packet, key, checkers.CHECKERS['polymorph_comparison'](packet, key)


class PhaseTests(unittest.TestCase):
    def test_quartz_to_stishovite(self):
        quartz, stishovite = phase('5000035'), phase('1544731', 2)
        r, _ = polymorph.density(quartz, stishovite)
        self.assertAlmostEqual(r, 2.650 / 4.283, places=2)                  # computed densities, not literature
        _, c1, c2, a, b = polymorph.check_cn(quartz, stishovite, 'Si')
        self.assertEqual((a, b), (4, 6))

    def test_sillimanite_has_two_aluminium_coordinations(self):
        _, _, c2, a, b = polymorph.check_cn(phase('1008755'), phase('9003985', 2), 'Al')
        self.assertEqual(a, 6)
        self.assertEqual(sorted(set(x[0] for x in c2)), [4, 6])
        self.assertEqual(polymorph.show_cn(b), '5')

    def test_fullerene_is_not_an_extended_solid(self):
        c60 = phase('9011073')
        self.assertEqual(polymorph.network_dimension(c60.cell, c60.rows), 0)
        with self.assertRaises(ValueError):
            polymorph.check_pair(phase('9008564'), phase('9011073', 2))      # diamond / C60

    def test_same_space_group_is_one_phase(self):
        # A withdrawn duplicate remains a negative fixture, never a production proposal.
        import json
        registered = json.loads((ROOT / 'templates/structures.json').read_text(encoding='utf-8'))['crystals']
        duplicate = next(c for c in registered if c['cod'] == '4320508')
        with self.assertRaises(ValueError):
            polymorph.check_pair(phase('4320505'), polymorph.Phase(ROOT, duplicate, 2))  # same NiO pair

    def test_unchanged_coordination_is_refused(self):
        with self.assertRaises(ValueError):
            polymorph.check_cn(phase('7206075'), phase('9004141', 2), 'Ti')  # anatase / rutile: Ti 6 in both


class PlanTests(unittest.TestCase):
    def test_plan_rules(self):
        plan = polymorph.plan(ROOT, enumerators.load_crystals(ROOT))
        cods = {c for c in plan} | {o['cod'] for v in plan.values() for o, _, _ in v}
        self.assertNotIn('9006318', cods)                                   # 'maghemite' tabulated as Fe3O4
        self.assertFalse(cods & {'9011073', '9011580', '1535012'})          # fullerenes
        self.assertFalse(cods & {'9006482', '9006483', '9015274', '9017413'})  # duplicate entries of one phase
        ids = [s['id'] for c in CRYSTALS.values() for s in enumerators.polymorph_comparison(ROOT, c)]
        self.assertEqual(len(ids), len(set(ids)))


class IndependentCheckerTests(unittest.TestCase):
    def test_both_asks_agree(self):
        for s in (spec('1544731', '4112882', 'density_ratio', target=2),                 # stishovite / ITQ-12
                  spec('1008755', '9003985', 'coordination_change', 'Al', target=3),
                  spec('2016173', '9008834', 'coordination_change', 'B', target=4)):
            built = polymorph.build(s, ROOT, SEED)
            _, _, result = run_checker(s, built)
            self.assertEqual(result['label'], built['correct_label'])

    def test_wrong_label_fails(self):
        s = spec('1536825', '7234259', 'coordination_change', 'Ga')
        built = polymorph.build(s, ROOT, SEED)
        packet, key, _ = run_checker(s, built)
        bad = dict(key, correct_label='A' if key['correct_label'] != 'A' else 'B')
        with self.assertRaises(CheckError):
            checkers.CHECKERS['polymorph_comparison'](packet, bad)

    def test_unchanged_coordination_fails(self):
        s = spec('1536825', '7234259', 'coordination_change', 'Ga')
        built = polymorph.build(s, ROOT, SEED)
        packet, key, _ = run_checker(s, built)
        anatase, rutile = phase('7206075'), phase('9004141', 2)
        packet = copy.deepcopy(packet)
        packet['question'] = polymorph.HEAD.replace('{FORMULA}', anatase.formula) + \
            polymorph.ASK_TEXT['coordination_change'].replace('{X}', 'Ti').replace('{P}', 'O')
        packet['inputs'][0]['text'], packet['inputs'][1]['text'] = anatase.text, rutile.text
        packet['options'] = [dict(label=l, value=v) for l, v in zip('ABCD', ('6 → 6', '6 → 5', '5 → 6', '4 → 6'))]
        key = dict(key, correct_label='A', input_hashes={anatase.c['asset']: anatase.digest, rutile.c['asset']: rutile.digest})
        with self.assertRaises(CheckError):
            checkers.CHECKERS['polymorph_comparison'](packet, key)

    def density_packet(self):
        s = spec('1010924', '9003985', 'density_ratio', target=1)
        built = polymorph.build(s, ROOT, SEED)
        packet, key, _ = run_checker(s, built)
        return packet, key

    def test_wrong_options_too_close_to_the_answer_fail(self):
        """Spec 6.1 (L2 review, gpt-6.1-sol): a wrong option 0.001 from the correct value must be refused."""
        packet, key = self.density_packet()
        bad = copy.deepcopy(packet)
        right = next(o for o in bad['options'] if o['label'] == key['correct_label'])
        from decimal import Decimal
        wrong = [o for o in bad['options'] if o['label'] != key['correct_label']]
        wrong[0]['value'] = str(Decimal(right['value']) + Decimal('0.009'))
        with self.assertRaises(CheckError):
            checkers.CHECKERS['polymorph_comparison'](bad, key)

    def test_wrong_options_too_close_to_each_other_fail(self):
        """Spec 6.1: the reviewer's example -- wrong options 0.973 / 0.974 / 0.975 against 0.972."""
        packet, key = self.density_packet()
        bad = copy.deepcopy(packet)
        right = next(o for o in bad['options'] if o['label'] == key['correct_label'])
        from decimal import Decimal
        base = Decimal(right['value']) + Decimal('0.020')
        for k, o in enumerate(o for o in bad['options'] if o['label'] != key['correct_label']):
            o['value'] = str(base + Decimal('0.004') * k)
        with self.assertRaises(CheckError):
            checkers.CHECKERS['polymorph_comparison'](bad, key)


if __name__ == '__main__':
    unittest.main()
