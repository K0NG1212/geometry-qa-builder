"""Batch-selection rule v0.2 (12 cells = domain x ability, 200 each), its gap analysis and the greedy selector.

Rewritten 2026-11-11 with the rule: v0.1 had 16 domain x scale cells in three tiers (target 1230) and these tests
pinned those tiers. The flow tests keep the same idea (all caps act together) on the new graph, which adds the cell
layer and raises every ceiling to what is already held, so caps bind only new questions.
"""
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
import batch_plan  # noqa: E402
import select_batch  # noqa: E402

RULE = json.loads((ROOT / 'templates/batch-selection-rule.json').read_text(encoding='utf-8'))
PLAN = json.loads((ROOT / 'docs/data/batch-plan.json').read_text(encoding='utf-8'))


class RuleTests(unittest.TestCase):
    def test_twelve_cells_of_two_hundred_make_the_total(self):
        axes = RULE['cell_axes']
        self.assertEqual(axes['domains'], ['physics', 'chemistry', 'materials', 'biology'])
        self.assertEqual(axes['abilities'], ['perception', 'inference', 'design'])
        self.assertEqual(len(axes['domains']) * len(axes['abilities']) * RULE['cell']['target'], RULE['target_total'])
        self.assertEqual(RULE['target_total'], 2400)
        self.assertLess(RULE['cell']['floor'], RULE['cell']['target'])
        self.assertEqual(RULE['status'], 'provisional')

    def test_the_family_share_cap_and_the_substantial_families_fit_together(self):
        c = RULE['cell']
        # With at most 25% per family a cell needs at least four families to fill; the rule asks for exactly that.
        self.assertGreaterEqual(c['max_family_share'] * c['min_substantial_families'], 1)
        self.assertLess(c['substantial_family_share'], c['max_family_share'])
        g = RULE['global']
        self.assertLessEqual(g['max_per_family_source'], g['max_per_source'])

    def test_the_dropped_v01_fields_are_gone(self):
        for key in ('tiers', 'cells', 'ability_share'):
            self.assertNotIn(key, RULE)
        for key in ('max_paper_parameter_share', 'max_experimental_evidence_share', 'max_per_family'):
            self.assertNotIn(key, RULE['global'])


class SourceKeyTests(unittest.TestCase):
    def test_every_spelling_of_a_structure_gives_one_key(self):
        n = batch_plan.normalise_structure
        self.assertEqual(n('1A34-T'), '1A34')
        self.assertEqual(n('assets/families/assemblies/1A34-capsid-CA.xyz'), '1A34')
        self.assertEqual(n('assets/qa/CNP007-1AA5-chainA.xyz'), '1AA5')
        self.assertEqual(n('assets/materials/9008564.cif'), '9008564')
        self.assertEqual(n('assets/families/conformers/QM7X-7032-i1-opt.json'), 'QM7X-7032')
        self.assertEqual(n('QM7X-7001-I1-C1-OPT'), 'QM7X-7001')
        self.assertEqual(n('assets/qa/QNP002-7035-opt.xyz'), 'QM7X-7035')     # not the PDB-looking "7035"
        self.assertEqual(n('assets/qa/WP6.xyz'), 'SAMPL9-WP6')

    def test_a_paper_question_counts_against_its_paper(self):
        q = dict(id='X', paper='paper-cao-magic-angle')
        self.assertEqual(batch_plan.canonical_source(dict(asset='assets/families/evidence/cao2018-squid.json'), q),
                         'paper-cao-magic-angle')


class FlowTests(unittest.TestCase):
    CAPS = dict(max_per_source=3, max_per_family_source=2)

    def test_ndim_capacity_counts_crystals_instead_of_subnets(self):
        pairs = {('network_dimensionality', 's1'): 10, ('network_dimensionality', 's2'): 10}
        total, _, _, _ = batch_plan.max_flow({'c': self.cell(pairs)}, self.CAPS)
        self.assertEqual(total, 2)
        total, _, _, _ = batch_plan.max_flow(
            {'c': self.cell(pairs, held={('network_dimensionality', 's1'): 2})}, self.CAPS, Counter({'s1': 2}))
        self.assertEqual(total, 3)  # keep the two existing items, only one from the other crystal

    def cell(self, pairs, target=100, family_cap=5, held=None):
        return dict(target=target, family_cap=family_cap, pairs=pairs, held=held or {})

    def test_all_three_caps_act_together(self):
        pairs = {('f1', 's1'): 10, ('f1', 's2'): 10, ('f1', 's3'): 10, ('f2', 's1'): 10, ('f2', 's2'): 1}
        total, cells, fams, srcs = batch_plan.max_flow({'c': self.cell(pairs)}, self.CAPS)
        # pairs <= 2 each; sources s1, s2 <= 3 and s3 <= 2 (one pair) give at most 8.
        self.assertEqual(total, 8)
        self.assertEqual(cells['c'], 8)
        self.assertTrue(all(v <= 5 for v in fams.values()))
        self.assertTrue(all(v <= 3 for v in srcs.values()))

    def test_target_caps_the_cell(self):
        pairs = {('f%d' % i, 's%d' % j): 9 for i in range(5) for j in range(5)}
        self.assertEqual(batch_plan.max_flow({'c': self.cell(pairs, target=12)}, self.CAPS)[0], 12)

    def test_what_is_already_held_over_a_cap_stays(self):
        # f1 already holds 9 on s1, over every cap; the flow keeps all 9 and adds nothing to f1 or s1.
        pairs = {('f1', 's1'): 9, ('f1', 's2'): 9, ('f2', 's1'): 9}
        total, _, fams, srcs = batch_plan.max_flow(
            {'c': self.cell(pairs, held={('f1', 's1'): 9})}, self.CAPS, Counter({'s1': 9}))
        self.assertEqual(fams[('c', 'f1')], 9)
        self.assertEqual(srcs['s1'], 9)
        self.assertEqual(total, 9)

    def test_cells_compete_for_a_shared_source(self):
        a = self.cell({('f1', 's1'): 9}, family_cap=9)
        b = self.cell({('f2', 's1'): 9}, family_cap=9)
        caps = dict(max_per_source=3, max_per_family_source=9)
        self.assertEqual(batch_plan.max_flow({'a': a}, caps)[0], 3)
        self.assertEqual(batch_plan.max_flow({'a': a, 'b': b}, caps)[0], 3)


class SelectTests(unittest.TestCase):
    CAPS = dict(cell_target=4, max_per_family_in_cell=2, max_per_family_source=1, max_per_source=2)

    def test_ndim_only_one_subnet_per_crystal_even_across_cells(self):
        caps = dict(cell_target=200, max_per_family_in_cell=50, max_per_family_source=4, max_per_source=15)
        rows = self.rows([('a', 'network_dimensionality', 's1'),
                          ('b', 'network_dimensionality', 's1'),
                          ('a', 'network_dimensionality', 's2')])
        held = select_batch.Held()
        chosen, blocked = select_batch.select(rows, held, caps)
        self.assertEqual(len(chosen), 2)
        self.assertEqual(blocked['NDIM 每晶体最多一道'], 1)
        chosen, _ = select_batch.select(self.rows([('c', 'network_dimensionality', 's1')]), held, caps)
        self.assertEqual(chosen, [])

    def rows(self, specs):
        return [(cell, fam, src, (fam, src, i), dict(id='%s-%s-%d' % (fam, src, i), family=fam))
                for i, (cell, fam, src) in enumerate(specs)]

    def test_a_full_cell_takes_nothing(self):
        held = select_batch.Held()
        for i in range(4):
            held.add('chem perception', 'old%d' % i, 'old-src%d' % i)
        chosen, blocked = select_batch.select(self.rows([('chem perception', 'f1', 's1')]), held, self.CAPS)
        self.assertEqual(chosen, [])
        self.assertEqual(blocked['格子已满 4'], 1)

    def test_the_family_cap_is_per_cell(self):
        rows = self.rows([('a', 'f1', 's%d' % i) for i in range(3)] + [('b', 'f1', 't%d' % i) for i in range(3)])
        chosen, blocked = select_batch.select(rows, select_batch.Held(), self.CAPS)
        self.assertEqual(Counter(s['_cell'] for s in chosen), Counter(a=2, b=2))
        self.assertEqual(blocked['格内单族上限 2'], 2)

    def test_a_family_already_over_its_cap_gets_no_more(self):
        held = select_batch.Held()
        for i in range(3):                     # grandfathered: three where the cap is two
            held.add('a', 'f1', 'old%d' % i)
        chosen, _ = select_batch.select(self.rows([('a', 'f1', 'new'), ('a', 'f2', 'new')]), held, self.CAPS)
        self.assertEqual([s['family'] for s in chosen], ['f2'])
        self.assertEqual(held.family[('a', 'f1')], 3)

    def test_the_emptier_cell_is_served_first(self):
        held = select_batch.Held()
        for i in range(3):
            held.add('a', 'g%d' % i, 'old%d' % i)
        rows = self.rows([('a', 'f1', 's1'), ('b', 'f1', 's2')])
        chosen, _ = select_batch.select(rows, held, self.CAPS, limit=1)
        self.assertEqual(chosen[0]['_cell'], 'b')

    def test_per_source_caps(self):
        rows = self.rows([('a', 'f1', 's1'), ('a', 'f1', 's1'), ('a', 'f2', 's1'), ('b', 'f3', 's1')])
        chosen, blocked = select_batch.select(rows, select_batch.Held(), self.CAPS)
        self.assertEqual(len(chosen), 2)                     # s1 is capped at two in all
        self.assertEqual(blocked['族×来源上限 1'] + blocked['来源上限 2'], 2)


class PublishedPlanTests(unittest.TestCase):
    def test_plan_is_current(self):
        self.assertEqual(batch_plan.plan(), PLAN)       # rerun tools/batch_plan.py after catalog, capacity or rule changes

    def test_plan_is_consistent(self):
        s = PLAN['summary']
        self.assertEqual(len(PLAN['cells']), 12)
        self.assertEqual(sum(c['held'] for c in PLAN['cells']), s['held'])
        self.assertEqual(s['cells_full'] + s['cells_reachable'] + s['cells_short'], 12)
        self.assertLessEqual(s['reachable_joint'], s['reachable_each_cell'])
        for c in PLAN['cells']:
            self.assertGreaterEqual(c['reachable'], min(c['held'], c['target']), c['cell'])
            self.assertLessEqual(c['reachable'], max(c['held'], c['target']), c['cell'])
            self.assertEqual(c['gap_to_target'], max(0, c['target'] - c['held']))
            self.assertEqual(c['status'] == 'short', c['reachable'] < c['target'])

    def test_every_active_question_is_in_one_cell(self):
        catalog = json.loads((ROOT / 'docs/data/catalog.json').read_text(encoding='utf-8'))
        active = sum(1 for q in catalog['questions'] if q.get('lifecycle') == 'active')
        self.assertEqual(PLAN['summary']['held'], active)


if __name__ == '__main__':
    unittest.main()
