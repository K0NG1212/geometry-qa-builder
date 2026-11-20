"""Instance enumerators: deterministic proposals, no duplicates of the manifest, and every sampled proposal the
family accepts passes the independent checker."""
import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
import checkers  # noqa: E402
import enumerators  # noqa: E402
import family_engine  # noqa: E402
import verify_all  # noqa: E402
from task_families import FAMILIES, kit  # noqa: E402

CAPACITY = json.loads((ROOT / 'docs/data/enumeration-capacity.json').read_text(encoding='utf-8'))
PROPOSALS = enumerators.propose(ROOT)


class ProposalTests(unittest.TestCase):
    def test_every_enumerator_targets_a_registered_family(self):
        self.assertTrue(set(enumerators.ENUMERATORS) <= set(FAMILIES))
        self.assertTrue(all(f in checkers.CHECKERS for f in enumerators.ENUMERATORS))

    def test_ids_unique_and_deterministic(self):
        ids = [s['id'] for specs in PROPOSALS.values() for s in specs]
        self.assertEqual(len(ids), len(set(ids)))
        again = enumerators.propose(ROOT)
        self.assertEqual({f: [s['id'] for s in v] for f, v in again.items()}, {f: [s['id'] for s in v] for f, v in PROPOSALS.items()})

    def test_structures_are_committed_assets_with_source(self):
        for s in enumerators.load_structures(ROOT):
            self.assertTrue((ROOT / 'docs' / s['asset']).exists(), s['pdb'])
            self.assertTrue(s['source'].startswith('https://') and s['license'], s['pdb'])

    def test_manifest_instances_are_recognised_as_duplicates(self):
        manifest = json.loads((ROOT / 'templates/family-manifest.json').read_text(encoding='utf-8'))
        existing = {enumerators.signature(x) for x in manifest['items']}
        torsion = [x for x in manifest['items'] if x['family'] == 'backbone_torsion'][0]
        twin = [s for s in PROPOSALS['backbone_torsion'] if s['pdb'] == torsion['pdb'] and s['residue'] == torsion['residue']
                and s['torsion'] == torsion['torsion']]
        self.assertEqual(len(twin), 1)
        self.assertIn(enumerators.signature(twin[0]), existing)

    def test_fret_proposals_offer_r0_on_both_sides(self):
        for s in PROPOSALS['fret_efficiency'][:200]:
            self.assertTrue(len(s['R0_choices']) >= 2)

    def test_fret_caps_per_structure_and_target(self):
        eff = Counter(enumerators.structure_of(s) for s in PROPOSALS['fret_efficiency'])
        self.assertLessEqual(max(eff.values()), enumerators.FRET_EFFICIENCY_CAP)
        design = Counter((enumerators.structure_of(s), s['target']) for s in PROPOSALS['fret_design'])
        self.assertLessEqual(max(design.values()), enumerators.FRET_DESIGN_CAP)
        full = {s for s in eff if all(design[(s, t)] == enumerators.FRET_DESIGN_CAP for t in enumerators.TARGETS)}
        self.assertGreaterEqual(len(full), 40)        # 46 of 66 on 2026-11-11; the rest are small proteins and nucleic acids
        # The eight largest structures (77k-161k CA pairs, the reason for the caps) fill every target.
        self.assertLessEqual({'6A6M', '5W79', '3KFB', '6EI3', '4IKY', '3W4T', '9MMZ', '3HD6'}, full)

    def test_fret_caps_keep_the_uncapped_specs(self):
        """The capped enumerators propose a subset of what the uncapped ones did, field for field and in the same order,
        so manifest entries made from earlier proposals keep their signature. Reference: the code before 2026-11-11."""
        s = [x for x in enumerators.load_structures(ROOT) if x['pdb'] == '1UBQ'][0]
        residues, numbers = enumerators.residues_of(ROOT, s)
        pairs = [(i, j, r) for i, j, r in enumerators.pairs_by_atom(residues, numbers, 'CA') if 1.0 <= r < 10]
        eff = enumerators.efficiency
        old = []
        for t in enumerators.TARGETS:
            for i, j, r in pairs:
                r0 = enumerators.pick_r0(r, s['pdb'], str(t), str(i), str(j))
                if not r0 or abs(eff(r, r0) - t) > 0.03:
                    continue
                d = abs(eff(r, r0) - t)
                far = [(a, b) for a, b, q in pairs if {a, b}.isdisjoint({i, j}) and abs(eff(q, r0) - t) >= max(1.5 * d, d + 0.05) + 0.02]
                far.sort(key=lambda p: kit.digest(s['pdb'], str(t), str((i, j)), str(p)))
                if len(far) >= 3:
                    old.append(dict(enumerators.base(s, 'fret_design', 'FD-%02d-%d-%d' % (round(t * 100), i, j), enumerators.SCOPE['fret_design']),
                                    atom='CA', r0_nm=r0, target=t, pairs=[[i, j]] + [list(p) for p in far[:3]]))
        new = [x for x in PROPOSALS['fret_design'] if x['pdb'] == '1UBQ']
        self.assertEqual(len(new), 3 * enumerators.FRET_DESIGN_CAP)
        position = {x['id']: k for k, x in enumerate(old)}
        self.assertEqual(new, [old[position[x['id']]] for x in new])
        self.assertEqual([position[x['id']] for x in new], sorted(position[x['id']] for x in new))

    def test_manifest_fret_entries_keep_their_signature(self):
        """A manifest FRET question proposed again (same structure, pair and target) is recognised as a duplicate."""
        manifest = json.loads((ROOT / 'templates/family-manifest.json').read_text(encoding='utf-8'))
        existing = {enumerators.signature(x) for x in manifest['items']}

        def key(x):
            if x['family'] == 'fret_design':
                return 'fret_design', x['pdb'], x['target'], tuple(x['pairs'][0])
            return 'fret_efficiency', x['pdb'], x['donor'][0], x['acceptor'][0]
        held = {key(x) for x in manifest['items'] if x['family'] in ('fret_design', 'fret_efficiency') and x['id'].startswith('EN-')}
        self.assertGreaterEqual(len(held), 8)
        for family in ('fret_design', 'fret_efficiency'):
            for x in PROPOSALS[family]:
                if key(x) in held:
                    self.assertIn(enumerators.signature(x), existing, x['id'])


class SampleTests(unittest.TestCase):
    def test_small_sample_builds_and_passes_the_independent_checker(self):
        picked = []
        for family, specs in PROPOSALS.items():
            picked += sorted(specs, key=lambda s: kit.digest('test', s['id']))[:4]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'manifest.json'
            path.write_text(json.dumps(dict(items=picked), ensure_ascii=False), encoding='utf-8')
            family_engine.run(path, Path(tmp) / 'run', 'test-seed')
            report = verify_all.verify(*verify_all.load(run=Path(tmp) / 'run'))
        self.assertGreater(report['checked'], 10)
        self.assertEqual(report['passed'], report['checked'], report['failed'])

    def test_fret_reaches_every_target_rank(self):
        spec = [s for s in PROPOSALS['fret_efficiency'] if s['pdb'] == '6LYZ'][0]
        got = set()
        for target in (1, 2, 3, 4):
            built = FAMILIES['fret_efficiency']['build'](dict(spec, target_position=target), ROOT, 'rank-test')
            got.add(built['rank']['achieved'] == target)
        self.assertEqual(got, {True})


class PublishedCapacityTests(unittest.TestCase):
    # Measured in the 2026-11-14 probe; per-target evidence: runs/s10-capacity-by-target.json.
    # Probe imbalance must have the specific mechanism below. Production AnswerPositionTests remains unchanged.
    RANK_BOUND = {
        'first_diffraction_peak': 'rank_fallback',
        'assembly_extent': 'rank_fallback',
        'polyhedron_angle': 'strict_rank',
        'layer_gap': 'strict_rank',
        # 2026-11-18 S11 探针：新增 QM7-X 分子后位置已均衡，移出例外
        'assembly_rg': 'strict_rank',
        'guinier_intensity': 'strict_rank',
        'stereo_relationship': 'fixed_categories',
    }

    def test_capacity_probe_is_clean(self):
        t = CAPACITY['totals']
        self.assertEqual(t['checker_pass'], t['checker_checked'])
        self.assertEqual(t['checker_checked'], t['accepted'])
        self.assertEqual(CAPACITY['model_calls'], 0)
        out = {f for f, b in CAPACITY['position_balance'].items() if not b['ok']}
        self.assertEqual(out, set(self.RANK_BOUND) & set(CAPACITY['position_balance']))
        for family in out:
            reason = self.RANK_BOUND[family]
            if reason == 'rank_fallback':
                self.assertTrue(CAPACITY['rank_fallbacks'].get(family), family)
            elif reason == 'strict_rank':
                self.assertTrue(any(
                    n > 0 and 'Target answer rank not reachable' in rejection
                    for row in CAPACITY['rows'] if row['family'] == family
                    for rejection, n in row.get('rejected', {}).items()), family)
            else:
                self.assertEqual(reason, 'fixed_categories')
                self.assertEqual(family, 'stereo_relationship')
                from task_families.stereo import RELATIONS
                self.assertEqual([name for name, _ in RELATIONS],
                                 ['same', 'enantiomer', 'diastereomer', 'constitutional'])
        # Every enumerator is accounted for: it has rows, or it has nothing left to propose.
        self.assertEqual({r['family'] for r in CAPACITY['rows']} | set(CAPACITY['families']['exhausted']),
                         set(enumerators.ENUMERATORS))
        self.assertEqual(CAPACITY['families']['unprobed'], {})
        counts = Counter()
        for f, specs in PROPOSALS.items():
            counts[f] = len(specs)
        # The FRET families are capped per structure since 2026-11-11; a row published before that counts the uncapped
        # proposals of one structure (up to 74496), so it is compared at most at the cap.
        cap = dict(fret_efficiency=enumerators.FRET_EFFICIENCY_CAP, fret_design=len(enumerators.TARGETS) * enumerators.FRET_DESIGN_CAP)
        for r in CAPACITY['rows']:
            self.assertLessEqual(min(r['proposals'], cap.get(r['family'], r['proposals'])), counts[r['family']])


class FamilyHardeningTests(unittest.TestCase):
    """Problems the enumeration probes found (2026-10-04) stay fixed."""

    def test_strict_rank_rejects_unreachable_targets(self):
        with self.assertRaises(ValueError):
            kit.require_rank(dict(strict_rank=True), 4, 2)
        kit.require_rank(dict(strict_rank=True), 3, 3)
        kit.require_rank({}, 4, 2)                                     # hand-written specs keep the nearest-rank fallback

    def test_scattering_q_must_be_stated_exactly(self):
        spec = [s for s in PROPOSALS['guinier_intensity']][0]
        with self.assertRaises(ValueError):
            FAMILIES['guinier_intensity']['build'](dict(spec, q_per_nm=spec['q_per_nm'] + 0.0012, strict_rank=False), ROOT, 'q-test')

    def test_capsid_questions_use_the_major_shell_protein_only(self):
        comps = {(s['assembly'], s['component']) for s in PROPOSALS['capsid_architecture']}
        self.assertIn(('6CGR-T', 'VP5'), comps)
        self.assertNotIn(('6CGR-T', 'VP26'), comps)                     # 900 hexon-only copies would give a false T = 15
        self.assertFalse(any(s['assembly'].startswith('1SVA') for s in PROPOSALS['capsid_architecture']))   # SV40: pentamers only

    def test_checkers_know_silicon(self):
        from checkers import families as fam, migrated
        self.assertIn('Si', fam.RADII)
        self.assertIn('Si', migrated.RADII)

    def test_molecule_bonds_skip_hydrogen_and_name_connectivity(self):
        spec = PROPOSALS['named_bond_distance'][0]
        self.assertNotIn('H', [a['element'] for a in spec['atoms']])
        # Chemical naming (advisor requirement), not bare connectivity: bond order and both atoms' roles.
        self.assertEqual(spec['bond'], 'the single C–C bond between C1, the methyl carbon (CH3), and C2, the alkene carbon (C=C)')


if __name__ == '__main__':
    unittest.main()
