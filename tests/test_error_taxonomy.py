"""docs/data/error-types.json (tools/error_taxonomy.py): every error type is complete and every number has a source.

The review counts come from D:/GeoBench-review, which is not in Git; the freshness test therefore rebuilds only
what the repo can rebuild (pruning, retirement, catalog and audit counts) and compares those.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import error_taxonomy as et  # noqa: E402

DATA = ROOT / 'docs/data/error-types.json'
FIELDS = ['id', 'name_zh', 'name_en', 'definition', 'stage', 'introduced_in', 'nature', 'caught_by', 'detection',
          'handling', 'counts', 'examples', 'sources']
COUNT_KEYS = ['instances_blocked', 'questions_retired', 'structures']


def load():
    return json.loads(DATA.read_text(encoding='utf-8'))


class FieldTests(unittest.TestCase):
    def test_every_type_has_every_field(self):
        data = load()
        ids = [c['id'] for c in data['categories']]
        self.assertEqual(len(ids), len(set(ids)), 'duplicate type ids')
        for c in data['categories']:
            for f in FIELDS:
                self.assertIn(f, c, '%s lacks %s' % (c['id'], f))
                self.assertTrue(c[f] or f == 'sources', '%s: empty %s' % (c['id'], f))
            self.assertIn(c['stage'], data['stages'], c['id'])
            self.assertIn(c['caught_by'], data['buckets'], c['id'])
            self.assertIn(c['nature'], data['natures'], c['id'])
            self.assertTrue(set(c['handling']) <= set(data['handling_vocabulary']), c['id'])
            for k in COUNT_KEYS:
                self.assertIn(k, c['counts'], '%s lacks count %s' % (c['id'], k))

    def test_every_number_has_a_source_or_says_uncounted(self):
        for c in load()['categories']:
            counted = 0
            for key, cnt in c['counts'].items():
                if cnt['value'] is None:
                    self.assertEqual(cnt.get('status'), '未统计', '%s.%s' % (c['id'], key))
                    self.assertTrue(cnt.get('reason'), '%s.%s: uncounted without a reason' % (c['id'], key))
                else:
                    self.assertIsInstance(cnt['value'], int, '%s.%s' % (c['id'], key))
                    self.assertTrue(cnt.get('source'), '%s.%s: number without a source' % (c['id'], key))
                    counted += 1
            self.assertGreater(counted, 0, '%s has no counted number at all' % c['id'])

    def test_every_type_has_a_traceable_example(self):
        for c in load()['categories']:
            self.assertTrue(1 <= len(c['examples']) <= 2, c['id'])
            for e in c['examples']:
                self.assertTrue(e.get('id') and e.get('note') and e.get('source'), '%s: %s' % (c['id'], e))

    def test_nothing_left_unclassified(self):
        data = load()
        self.assertEqual(data['unclassified'], {'pruned': [], 'catalog': []})
        r = data['reconciliation']
        self.assertEqual(r['pruned_entries']['classified'], r['pruned_entries']['total'])
        self.assertEqual(r['retire_family_not_in_pruned'], [])
        a = r['catalog_archived']
        self.assertEqual(a['total'], a['retire_family'] + a['legacy_error_retirements'] + sum(a['not_errors'].values()))
        self.assertEqual(r['catalog_rework']['classified'], r['catalog_rework']['total'])

    def test_blocked_and_retired_are_kept_apart(self):
        data = load()
        cats = data['categories']
        blocked = sum((c['counts']['instances_blocked']['value'] or 0) for c in cats)
        from_prunes = sum(((c['counts']['questions_retired'].get('breakdown') or {}).get('retire_family', 0)) for c in cats)
        self.assertEqual(blocked + from_prunes, data['reconciliation']['pruned_entries']['total'])
        self.assertEqual(from_prunes, data['reconciliation']['catalog_archived']['retire_family'])


class FreshnessTests(unittest.TestCase):
    def test_repo_counts_are_current(self):
        """Rebuild without the local review folder; every repo-derived count must equal the published one."""
        published = load()
        rebuilt = et.build(ROOT / 'no-such-review-folder', published)
        old = {c['id']: c for c in published['categories']}
        for c in rebuilt['categories']:
            for key in ('instances_blocked', 'questions_retired', 'questions_flagged', 'structures', 'families'):
                if key in c['counts'] or key in old[c['id']]['counts']:
                    self.assertEqual(c['counts'].get(key, {}).get('value'), old[c['id']]['counts'].get(key, {}).get('value'),
                                     '%s.%s is stale: rerun python -I tools/error_taxonomy.py' % (c['id'], key))


if __name__ == '__main__':
    unittest.main()
