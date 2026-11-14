"""tools/check_structures.py: the gate that does not trust what the structure line writes about itself.

Pure header checks are tested on small texts; the integration tests run the real registry (so a structure that goes
bad in the repository turns this red) and tamper with copies to prove each check can fail. Nothing here touches the
network: the online path is exercised with a replaced `fetch`.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
import check_structures as cs  # noqa: E402
import subdomain_map  # noqa: E402

REGISTRY = json.loads((ROOT / cs.REGISTRY).read_text(encoding='utf-8'))
RECORDS = cs.load_records()
TREE = subdomain_map.Tree(subdomain_map.read(subdomain_map.TAXONOMY))


def codes(findings, level=None):
    return {f['code'] for f in findings if level is None or f['level'] == level}


def entry(section, key):
    return next((s, k, i) for s, k, i in cs.entries(REGISTRY) if s == section and k == key)


class HeaderTests(unittest.TestCase):
    HEAD = ('HEADER    CHAPERONE                               20-DEC-24   9MMZ              \n'
            'EXPDTA    ELECTRON MICROSCOPY                                                   \n'
            'REMARK   2 RESOLUTION.    3.20 ANGSTROMS.                                       \n'
            'ATOM      1  N   MET A   1      11.104   6.134  -6.504  1.00  0.00           N\n')
    REC = dict(method='EM', resolution_A=3.2)

    def test_a_matching_entry_is_clean(self):
        self.assertEqual(cs.check_pdb_text(self.HEAD, '9MMZ', self.REC, True), [])

    def test_the_header_must_name_the_registered_id(self):
        self.assertIn('id_in_file', codes(cs.check_pdb_text(self.HEAD, '1ABC', self.REC, True)))

    def test_a_predicted_model_is_refused(self):
        text = self.HEAD.replace('ELECTRON MICROSCOPY', 'THEORETICAL MODEL')
        self.assertIn('not_experimental', codes(cs.check_pdb_text(text, '9MMZ', None, False), 'FAIL'))

    def test_record_and_file_must_agree_on_method_and_resolution(self):
        self.assertIn('method', codes(cs.check_pdb_text(self.HEAD, '9MMZ', dict(method='X-ray'), True)))
        self.assertIn('resolution', codes(cs.check_pdb_text(self.HEAD, '9MMZ', dict(resolution_A=2.0), True)))

    def test_a_file_without_a_header_is_strict_for_new_and_lenient_for_old(self):
        bare = 'ATOM      1  N   MET A   1      11.104   6.134  -6.504  1.00  0.00           N\n'
        self.assertEqual({f['level'] for f in cs.check_pdb_text(bare, '9MMZ', None, True)}, {'FAIL'})
        self.assertEqual({f['level'] for f in cs.check_pdb_text(bare, '9MMZ', None, False)}, {'INFO'})

    CIF = ("data_1543139\n_chemical_formula_sum            'Al20 La V2'\n_cell_length_a   14.6219(5)\n"
           "_cell_length_b   14.6219(5)\n_cell_length_c   14.6219(5)\n")

    def test_cif_must_carry_the_id_formula_and_cell_of_its_record(self):
        rec = dict(formula='Al20 La V2', a='14.6219', b='14.6219', c='14.6219')
        self.assertEqual(cs.check_cod_text(self.CIF, '1543139', rec, True), [])
        self.assertIn('id_in_file', codes(cs.check_cod_text(self.CIF, '1000001', rec, True)))
        self.assertIn('formula', codes(cs.check_cod_text(self.CIF, '1543139', dict(rec, formula='Al2 O3'), True)))
        self.assertIn('cell', codes(cs.check_cod_text(self.CIF, '1543139', dict(rec, a='5.0'), True)))

    def test_the_source_link_must_name_the_id(self):
        self.assertTrue(cs.url_names_id('https://www.rcsb.org/structure/3C02', '3C02'))
        self.assertTrue(cs.url_names_id('https://www.crystallography.net/cod/1543139.cif', '1543139'))
        self.assertFalse(cs.url_names_id('https://www.crystallography.net/cod/11543139.cif', '1543139'))
        self.assertFalse(cs.url_names_id('https://www.rcsb.org/structure/3C03', '3C02'))

    def test_assembly_point_rows_are_counted_in_every_format(self):
        self.assertEqual(cs.points_in_xyz('free text\nC 1.000 2.000 3.000\nC 4.500 5.500 6.500\n'), 2)
        self.assertEqual(cs.points_in_xyz('free text\nCP D.01 93.340 -49.425 53.052\n'), 1)
        self.assertEqual(cs.points_in_xyz('free text\nscaffold AA.0001 346.740 465.767 455.665\n'), 1)
        self.assertEqual(cs.points_in_xyz('free text\nnot a row at all\n'), 0)


class MethodTests(unittest.TestCase):
    def test_method_classes(self):
        self.assertEqual(cs.method_class('X-RAY DIFFRACTION'), cs.method_class('X-ray'))
        self.assertEqual(cs.method_class('ELECTRON MICROSCOPY'), cs.method_class('EM'))
        self.assertEqual(cs.method_class('SOLUTION NMR'), 'nmr')
        self.assertEqual(cs.method_class('THEORETICAL MODEL'), 'theoretical')


class RegistryTests(unittest.TestCase):
    """The real registry. A structure that goes bad in the repository turns these red."""

    @classmethod
    def setUpClass(cls):
        cls.clean = cs.run(base=REGISTRY, records=RECORDS, tree=TREE)

    def test_nothing_in_the_registry_fails(self):
        findings, checked, _ = self.clean
        self.assertEqual([f for f in findings if f['level'] == 'FAIL'], [])
        self.assertEqual(checked['new'], 0)
        self.assertEqual(checked['old'], sum(len(REGISTRY[s]) for s, _ in cs.SECTIONS))

    def test_what_cannot_be_checked_on_old_entries_is_info_not_silence(self):
        findings, _, _ = self.clean
        info = {f['code'] for f in findings if f['level'] == 'INFO'}
        self.assertTrue(info <= {'record_missing', 'unassigned', 'derived_asset', 'no_header', 'no_method',
                                 'license', 'record_no_url'}, info)

    def test_the_same_entry_is_refused_when_it_is_new_and_was_never_recorded(self):
        # 1UBQ is one of the oldest structures. Its source record was backfilled on 2026-11-13 (66974f1,
        # docs/assets/bio/sources-legacy-2026-11-13.json), so the record is taken away here to recreate the
        # never-recorded case: grandfathered as old, refused as new.
        item = next(i for s, k, i in cs.entries(REGISTRY) if s == 'structures' and k == '1UBQ')
        base = dict(REGISTRY, structures=[i for i in REGISTRY['structures'] if i is not item])
        records = {name: entry for name, entry in RECORDS.items() if name != '1UBQ.pdb'}
        findings, checked, report = cs.run(base=base, records=records, tree=TREE)
        self.assertEqual(checked['new'], 1)
        self.assertEqual(report[0]['id'], '1UBQ')
        self.assertIn('record_missing', codes(findings, 'FAIL'))

    def test_a_new_entry_that_is_fully_recorded_passes(self):
        item = next(i for s, k, i in cs.entries(REGISTRY) if s == 'crystals' and k == '1543139')
        base = dict(REGISTRY, crystals=[i for i in REGISTRY['crystals'] if i is not item])
        findings, checked, report = cs.run(base=base, records=RECORDS, tree=TREE)
        self.assertEqual(checked['new'], 1)
        self.assertEqual([f for f in findings if f['level'] == 'FAIL'], [])
        self.assertEqual(report[0]['domain'], TREE.leaf[TREE.cod['1543139']]['domain'])

    def test_a_duplicate_registration_is_a_failure(self):
        doubled = dict(REGISTRY, crystals=REGISTRY['crystals'] + [REGISTRY['crystals'][0]])
        self.assertIn('duplicate', codes(cs.find_duplicates(doubled), 'FAIL'))

    def test_two_ids_sharing_one_file_are_a_failure(self):
        twin = dict(REGISTRY['crystals'][0], cod='9999999', asset=REGISTRY['crystals'][0]['asset'])
        found = cs.find_duplicates(dict(REGISTRY, crystals=REGISTRY['crystals'] + [twin]))
        self.assertIn('duplicate', codes(found, 'FAIL'))


class TamperTests(unittest.TestCase):
    """Each check must be able to fail: change a copy and see it caught."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def check(self, section, key, mutate):
        _, _, item = entry(section, key)
        source = (ROOT / 'docs' / item['asset']).read_bytes()
        target = self.root / 'docs' / item['asset']
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(mutate(source))
        with mock.patch.object(cs, 'ROOT', self.root):
            return cs.check_entry(section, key, item, True, RECORDS, TREE)

    def test_untouched_copy_passes_the_file_checks(self):
        self.assertEqual(codes(self.check('crystals', '1543139', lambda b: b), 'FAIL'), set())

    def test_a_changed_file_no_longer_matches_its_record(self):
        findings = self.check('crystals', '1543139', lambda b: b + b'\n# edited\n')
        self.assertIn('hash', codes(findings, 'FAIL'))

    def test_a_missing_asset_is_a_failure(self):
        _, _, item = entry('crystals', '1543139')
        with mock.patch.object(cs, 'ROOT', self.root):
            self.assertEqual(codes(cs.check_entry('crystals', '1543139', item, True, RECORDS, TREE)), {'asset_missing'})

    def test_an_entry_the_subdomain_tree_does_not_know_is_refused_when_new(self):
        _, _, item = entry('crystals', '1543139')
        empty = mock.Mock(cod={}, pdb={})
        self.assertIn('unassigned', codes(cs.check_entry('crystals', '1543139', item, True, RECORDS, empty), 'FAIL'))
        self.assertIn('unassigned', codes(cs.check_entry('crystals', '1543139', item, False, RECORDS, empty), 'INFO'))


class OnlineTests(unittest.TestCase):
    """The archive is asked for the file and its metadata; both are replaced here."""

    @staticmethod
    def fake(body, api):
        def fetch(url, tries=3, timeout=90):
            return api if 'data.rcsb.org' in url else body
        return fetch

    def run_online(self, section, key, new, body, api=b''):
        _, _, item = entry(section, key)
        with mock.patch.object(cs, 'fetch', self.fake(body, api)), mock.patch.object(cs.time, 'sleep'):
            return cs.check_online(section, key, item, new, RECORDS)

    @staticmethod
    def asset_bytes(section, key):
        return (ROOT / 'docs' / entry(section, key)[2]['asset']).read_bytes()

    def test_a_cod_file_that_differs_from_the_archive_is_refused_when_new(self):
        self.assertIn('online_hash', codes(self.run_online('crystals', '1543139', True, b'data_1543139\n'), 'FAIL'))
        self.assertIn('online_hash', codes(self.run_online('crystals', '1543139', False, b'data_1543139\n'), 'WARN'))

    def test_the_archive_unchanged_passes(self):
        self.assertEqual(self.run_online('crystals', '1543139', True, self.asset_bytes('crystals', '1543139')), [])

    def test_the_archive_calling_it_a_theoretical_model_is_refused(self):
        api = json.dumps(dict(exptl=[dict(method='THEORETICAL MODEL')])).encode()
        found = self.run_online('structures', '3C02', True, self.asset_bytes('structures', '3C02'), api)
        self.assertIn('not_experimental', codes(found, 'FAIL'))

    def test_the_archive_resolution_must_match_the_record(self):
        api = json.dumps(dict(exptl=[dict(method='X-RAY DIFFRACTION')],
                              rcsb_entry_info=dict(resolution_combined=[9.0]))).encode()
        found = self.run_online('structures', '3C02', True, self.asset_bytes('structures', '3C02'), api)
        self.assertIn('online_meta', codes(found, 'FAIL'))

    def test_a_withdrawn_entry_is_a_failure(self):
        _, _, item = entry('structures', '3C02')
        with mock.patch.object(cs, 'fetch', lambda *a, **k: None), mock.patch.object(cs.time, 'sleep'):
            self.assertIn('online_missing', codes(cs.check_online('structures', '3C02', item, True, RECORDS), 'FAIL'))


class StageTests(unittest.TestCase):
    def test_probed_needs_an_accepted_question(self):
        self.assertEqual(cs.check_stage('crystals', 'K', True, 'registered', {}), [])
        self.assertIn('not_probed', codes(cs.check_stage('crystals', 'K', True, 'probed', {}), 'FAIL'))
        use = {'K': dict(accepted=0, manifest=0, questions=0)}
        self.assertIn('unproductive', codes(cs.check_stage('crystals', 'K', True, 'probed', use), 'FAIL'))
        use = {'K': dict(accepted=3, manifest=0, questions=0)}
        self.assertEqual(cs.check_stage('crystals', 'K', True, 'probed', use), [])

    def test_used_needs_the_manifest_and_the_catalog(self):
        use = {'K': dict(accepted=3, manifest=2, questions=0)}
        self.assertIn('unused', codes(cs.check_stage('crystals', 'K', True, 'used', use), 'FAIL'))
        use = {'K': dict(accepted=3, manifest=2, questions=2)}
        self.assertEqual(cs.check_stage('crystals', 'K', True, 'used', use), [])

    def test_old_structures_only_get_info(self):
        self.assertEqual({f['level'] for f in cs.check_stage('crystals', 'K', False, 'used', {})}, {'INFO'})


if __name__ == '__main__':
    unittest.main()
