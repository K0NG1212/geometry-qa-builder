"""bond_rotation_design (2026-11-15): the closed-form reach, the rotatability and topology rules, enumeration, the cell
the selection tool assigns, and the generator against the independent checker (checkers/torsion_design.py, same author,
different algorithms: Tarjan bridges and a numerical rotation scan)."""
import json
import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
import checkers  # noqa: E402
import enumerators  # noqa: E402
from checkers.common import CheckError  # noqa: E402
from task_families import FAMILIES, kit, torsion_design as td  # noqa: E402

SEED = 'geobench-family-v1'
FAMILY = 'bond_rotation_design'
_CACHE = {}


def proposals():
    if 'all' not in _CACHE:
        _CACHE['all'] = enumerators.propose(ROOT, [FAMILY])[FAMILY]
    return _CACHE['all']


def build(spec, position=1):
    return td.build(dict(spec, target_position=position), ROOT, SEED)


def run_checker(spec, built, question=None, options=None, label=None, inputs=None):
    packet = dict(id=spec['id'], family=FAMILY, ability='design', question=question or built['question'],
                  scope=built['scope'], inputs=inputs or built['inputs'], options=options or built['options'],
                  response_format='one label: A/B/C/D')
    key = dict(id=spec['id'], family=FAMILY, correct_label=label or built['correct_label'],
               input_hashes=built['input_hashes'], numeric_answer=None)
    return checkers.CHECKERS[FAMILY](packet, key)


class ReachTests(unittest.TestCase):
    def test_closed_form_matches_a_rotation_scan(self):
        pts = [(0.3, -1.1, 0.4), (0.0, 0.0, 0.0), (1.5, 0.0, 0.0), (2.2, 1.3, -0.6)]
        lo, hi = td.axis_reach(pts, 0, 3, 1, 2)
        ax = (1.0, 0.0, 0.0)
        scan = []
        for k in range(3600):
            t = math.radians(k / 10)
            y, z = pts[3][1] * math.cos(t) - pts[3][2] * math.sin(t), pts[3][1] * math.sin(t) + pts[3][2] * math.cos(t)
            scan.append(math.dist(pts[0], (pts[3][0], y, z)))
        self.assertAlmostEqual(lo, min(scan), places=4)
        self.assertAlmostEqual(hi, max(scan), places=4)
        self.assertEqual(ax[0], 1.0)

    def test_atom_on_the_axis_cannot_move(self):
        pts = [(0.0, 0.0, 0.0), (1.5, 0.0, 0.0), (2.0, 1.4, 0.0)]
        lo, hi = td.axis_reach(pts, 0, 2, 0, 1)
        self.assertAlmostEqual(lo, hi, places=9)


class EnumerationTests(unittest.TestCase):
    def test_only_neutral_qm7x_and_every_proposal_builds(self):
        props = proposals()
        self.assertGreaterEqual(len(props), 100)
        for k, p in enumerate(props):
            self.assertTrue(p['molecule'].startswith('QM7X-'), p['id'])
            self.assertIn(p['target'], td.TARGETS)
            r = build(p, 1 + k % 4)
            self.assertIn(r['correct_label'], 'ABCD')
            self.assertTrue(0.1 <= r['scales']['reasoning_nm'] <= 1000, p['id'])
            self.assertIsInstance(r['scales']['reasoning_nm'], float)
            rules = [o['rule'] for o in r['option_audit']]
            self.assertIn('insufficient_rotation', rules, p['id'])

    def test_option_sets_and_signatures_never_repeat_within_a_molecule(self):
        seen, sigs = set(), set()
        for p in proposals():
            key = (p['molecule'], frozenset(tuple(b) for b in p['bonds']))
            self.assertNotIn(key, seen, p['id'])
            seen.add(key)
            sig = enumerators.signature(p)
            self.assertNotIn(sig, sigs, p['id'])
            sigs.add(sig)

    def test_at_most_twelve_per_molecule(self):
        counts = {}
        for p in proposals():
            counts[p['molecule']] = counts.get(p['molecule'], 0) + 1
        self.assertLessEqual(max(counts.values()), td.PER_MOLECULE)

    def test_sampl9_is_refused(self):
        m = next(m for m in enumerators.load_molecules(ROOT) if m['molecule'].startswith('SAMPL9'))
        self.assertEqual(list(enumerators.bond_rotation_design(ROOT, m)), [])
        spec = dict(proposals()[0], molecule=m['molecule'])
        with self.assertRaises(ValueError):
            build(spec)

    def test_every_proposal_lands_in_chemistry_design(self):
        import subdomain_map
        from select_batch import cell_of_structure
        tree = subdomain_map.Tree(subdomain_map.read(subdomain_map.TAXONOMY))
        for p in proposals():
            self.assertEqual(cell_of_structure(tree, FAMILY, enumerators.structure_of(p)), 'chemistry design', p['id'])


class LeakAndDuplicateTests(unittest.TestCase):
    def test_attachment_name_is_the_molecule_asset_and_tells_nothing(self):
        sys.path.insert(0, str(ROOT / 'tests'))
        from test_qa_folders import telltale       # the same rule tests/test_qa_folders applies to the bank
        for p in proposals():
            r = build(p)
            [inp] = r['inputs']
            self.assertEqual(inp['name'], Path(p['asset']).name)
            self.assertRegex(inp['name'], r'^QM7X-\d{4}\.xyz$')
            self.assertEqual(telltale([inp['name']], r['option_audit']), set(), p['id'])

    def test_audit_finds_no_near_duplicates(self):
        from review_system import audit
        qs = []
        for p in proposals():
            r = build(p)
            qs.append(SimpleNamespace(id=p['id'], instance=p['id'], family=FAMILY, domain='chemistry', question=r['question'],
                                      scope=r['scope'], options=r['options'], teacher=dict(input_hashes=r['input_hashes'])))
        self.assertEqual(audit.check_duplicates(qs), [])


class IndependentCheckerTests(unittest.TestCase):
    def test_checker_agrees_on_every_proposal(self):
        for k, p in enumerate(proposals()):
            r = build(p, 1 + k % 4)
            self.assertEqual(run_checker(p, r)['label'], r['correct_label'], p['id'])

    def test_checker_rejects_a_wrong_key(self):
        p = proposals()[0]
        r = build(p)
        wrong = next(l for l in 'ABCD' if l != r['correct_label'])
        with self.assertRaises(CheckError):
            run_checker(p, r, label=wrong)

    def test_checker_rejects_a_target_without_margin(self):
        """Move T up to the best competing rotor's reach: then two bonds reach, or one lacks the margin."""
        for p in proposals()[:30]:
            r = build(p)
            rotors = [b['reach_min_A'] for b in r['checks']['bonds'] if b['kind'] == 'rotor']
            second = sorted(rotors)[1]
            t = '%.1f' % (math.floor(second * 10 + 1) / 10)
            if t not in {'%.1f' % x for x in td.TARGETS}:
                continue
            q = r['question'].replace('within %.1f Å' % p['target'], 'within %s Å' % t)
            with self.assertRaises(CheckError):
                run_checker(p, r, question=q)
            return
        self.skipTest('no proposal with a usable shifted target')

    def test_checker_rejects_an_edited_attachment(self):
        p = proposals()[0]
        r = build(p)
        bad = [dict(r['inputs'][0], text=r['inputs'][0]['text'].replace('.', ',', 1))]
        with self.assertRaises((CheckError, ValueError)):
            run_checker(p, r, inputs=bad)

    def test_checker_rejects_a_conjugated_single_bond_option(self):
        """Spec 5.6: an acyclic option that is neither rotatable nor a short C/N double bond is refused."""
        for p in proposals():
            r = build(p)
            elements, points = kit.parse_xyz(r['inputs'][0]['text'])
            g = td.Graph(elements, points, 0)
            offered = {o['value'] for o in r['options']}
            for x, y in sorted(g.edges):
                if 'H' in (elements[x], elements[y]) or g.in_ring(x, y) or g.rotatable(x, y):
                    continue
                if g.names.bond_order(x, y) != 1:
                    continue
                value = td.label(g, (x, y))
                if value in offered:
                    continue
                wrong = next(o for o in r['options'] if o['label'] != r['correct_label'])
                options = [dict(o, value=value) if o is wrong else o for o in r['options']]
                with self.assertRaises(CheckError):
                    run_checker(p, r, options=options)
                return
        self.skipTest('no conjugated single bond found')


class RegistrationTests(unittest.TestCase):
    def test_family_is_registered_everywhere(self):
        self.assertEqual(FAMILIES[FAMILY]['ability'], 'design')
        self.assertIn(FAMILY, checkers.CHECKERS)
        self.assertIn(FAMILY, enumerators.ENUMERATORS)
        reg = json.loads((ROOT / 'templates/registry.json').read_text(encoding='utf-8'))
        row = next(t for t in reg['templates'] if t['id'] == FAMILY)
        self.assertEqual(row['independent_checker'], 'checkers/torsion_design.py:bond_rotation_design')
        amap = json.loads((ROOT / 'templates/admission-map.json').read_text(encoding='utf-8'))
        self.assertEqual(amap['families'][FAMILY]['domain'], 'chemistry')
        self.assertTrue((ROOT / 'templates/family-specs/bond_rotation_design.md').exists())

    def test_checker_does_not_import_the_generator(self):
        src = (ROOT / 'checkers/torsion_design.py').read_text(encoding='utf-8')
        self.assertNotIn('task_families', src)
        self.assertNotIn('enumerators', src)


if __name__ == '__main__':
    unittest.main()
