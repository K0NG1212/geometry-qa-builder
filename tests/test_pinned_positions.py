"""Admitted instances keep their answer position (pinned_position in the manifest; added 2026-11-12).

family_engine assigns positions by index within a family in manifest order; retiring MNI071 / MNI077 shifted the
answer letters of 27 admitted kinematic_extinction questions. A pin makes the position independent of what is
removed before it.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
import stabilize_manifest  # noqa: E402

MANIFEST = json.loads((ROOT / 'templates/family-manifest.json').read_text(encoding='utf-8'))
CATALOG = json.loads((ROOT / 'docs/data/catalog.json').read_text(encoding='utf-8'))
ADMISSION = json.loads((ROOT / 'templates/admission-map.json').read_text(encoding='utf-8'))


class PinnedPositionTests(unittest.TestCase):
    def test_removing_an_earlier_instance_does_not_move_a_pinned_one(self):
        items = [dict(id='a', family='f'), dict(id='b', family='f'), dict(id='c', family='f', pinned_position=3)]
        before = stabilize_manifest.target_positions(items)
        after = stabilize_manifest.target_positions(items[1:])
        self.assertEqual(before['c'], 3)
        self.assertEqual(after['c'], 3)
        self.assertNotEqual(before['b'], after['b'])          # an unpinned one still shifts, as before

    def test_every_admitted_family_instance_is_pinned(self):
        retired = {e['instance'] for e in ADMISSION.get('retire_family', [])}
        admitted = {q['familyInstance'] for q in CATALOG['questions']
                    if q.get('lifecycle') == 'active' and q.get('familyInstance')} - retired
        items = {i['id']: i for i in MANIFEST['items']}
        missing = sorted(i for i in admitted if i in items and 'pinned_position' not in items[i])
        self.assertEqual(missing, [], 'run tools/pin_positions.py --run <admitted run> --write after admission')
        for i in admitted & set(items):
            self.assertIn(items[i]['pinned_position'], (1, 2, 3, 4), i)

    def test_the_engine_honours_the_pin(self):
        source = (ROOT / 'family_engine.py').read_text(encoding='utf-8')
        self.assertIn("spec.get('pinned_position') or", source)


if __name__ == '__main__':
    unittest.main()
