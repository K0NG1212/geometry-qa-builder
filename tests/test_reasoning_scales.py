"""Every family must give a numeric reasoning scale inside the 0.1-1000 nm window (S11 prep, 2026-11-15).

S10 found polyhedral_linkage (F12, all 54 instances) and the coordination_change branch of polymorph_comparison (F7,
8 instances) writing scales.reasoning_nm = None: review_system.cell() put them out of range and admission, pruning
and the scale statistics could not place them. This module guards against it three ways, all in well under a minute:
  * a source scan of task_families/ for a literal reasoning_nm=None;
  * the two repaired families on textbook crystals, with values a hand calculation gives;
  * one built instance per family that has specs in templates/family-manifest.json, plus the two protein families
    whose enumerators are cheap (salt_bridge, crosslink_design).
stacking_sequence and intercalation_choice are covered by the source scan only: their enumerators scan every crystal
(17 s and 78 s) and their scales are numeric expressions (cell edge, layer spacing)."""
import ast
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import enumerators  # noqa: E402
from review_system import cell  # noqa: E402
from task_families import FAMILIES, linkage, polymorph  # noqa: E402
from task_families.polyhedra import environment  # noqa: E402

SEED = 'geobench-family-v1'
CRYSTALS = {c['cod']: c for c in enumerators.load_crystals(ROOT)}


def assert_window(test, built, label):
    r = built['scales']['reasoning_nm']
    test.assertIsInstance(r, (int, float), '%s: reasoning_nm is %r' % (label, r))
    test.assertTrue(0.1 <= r < 1000, '%s: reasoning_nm %r outside 0.1-1000 nm' % (label, r))
    test.assertNotEqual(cell(r), 'out-of-range', label)
    test.assertTrue(built['scales'].get('reasoning_definition'), label)


class SourceScanTests(unittest.TestCase):
    def test_no_literal_none_reasoning_scale(self):
        found = []
        for path in sorted((ROOT / 'task_families').glob('*.py')):
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                if isinstance(node, ast.keyword) and node.arg == 'reasoning_nm' \
                        and isinstance(node.value, ast.Constant) and node.value.value is None:
                    found.append('%s:%d' % (path.name, node.value.lineno))
        self.assertEqual(found, [])


class LinkageScaleTests(unittest.TestCase):
    def build(self, cod, X):
        cr = linkage.Crystal(ROOT, CRYSTALS[cod]['asset'], CRYSTALS[cod]['name'])
        row = next(i + 1 for i, (e, _) in enumerate(cr.rows) if e == X)
        _, s = enumerators.crystal_base(CRYSTALS[cod], 'polyhedral_linkage', 'LINK-%s-%d' % (X, row))
        return cr, linkage.build(dict(s, centre=X, row=row, target_position=1), ROOT, SEED)

    def test_perovskite_spans_three_cell_edges(self):
        # TiO6 shares its six corners with the octahedra at +-a along x, y, z; the farthest pair of vertices are the
        # outer apices of two opposite neighbours, 1.5 a from Ti on either side: 3 a.
        cr, built = self.build('1574067', 'Ti')
        self.assertAlmostEqual(built['scales']['reasoning_nm'], 3 * cr.cell.params['a'] / 10, places=6)
        self.assertEqual(cell(built['scales']['reasoning_nm']), '1-10')

    def test_textbook_crystals_in_window(self):
        for cod, X in (('9004141', 'Ti'), ('9007496', 'Al'), ('5000035', 'Si'), ('9007060', 'Ca')):
            cr, built = self.build(cod, X)
            assert_window(self, built, '%s %s' % (cod, X))
            # the linked neighbours reach beyond the centre polyhedron alone
            P = built['checks']['partner']
            polys = cr.polyhedra(X, P)
            centre = built['checks']['row'] - 1
            alone = linkage.linked_span(cr.cell, {centre: polys[centre]}, centre, shifts=[(0, 0, 0)])
            self.assertGreater(built['scales']['reasoning_nm'], alone + 0.1, '%s %s' % (cod, X))


class PolymorphScaleTests(unittest.TestCase):
    def spec(self, cod1, cod2, X):
        _, s = enumerators.crystal_base(CRYSTALS[cod1], 'polymorph_comparison', 'POLY-%s-CN-%s' % (cod2, X))
        other = dict(cod=cod2, asset=CRYSTALS[cod2]['asset'], name=CRYSTALS[cod2]['name'])
        return dict(s, other=other, ask='coordination_change', centre=X, target_position=1)

    def test_quartz_to_stishovite_is_the_octahedron_diagonal(self):
        # SiO6 in stishovite (COD 1544731, table 1) is centrosymmetric: its largest extent is twice the longest Si-O
        # bond, larger than the SiO4 tetrahedron of quartz (COD 5000035).
        built = polymorph.build(self.spec('1544731', '5000035', 'Si'), ROOT, SEED)   # table 1: lower COD
        st = polymorph.Phase(ROOT, CRYSTALS['1544731'], 1)
        longest = max(max(x[0] for x in environment(st.cell, st.rows, i, 'O')['vertices'])
                      for i, (e, _) in enumerate(st.rows) if e == 'Si')
        self.assertAlmostEqual(built['scales']['reasoning_nm'], 2 * longest / 10, places=6)
        self.assertEqual(cell(built['scales']['reasoning_nm']), '0.1-1')

    def test_both_asks_in_window(self):
        assert_window(self, polymorph.build(self.spec('1008755', '9003985', 'Al'), ROOT, SEED), 'Al CN')
        _, s = enumerators.crystal_base(CRYSTALS['1544731'], 'polymorph_comparison', 'POLY-5000035-DENS')
        other = dict(cod='5000035', asset=CRYSTALS['5000035']['asset'], name=CRYSTALS['5000035']['name'])
        assert_window(self, polymorph.build(dict(s, other=other, ask='density_ratio', target_position=1), ROOT, SEED),
                      'density')


class EveryFamilyTests(unittest.TestCase):
    def test_one_instance_per_manifest_family(self):
        items = json.loads((ROOT / 'templates' / 'family-manifest.json').read_text(encoding='utf-8'))['items']
        by = {}
        for it in items:
            by.setdefault(it['family'], []).append(it)
        self.assertGreater(len(by), 30)
        for family, specs in sorted(by.items()):
            with self.subTest(family=family):
                built = None
                for spec in specs[:5]:          # a manifest entry the current code refuses is pruning's business
                    try:
                        built = FAMILIES[family]['build'](spec, ROOT, SEED)
                        break
                    except ValueError:
                        continue
                self.assertIsNotNone(built, '%s: none of the first five specs builds' % family)
                assert_window(self, built, family)

    def test_protein_families(self):
        structures = enumerators.load_structures(ROOT)
        for family in ('salt_bridge', 'crosslink_design'):
            with self.subTest(family=family):
                built = None
                for s in structures:
                    for spec in enumerators.ENUMERATORS[family](ROOT, s):
                        try:
                            built = FAMILIES[family]['build'](spec, ROOT, SEED)
                            break
                        except ValueError:
                            continue
                    if built:
                        break
                self.assertIsNotNone(built)
                assert_window(self, built, family)


if __name__ == '__main__':
    unittest.main()
