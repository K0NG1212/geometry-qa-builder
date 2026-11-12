"""No committed QM7-X asset may offer a structure that QM7-X itself calls a duplicate.

QM7-X ships DupMols.dat: optimized structures that repeat another equilibrium geometry of the dataset under a
different label. Such a structure must not become a candidate in a conformer pool or a stereoisomer group --
the families de-duplicate with conformer_design.distance_rmsd, which compares distances atom index by atom
index and therefore does not see a twin that differs by a relabelling or a reflection. (Measured on the pair
that started this: 7063 i1-c5 and i1-c6 are 0.0142 A apart over the whole sorted distance spectrum but
0.65 A apart by distance_rmsd, so the family would have treated them as two different conformers.)

tools/build_family_assets.py keeps them out from now on; this test is what keeps the committed assets honest.
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
import build_family_assets  # noqa: E402

RECORD = json.loads((ROOT / 'templates/qm7x-duplicate-structures.json').read_text(encoding='utf-8'))
ASSET_FOLDERS = ('stereo', 'conformers', 'optgeom', 'force-path')

# Built before 2026-11-02, when nothing checked DupMols.dat, and kept on purpose: questions already admitted
# use them, the user decided on 2026-11-12 not to retire those questions, and each of the four is a legitimate
# structure in its own right -- what the dataset calls redundant is that its mirror image or a near-identical
# conformer is also in the file. Three of them carry enantiomer questions, which is exactly that relation.
# Nothing may be added here: a new asset goes through the builder, which refuses these structures.
GRANDFATHERED = {
    'Geom-m7052-i2-c1-opt': 'docs/assets/families/stereo/QM7X-7052.json',
    'Geom-m7111-i2-c1-opt': 'docs/assets/families/stereo/QM7X-7111.json',
    'Geom-m7114-i1-c2-opt': 'docs/assets/families/stereo/QM7X-7114.json',
    'Geom-m7208-i2-c1-opt': 'docs/assets/families/stereo/QM7X-7208.json',
}


def committed_structures():
    """Every QM7-X structure id a committed asset offers, with the asset it came from."""
    found = []
    for folder in ASSET_FOLDERS:
        for path in sorted((ROOT / 'docs/assets/families' / folder).glob('QM7X-*.json')):
            data = json.loads(path.read_text(encoding='utf-8'))
            rel = path.relative_to(ROOT).as_posix()
            for conformer in data.get('conformers', []):
                found.append((conformer['id'], rel))
            for key in ('reference_id', 'displaced_id'):
                if data.get(key):
                    found.append((data[key], rel))
    return found


class RecordTests(unittest.TestCase):
    def test_the_list_says_where_it_came_from(self):
        source = RECORD['source']
        for field in ('dataset', 'record', 'file', 'md5', 'sha256', 'downloaded_on', 'license', 'citation'):
            self.assertTrue(str(source.get(field, '')).strip(), field)
        self.assertEqual(source['md5'], '5d886ccac38877c8cb26c07704dd1034')      # Zenodo record 4288677
        self.assertRegex(source['downloaded_on'], r'^\d{4}-\d{2}-\d{2}$')
        self.assertEqual(RECORD['count'], len(RECORD['structures']))
        self.assertEqual(len(set(RECORD['structures'])), len(RECORD['structures']))
        for sid in RECORD['structures']:
            self.assertRegex(sid, r'^Geom-m\d+-i\d+-c\d+-opt$')

    def test_the_builder_reads_this_list(self):
        self.assertEqual(build_family_assets.duplicate_structures(), set(RECORD['structures']))


class AssetTests(unittest.TestCase):
    def test_no_asset_offers_a_structure_the_dataset_calls_a_duplicate(self):
        listed = set(RECORD['structures'])
        offending = sorted({(sid, rel) for sid, rel in committed_structures()
                            if sid in listed and sid not in GRANDFATHERED})
        self.assertEqual(offending, [], '这些结构在 DupMols.dat 里，不能进构象池或立体组')

    def test_the_grandfathered_four_are_still_the_four(self):
        """If one of them is retired, this test is the reminder to take it out of the exception list."""
        listed = set(RECORD['structures'])
        present = {sid: rel for sid, rel in committed_structures() if sid in listed}
        self.assertEqual(present, GRANDFATHERED)

    def test_every_asset_was_scanned(self):
        """A folder renamed away would make the scan silently pass."""
        self.assertGreater(len(committed_structures()), 400)
        for folder in ASSET_FOLDERS:
            self.assertTrue(sorted((ROOT / 'docs/assets/families' / folder).glob('QM7X-*.json')), folder)


if __name__ == '__main__':
    unittest.main()
