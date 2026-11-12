"""templates/withdrawn-structures.json: registered crystals that no longer feed any family (added 2026-11-12)."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import enumerators  # noqa: E402

TABLE = json.loads((ROOT / enumerators.WITHDRAWN).read_text(encoding='utf-8'))
REGISTRY = json.loads((ROOT / 'templates/structures.json').read_text(encoding='utf-8'))


class WithdrawnTests(unittest.TestCase):
    def test_every_withdrawn_crystal_is_registered_and_explained(self):
        registered = {str(c['cod']) for c in REGISTRY['crystals']}
        for row in TABLE['crystals']:
            self.assertIn(row['cod'], registered)
            self.assertTrue(row['reason'].strip())
            self.assertRegex(row['date'], r'^\d{4}-\d{2}-\d{2}$')

    def test_enumerators_never_see_a_withdrawn_crystal(self):
        loaded = {str(c['cod']) for c in enumerators.load_crystals(ROOT)}
        withdrawn = enumerators.withdrawn_crystals(ROOT)
        self.assertEqual(len(withdrawn), len(TABLE['crystals']))
        self.assertFalse(loaded & withdrawn)
        self.assertEqual(len(loaded) + len(withdrawn), len(REGISTRY['crystals']))

    def test_load_crystals_is_the_only_way_enumerators_read_crystals(self):
        # Every crystal family (and the candidate pools of epitaxy_match and diffraction_design) goes through
        # load_crystals; a second reader of the registry would bypass the withdrawal. Checked on the source rather
        # than by enumerating, which takes twenty minutes.
        source = (ROOT / 'enumerators.py').read_text(encoding='utf-8')
        self.assertEqual(source.count("STRUCTURES).read_text(encoding='utf-8')).get('crystals'"), 1)
        self.assertNotIn("['crystals']", source)


if __name__ == '__main__':
    unittest.main()
