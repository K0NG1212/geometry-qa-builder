"""Batch-selection rule v0.2 (12 cells = domain x ability, 200 each), its gap analysis and the greedy selector.

Rewritten 2026-11-11 with the rule: v0.1 had 16 domain x scale cells in three tiers (target 1230) and these tests
pinned those tiers. The flow tests keep the same idea (all caps act together) on the new graph, which adds the cell
layer and raises every ceiling to what is already held, so caps bind only new questions.

Rule v0.3 (2026-11-16) adds three selection rules decided by the user on 11-15/16 -- pixel floor, empty small-cell
exception, conclusion quota -- each tested on synthetic candidates below (PixelFloorTests, EmptySmallCellTests,
ConclusionQuotaTests); the cell caps and the tests above are unchanged.
"""
import copy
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


class RuleV03Tests(unittest.TestCase):
    """Rule v0.3 (2026-11-16): the three selection rules are registered and reach select() through caps_of."""

    def test_the_three_rules_are_registered(self):
        self.assertEqual(RULE['version'], '0.3.0')
        self.assertTrue(RULE['pixel_priority']['enabled'])
        self.assertEqual(RULE['pixel_priority']['floor'], 'global.pixel_floor')
        self.assertEqual(RULE['global']['pixel_floor'], 10)
        self.assertEqual(RULE['empty_small_cell_exception']['fill_to'], 10)
        mirror = RULE['conclusion_quota']['families']['disulfide_design_mirror']
        self.assertEqual(mirror['field'], 'category')        # enumerators.disulfide_design_mirror (branch 505f04)
        self.assertEqual(mirror['values'], ['pass', 'ca_out', 'cb_out', 'both_out'])

    def test_restored_pruned_instances_are_nine_guinier_and_62_s10_proposals(self):
        ids = select_batch.restore_ids_of(RULE)
        guinier = {'EN-%s-GUIN-%s' % (s, q) for s in ('6JOB', '7DQO', '9BKX') for q in ('05', '09', '12')}
        history = json.loads((ROOT / 'templates/pruned-instances.json').read_text(encoding='utf-8'))
        restored_s10 = set(history['batches']['s10-prune-v01-missing-reasoning-scale']['ids'])
        self.assertEqual(len(restored_s10), 62)
        self.assertEqual(ids, guinier | restored_s10)
        pruned = select_batch.pruned_index(json.loads((ROOT / 'templates/pruned-instances.json').read_text(encoding='utf-8')))
        self.assertLessEqual(ids, set(pruned))                 # each one names a real prune record
        for i in ids:
            # Re-pruning in S11 must not erase the historical batch named by the restoration.
            original = [name for name, batch in history['batches'].items()
                        if i in batch.get('ids', {}) and name in RULE['restore_pruned']['ids'][i]]
            self.assertTrue(original, i)

    def test_caps_carry_the_rules_and_the_old_caps_are_unchanged(self):
        caps = select_batch.caps_of(RULE)
        self.assertEqual(caps, dict(cell_target=200, max_per_family_in_cell=50, max_per_family_source=4,
                                    max_per_source=15, pixel_floor=10, empty_small_cell_fill=10))
        self.assertEqual(select_batch.quota_fields_of(RULE)['disulfide_design_mirror']['field'], 'category')

    def test_a_rule_without_the_sections_turns_them_off(self):
        old = {k: v for k, v in RULE.items() if k not in ('pixel_priority', 'empty_small_cell_exception',
                                                            'conclusion_quota')}
        caps = select_batch.caps_of(old)
        self.assertEqual((caps['pixel_floor'], caps['empty_small_cell_fill']), (0, 0))
        self.assertEqual(select_batch.quota_fields_of(old), {})


def rows6(specs):
    """Synthetic candidates: (cell, family, source, pixel[, extra spec fields])."""
    out = []
    for i, s in enumerate(specs):
        cell, fam, src, pixel = s[:4]
        spec = dict(id='%s-%s-%d' % (fam, src, i), family=fam, **(s[4] if len(s) > 4 else {}))
        out.append((cell, fam, src, (fam, src, i), spec, pixel))
    return out


def held_with(cells=(), pixels=()):
    """Held with `n` old questions per (cell, pixel), each on its own family and source so no cap is touched."""
    held = select_batch.Held()
    k = 0
    for cell, pixel, n in pixels:
        for _ in range(n):
            held.add(cell, 'old%d' % k, 'old-src%d' % k, pixel=pixel)
            k += 1
    for cell, n in cells:
        for _ in range(n):
            held.add(cell, 'old%d' % k, 'old-src%d' % k)
            k += 1
    return held


class PixelFloorTests(unittest.TestCase):
    """Rule 1 (user 11-15, caps 11-16): inside the cell order, thin pixels first until they reach the floor; until then
    they may pass the cell target and the family-in-cell cap, never family x source, source or NDIM."""
    CAPS = dict(cell_target=100, max_per_family_in_cell=100, max_per_family_source=10, max_per_source=100,
                pixel_floor=3)
    A = 'chemistry inference'

    def test_a_thin_pixel_is_served_before_a_thick_one(self):
        held = held_with(pixels=[(self.A, 'C1 0.1-1', 20), (self.A, 'C6 0.1-1', 1)])
        rows = rows6([(self.A, 'f1', 's%d' % i, 'C1 0.1-1') for i in range(6)] +
                     [(self.A, 'f2', 't%d' % i, 'C6 0.1-1') for i in range(6)])
        chosen, _ = select_batch.select(rows, held, self.CAPS, limit=2)
        self.assertEqual([s['_pixel'] for s in chosen], ['C6 0.1-1'] * 2)
        self.assertEqual(held.pixel['C6 0.1-1'], 3)

    def test_the_thinnest_pixel_goes_first(self):
        held = held_with(pixels=[(self.A, 'C6 0.1-1', 2)])
        rows = rows6([(self.A, 'f1', 's%d' % i, 'C6 0.1-1') for i in range(3)] +
                     [(self.A, 'f2', 't%d' % i, 'C3 1-10') for i in range(3)])
        chosen, _ = select_batch.select(rows, held, self.CAPS, limit=3)
        self.assertEqual([s['_pixel'] for s in chosen], ['C3 1-10'] * 3)

    def test_after_the_floor_the_normal_order_resumes(self):
        held = held_with(pixels=[(self.A, 'C1 0.1-1', 20), (self.A, 'C6 0.1-1', 1)])
        rows = rows6([(self.A, 'f1', 's%d' % i, 'C1 0.1-1') for i in range(6)] +
                     [(self.A, 'f2', 't%d' % i, 'C6 0.1-1') for i in range(6)])
        chosen, _ = select_batch.select(rows, copy.deepcopy(held), self.CAPS)
        self.assertEqual([s['_pixel'] for s in chosen[:2]], ['C6 0.1-1'] * 2)     # 1 -> 3, the floor
        first = {s['id'] for s in chosen[:2]}
        plain, _ = select_batch.select([r for r in rows if r[4]['id'] not in first], copy.deepcopy(held),
                                       dict(self.CAPS, pixel_floor=0))
        self.assertEqual([s['id'] for s in chosen[2:]], [s['id'] for s in plain])   # rule v0.2 order for the rest
        self.assertEqual(Counter(s['_pixel'] for s in chosen[2:]), Counter({'C1 0.1-1': 6, 'C6 0.1-1': 4}))

    def test_with_the_floor_off_the_order_is_that_of_rule_v02(self):
        held = held_with(pixels=[(self.A, 'C6 0.1-1', 1)])
        rows = rows6([(self.A, 'f1', 's%d' % i, 'C1 0.1-1') for i in range(4)] +
                     [(self.A, 'f2', 't%d' % i, 'C6 0.1-1') for i in range(4)])
        off, _ = select_batch.select(rows, copy.deepcopy(held), dict(self.CAPS, pixel_floor=0))
        five, _ = select_batch.select([r[:5] for r in rows], copy.deepcopy(held), dict(self.CAPS, pixel_floor=0))
        self.assertEqual([s['id'] for s in off], [s['id'] for s in five])

    def test_the_cell_order_comes_first(self):
        held = held_with(cells=[('b inference', 60)])
        rows = rows6([('b inference', 'f1', 's1', 'B3 10-100'), ('a inference', 'f2', 's2', 'B8 1-10')])
        held.pixel['B8 1-10'] = 50
        chosen, _ = select_batch.select(rows, held, self.CAPS, limit=1)
        self.assertEqual(chosen[0]['_cell'], 'a inference')

    def test_a_thin_pixel_passes_the_cell_target_and_the_family_cap_up_to_the_floor(self):
        caps = dict(self.CAPS, max_per_family_in_cell=2)
        held = held_with(cells=[(self.A, 79)], pixels=[(self.A, 'C6 0.1-1', 1), (self.A, 'C1 0.1-1', 20)])  # full
        rows = rows6([(self.A, 'f1', 't%d' % i, 'C6 0.1-1') for i in range(5)] +       # one family: 2 is its cap
                     [(self.A, 'f2', 'u1', 'C1 0.1-1')])                              # thick pixel: no exception
        chosen, blocked = select_batch.select(rows, held, caps)
        self.assertEqual([s['_pixel'] for s in chosen], ['C6 0.1-1'] * 2)              # 1 -> 3, the floor
        self.assertEqual(held.pixel['C6 0.1-1'], 3)
        self.assertEqual([s['_exception']['kind'] for s in chosen], ['pixel', 'pixel'])
        self.assertEqual(chosen[0]['_exception']['waived'], ['格子 100'])
        self.assertEqual(blocked['格子已满 100'], 4)                                  # 3 past the floor + the thick one
        held = held_with(pixels=[(self.A, 'C6 0.1-1', 1)])
        held.add(self.A, 'f1', 'old1')
        held.add(self.A, 'f1', 'old2')                                                  # f1 at its cap, cell open
        chosen, _ = select_batch.select(rows[:5], held, caps)
        self.assertEqual(len(chosen), 2)
        self.assertEqual(chosen[0]['_exception']['waived'], ['格内单族 2'])

    def test_family_source_source_and_ndim_still_bind_for_a_thin_pixel(self):
        caps = dict(self.CAPS, max_per_family_source=1, max_per_source=2, cell_target=1, max_per_family_in_cell=1)
        held = held_with(cells=[(self.A, 1)])
        rows = rows6([(self.A, 'f1', 's1', 'C6 0.1-1')] * 2 +                                  # family x source 1
                     [(self.A, f, 's2', 'C6 0.1-1') for f in ('f2', 'f3', 'f5')] +              # source 2
                     [(self.A, 'network_dimensionality', 'c1', 'C6 0.1-1')] * 2)                # NDIM
        chosen, blocked = select_batch.select(rows, held, dict(caps, pixel_floor=50))
        self.assertEqual(len(chosen), 4)                                                        # 1 + 2 + 1
        self.assertTrue(all(s['_exception']['kind'] == 'pixel' for s in chosen))
        self.assertEqual((blocked['族×来源上限 1'], blocked['来源上限 2'], blocked['NDIM 每晶体最多一道']), (1, 1, 1))
        self.assertEqual(blocked['格子已满 1'] + blocked['格内单族上限 1'], 0)

    def test_a_pixel_at_the_floor_before_the_batch_gets_no_exception(self):
        held = held_with(cells=[(self.A, 100)], pixels=[(self.A, 'C6 0.1-1', 3)])
        chosen, blocked = select_batch.select(rows6([(self.A, 'f1', 's9', 'C6 0.1-1')]), held, self.CAPS)
        self.assertEqual((chosen, blocked['格子已满 100']), ([], 1))

    def test_the_regression_list_names_pixels_with_capacity_below_the_floor(self):
        class Index:
            capacity = Counter({'C6 0.1-1': 54, 'B8 1-10': 2200, 'P3 1-10': 0})
            all_pixels = staticmethod(lambda: ['C6 0.1-1', 'B8 1-10', 'P3 1-10', 'M1 0.1-1'])
        counts = Counter({'C6 0.1-1': 9, 'B8 1-10': 10, 'M1 0.1-1': 300})
        self.assertEqual(select_batch.below_floor(Index, counts, 10), ['C6 0.1-1'])


class EmptySmallCellTests(unittest.TestCase):
    """Rule 2 (user 11-16): a candidate that fills an empty pixel x ability small cell may pass the cell target and the
    family-in-cell cap, up to `fill` per small cell; family x source, source and NDIM stay."""
    CAPS = dict(cell_target=4, max_per_family_in_cell=3, max_per_family_source=1, max_per_source=2,
                pixel_floor=0, empty_small_cell_fill=2)
    BIO = 'biology inference'

    def full(self):
        return held_with(pixels=[(self.BIO, 'B1 0.1-1', 4)])                 # cell at target, B3 10-100 empty

    def test_an_empty_small_cell_passes_the_cell_target(self):
        held = self.full()
        rows = rows6([(self.BIO, 'guinier_intensity', '6JOB', 'B3 10-100'),
                      (self.BIO, 'guinier_intensity', '7DQO', 'B3 10-100'),
                      (self.BIO, 'salt_bridge', '1ABC', 'B1 0.1-1')])
        chosen, blocked = select_batch.select(rows, held, self.CAPS)
        self.assertEqual(sorted(s['id'] for s in chosen),
                         ['guinier_intensity-6JOB-0', 'guinier_intensity-7DQO-1'])
        self.assertTrue(all(s['_exception']['key'] == 'B3 10-100 inference' for s in chosen))
        self.assertEqual(held.cell[self.BIO], 6)
        self.assertEqual({s['_exception']['kind'] for s in chosen}, {'small'})
        self.assertEqual(held.small[('B3 10-100', 'inference')], 2)
        self.assertEqual(blocked['格子已满 4'], 1)                           # the B1 candidate: no exception

    def test_the_exception_stops_at_the_fill(self):
        rows = rows6([(self.BIO, 'f%d' % i, 's%d' % i, 'B3 10-100') for i in range(5)])
        chosen, blocked = select_batch.select(rows, self.full(), self.CAPS)
        self.assertEqual(len(chosen), 2)
        self.assertEqual(blocked['格子已满 4'], 3)

    def test_family_source_source_and_ndim_still_bind_the_family_cap_does_not(self):
        caps = dict(self.CAPS, empty_small_cell_fill=10)
        held = self.full()
        held.add(self.BIO, 'f3', 'x', pixel='B1 0.1-1')
        held.add(self.BIO, 'f3', 'y', pixel='B1 0.1-1')
        held.add(self.BIO, 'f3', 'z', pixel='B1 0.1-1')                      # f3 at the family-in-cell cap 3
        rows = rows6([(self.BIO, 'f1', 's1', 'B3 10-100')] * 2 +                                 # family x source
                     [(self.BIO, f, 's2', 'B3 10-100') for f in ('f2', 'f4', 'f5')] +             # source
                     [(self.BIO, 'f3', 't1', 'B3 10-100')] +                                      # family in cell
                     [(self.BIO, 'network_dimensionality', 'c1', 'B3 10-100')] * 2)               # NDIM
        chosen, blocked = select_batch.select(rows, held, caps)
        self.assertEqual(len(chosen), 5)
        self.assertTrue(all(s['_exception']['key'] == 'B3 10-100 inference' for s in chosen))
        fams = Counter(s['family'] for s in chosen)
        self.assertEqual((fams['f1'], fams['f3'], fams['network_dimensionality']), (1, 1, 1))   # f3 over its cap
        f3 = next(s for s in chosen if s['family'] == 'f3')
        self.assertEqual(f3['_exception']['waived'], ['格子 4', '格内单族 3'])
        self.assertEqual(blocked['族×来源上限 1'], 1)
        self.assertEqual(blocked['来源上限 2'], 1)
        self.assertEqual(blocked['格内单族上限 3'], 0)
        self.assertEqual(blocked['NDIM 每晶体最多一道'], 1)

    def test_a_small_cell_that_held_a_question_gets_no_exception(self):
        held = self.full()
        held.add(self.BIO, 'old', 'old', pixel='B3 10-100')                   # B3 10-100 inference: 1 already
        chosen, blocked = select_batch.select(rows6([(self.BIO, 'f1', 's1', 'B3 10-100')]), held, self.CAPS)
        self.assertEqual((chosen, blocked['格子已满 4']), ([], 1))

    def test_another_ability_of_the_same_pixel_is_a_different_small_cell(self):
        held = self.full()
        held.add('biology design', 'old', 'old', pixel='B3 10-100')
        chosen, _ = select_batch.select(rows6([(self.BIO, 'f1', 's1', 'B3 10-100')]), held, self.CAPS)
        self.assertEqual(len(chosen), 1)

    def test_no_pixel_no_exception(self):
        chosen, blocked = select_batch.select(rows6([(self.BIO, 'f1', 's1', None)]), self.full(), self.CAPS)
        self.assertEqual((chosen, blocked['格子已满 4']), ([], 1))

    def test_an_open_cell_picks_without_marking_an_exception(self):
        chosen, _ = select_batch.select(rows6([(self.BIO, 'f1', 's1', 'B3 10-100')]), select_batch.Held(), self.CAPS)
        self.assertNotIn('_exception', chosen[0])

    def test_a_candidate_under_both_rules_counts_as_an_empty_small_cell(self):
        rows = rows6([(self.BIO, 'f1', 's1', 'B3 10-100')])
        chosen, _ = select_batch.select(rows, self.full(), dict(self.CAPS, pixel_floor=10))
        self.assertEqual(chosen[0]['_exception']['kind'], 'small')


class RestorePrunedTests(unittest.TestCase):
    """restore_pruned (user 11-16): listed pruned instances come back as candidates and are logged one by one."""
    PRUNED = dict(batches={'pilot-v56': dict(ids={'EN-6JOB-GUIN-05': 'rank'}),
                           'stabilize-11-08': dict(ids={'EN-6JOB-GUIN-09': 'rank', 'EN-OTHER': 'x'})})

    def test_the_index_names_batch_and_reason(self):
        index = select_batch.pruned_index(self.PRUNED)
        self.assertEqual(index['EN-6JOB-GUIN-09'], ('stabilize-11-08', 'rank'))
        self.assertEqual(len(index), 3)

    def test_the_log_says_what_happened_to_each(self):
        caps = dict(cell_target=10, max_per_family_in_cell=10, max_per_family_source=1, max_per_source=10)
        rows = [('biology inference', 'guinier_intensity', '6JOB', ('g', 5), dict(id='EN-6JOB-GUIN-05', family='g'),
                 'B3 10-100'),
                ('biology inference', 'guinier_intensity', '6JOB', ('g', 9), dict(id='EN-6JOB-GUIN-09', family='g'),
                 'B3 10-100')]
        trace = {}
        chosen, _ = select_batch.select(rows, select_batch.Held(), caps, trace=trace)
        pruned = select_batch.pruned_index(self.PRUNED)
        out = select_batch.restore_report({'EN-6JOB-GUIN-05', 'EN-6JOB-GUIN-09', 'EN-GONE', 'EN-IN'},
                                          {'EN-6JOB-GUIN-05', 'EN-6JOB-GUIN-09'}, pruned, {'EN-IN'}, rows, chosen, trace)
        got = {r['id']: r['outcome'] for r in out['rows']}
        self.assertEqual(sum(o.startswith('选中') for o in got.values()), 1)
        self.assertEqual(sum(o.startswith('挡下：族×来源上限 1') for o in got.values()), 1)
        self.assertEqual(got['EN-IN'], '已在实例清单里')
        self.assertTrue(got['EN-GONE'].startswith('不在剪除记录里'))
        row = next(r for r in out['rows'] if r['id'] == 'EN-6JOB-GUIN-09')
        self.assertEqual((row['pruned_in'], row['registered'], row['pixel']), ('stabilize-11-08', True, 'B3 10-100'))

    def test_the_handoff_check_accepts_exactly_the_restored_ids(self):
        import check_handoff
        manifest = ['EN-6JOB-GUIN-05', 'EN-OTHER', 'EN-NEW']
        self.assertEqual(check_handoff.pruned_back(self.PRUNED, manifest), ['EN-6JOB-GUIN-05', 'EN-OTHER'])
        self.assertEqual(check_handoff.pruned_back(self.PRUNED, manifest, {'EN-6JOB-GUIN-05': ''}), ['EN-OTHER'])


class ConclusionQuotaTests(unittest.TestCase):
    """Rule 3 (user 11-16): a registered family's new picks are equal per conclusion, set by the scarcest one.

    Synthetic rows for disulfide_design_mirror: the family is on branch claude/optimistic-almeida-505f04, not on main."""
    CAPS = dict(cell_target=1000, max_per_family_in_cell=1000, max_per_family_source=10, max_per_source=100)
    FAM = 'disulfide_design_mirror'
    QUOTA = {FAM: dict(field='category', values=['pass', 'ca_out', 'cb_out', 'both_out'])}

    def mirror(self, counts, same_source=()):
        specs = []
        for value, n in counts.items():
            for i in range(n):
                src = 'P0' if value in same_source else '%s-%d' % (value, i)
                specs.append(('biology inference', self.FAM, src, 'B1 0.1-1', dict(category=value)))
        return rows6(specs)

    def test_each_conclusion_gets_the_count_of_the_scarcest(self):
        trace = {}
        rows = self.mirror({'pass': 5, 'ca_out': 2, 'cb_out': 4, 'both_out': 3})
        chosen, blocked = select_batch.select(rows, select_batch.Held(), self.CAPS, quota_fields=self.QUOTA,
                                              trace=trace)
        self.assertEqual(Counter(s['category'] for s in chosen), Counter(dict.fromkeys(self.QUOTA[self.FAM]['values'], 2)))
        self.assertEqual(blocked['结论配额 %s' % self.FAM], 14 - 8)
        self.assertEqual(trace['quota'][self.FAM]['limit'], 2)
        self.assertEqual(trace['quota'][self.FAM]['candidates']['ca_out'], 2)

    def test_a_cap_that_stops_the_scarcest_short_lowers_all(self):
        caps = dict(self.CAPS, max_per_family_source=1)
        held = select_batch.Held()
        rows = self.mirror({'pass': 5, 'ca_out': 3, 'cb_out': 4, 'both_out': 3}, same_source=('ca_out',))
        chosen, _ = select_batch.select(rows, held, caps, quota_fields=self.QUOTA)
        self.assertEqual(Counter(s['category'] for s in chosen), Counter(dict.fromkeys(self.QUOTA[self.FAM]['values'], 1)))
        self.assertEqual(held.cell['biology inference'], 4)                   # held reflects the final run only

    def test_a_declared_conclusion_without_candidates_stops_the_family(self):
        rows = self.mirror({'pass': 5, 'cb_out': 4, 'both_out': 3})
        chosen, _ = select_batch.select(rows, select_batch.Held(), self.CAPS, quota_fields=self.QUOTA)
        self.assertEqual(chosen, [])
        chosen, _ = select_batch.select(rows, select_batch.Held(), self.CAPS, quota_fields={self.FAM: 'category'})
        self.assertEqual(Counter(s['category'] for s in chosen), Counter({'pass': 3, 'cb_out': 3, 'both_out': 3}))

    def test_unregistered_families_are_untouched(self):
        rows = self.mirror({'pass': 5, 'ca_out': 1}) + rows6([('biology inference', 'other', 'o%d' % i, None,
                                                              dict(category='pass')) for i in range(4)])
        chosen, _ = select_batch.select(rows, select_batch.Held(), self.CAPS, quota_fields=self.QUOTA)
        self.assertEqual(Counter(s['family'] for s in chosen), Counter(other=4))  # mirror: ca_out 1, rest 0 -> 0
        chosen, _ = select_batch.select(rows, select_batch.Held(), self.CAPS, quota_fields={self.FAM: 'category'})
        self.assertEqual(Counter((s['family'], s['category']) for s in chosen),
                         Counter({('other', 'pass'): 4, (self.FAM, 'pass'): 1, (self.FAM, 'ca_out'): 1}))


class PixelIndexTests(unittest.TestCase):
    """Predicted pixel of a proposal, and the pixel of an admitted question as the sunburst map reports it."""

    @classmethod
    def setUpClass(cls):
        cls.tree = select_batch.subdomain_map.Tree(select_batch.subdomain_map.read(select_batch.subdomain_map.TAXONOMY))

    def test_scale_from_the_same_structure_then_the_family_then_the_registry(self):
        rows = [dict(family='guinier_intensity', structure='6JOB', cells={'materials 10-100': 2}, estimated_admissible=2),
                dict(family='guinier_intensity', structure='1A34', cells={'biology 1-10': 1, 'biology 10-100': 3},
                     estimated_admissible=3)]
        index = select_batch.PixelIndex(self.tree, rows, [dict(engine_families=['salt_bridge'], scale_cells=['1-10'])])
        self.assertEqual(index.pixel('guinier_intensity', '6JOB'), 'B3 10-100')
        self.assertEqual(index.scale('guinier_intensity', '9BKX'), '10-100')        # family's most frequent
        self.assertEqual(index.scale('salt_bridge', '1ABC'), '1-10')                # registry, single scale
        self.assertIsNone(index.scale('unknown_family', '1ABC'))
        self.assertGreater(index.capacity['B3 10-100'], 0)

    def test_a_scale_that_is_not_meaningful_gives_no_pixel(self):
        l1, v = next((k, v) for k, v in self.tree.level1.items() if len(v['scales']) < 4)
        bad = next(s for s in select_batch.subdomain_map.SCALES if s not in v['scales'])
        self.assertIsNone(select_batch.PixelIndex(self.tree, []).meaningful(l1, bad))

    def test_admitted_questions_land_in_the_pixels_of_the_published_map(self):
        index = select_batch.PixelIndex(self.tree, [])
        catalog = json.loads((ROOT / 'docs/data/catalog.json').read_text(encoding='utf-8'))['questions']
        mine = Counter(index.of_question(q) for q in catalog if q.get('lifecycle') == 'active')
        published = json.loads((ROOT / 'docs/data/subdomain-map.json').read_text(encoding='utf-8'))['pixels']
        for p in published:
            if p['meaningful']:
                self.assertEqual(mine['%s %s' % (p['l1'], p['scale'])], p['questions'], p)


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
