"""The 3000-question arithmetic of the 11-04 meeting, frozen as the record of what that meeting saw.

The earlier version of this table was written by hand into a handoff and two of its figures had already
drifted (39 molecule structures where the run has 36; "about 330 structures" where today's per-structure
yield needs 420). These tests recompute the three ceilings from the published data and pin the meeting sheet
to them, so a stale number cannot be shown at a meeting again.

Frozen 2026-11-14 (user decision): S8 took the bank from 946 to 1959, and the sheet's argument ("3000 is out of
reach under the v0.1 caps") is about the 946-question bank. Rewriting its tables with today's numbers would make
the record say something the meeting never saw, so the sheet and docs/data/scale-plan.json stay at FROZEN, the
data they were computed from is read from that commit, and tools/export_scale_plan.py no longer writes them.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
import export_scale_plan as scale  # noqa: E402

FROZEN = '77c1ae2dc510d5f6659c561cb12e56f09e9f4846'  # main before the S8 merge: the last commit whose bank (946) the sheet describes


def at_frozen(rel):
    return subprocess.run(['git', '-c', 'safe.directory=*', '-C', str(ROOT), 'show', '%s:%s' % (FROZEN, rel)],
                          capture_output=True, check=True).stdout


PLAN = json.loads(at_frozen('docs/data/scale-plan.json').decode('utf-8'))
CAPACITY = json.loads(at_frozen('docs/data/enumeration-capacity.json').decode('utf-8'))
BATCH = json.loads(at_frozen('docs/data/batch-plan.json').decode('utf-8'))
CATALOG = json.loads(at_frozen('docs/data/catalog.json').decode('utf-8'))
MEETING = at_frozen('MEETING_2026-11-04.md').decode('utf-8')
ADMITTED = [q for q in CATALOG['questions'] if q.get('lifecycle') == 'active' and q.get('familyInstance')]


class ArithmeticTests(unittest.TestCase):
    def test_the_source_cap_is_recomputed_from_the_enumeration_rows(self):
        per_structure = {}
        for row in CAPACITY['rows']:
            per_structure[row['structure']] = per_structure.get(row['structure'], 0) + row['estimated_admissible']
        for cap in PLAN['source_caps']:
            self.assertEqual(cap['structures'], len(per_structure))
            self.assertEqual(cap['questions'], sum(min(cap['max_per_source'], v) for v in per_structure.values()))
            # The structures needed follow from today's yield per structure, not from the cap itself: a cap of
            # 8 does not mean every structure gives 8.
            self.assertEqual(cap['structures_for_target'], round(PLAN['target'] / cap['per_structure']))
            self.assertLess(cap['questions'], PLAN['target'])        # which is the point of the table

    def test_the_structure_count_matches_the_rows_not_the_listed_groups(self):
        # The capacity file lists its structures in four groups; the rows hold three more than the groups do,
        # and the rows are what the yield is computed over.
        self.assertEqual(PLAN['enumeration']['structures'], len({r['structure'] for r in CAPACITY['rows']}))
        self.assertEqual(PLAN['enumeration']['structures_by_kind'],
                         {k: len(v) for k, v in CAPACITY['structures'].items()})

    def test_the_family_ceiling_leaves_the_target_no_slack(self):
        cap = PLAN['family_cap']
        # The meeting table argues about the v0.1 cap; rule v0.2 (2026-11-11) replaced it with 25% of a cell.
        self.assertEqual(cap['max_per_family'], scale.RULE_AT_MEETING['max_per_family'])
        self.assertEqual(cap['ceiling'], cap['max_per_family'] * cap['families'])
        self.assertEqual(cap['implemented_enumerator_ceiling'],
                         cap['max_per_family'] * cap['implemented_enumerator_families'])
        # (the enumerator count is no longer compared with today's enumerators.py: new families came after FROZEN)
        self.assertEqual(set(cap['database_enumerator_exhausted']),
                         set(CAPACITY['families']['exhausted']))
        self.assertEqual(set(cap['database_no_enumerator']),
                         {'debye_intensity'})
        self.assertEqual(cap['implemented_enumerator_families'] + len(cap['database_no_enumerator'])
                         + cap['paper_driven'], cap['families'])      # every family is in exactly one group

    def test_the_paper_arithmetic_counts_only_hand_made_cards(self):
        papers = PLAN['papers']
        self.assertEqual(papers['questions'],
                         sum(1 for q in ADMITTED if q['paper'] not in scale.DATABASES))
        self.assertEqual(papers['papers'],
                         len({q['paper'] for q in ADMITTED if q['paper'] not in scale.DATABASES}))
        # The tool divides by the exact papers-per-question ratio; per_paper in the JSON is rounded to two
        # decimals for display, and 900 / 1.96 rounds to 459 where 900 / 1.9565... rounds to 460. Compare like
        # with like (2026-11-11: the two first disagreed when the bank dropped to 946 questions).
        self.assertEqual(papers['papers_at_share'],
                         round(papers['questions_at_share'] / (papers['questions'] / papers['papers'])))
        self.assertGreater(papers['papers_at_share'], 100)            # 30% from papers is out of reach

    def test_the_bank_and_the_gap_agree_with_the_catalog(self):
        self.assertEqual(PLAN['bank']['questions'], len(ADMITTED))
        self.assertEqual(PLAN['gap'], PLAN['target'] - len(ADMITTED))
        self.assertEqual(PLAN['selection_rule']['target'], BATCH['summary']['target'])
        self.assertNotEqual(PLAN['selection_rule']['target'], PLAN['target'])   # R1 still has to be done


class MeetingSheetTests(unittest.TestCase):
    def test_the_sheet_carries_the_generated_table_between_its_markers(self):
        self.assertIn(scale.BEGIN, MEETING)
        self.assertIn(scale.END, MEETING)
        block = MEETING.split(scale.BEGIN)[1].split(scale.END)[0]
        self.assertEqual(block.strip(), scale.table(PLAN).strip())

    def test_the_numbers_quoted_in_the_prose_are_the_computed_ones(self):
        caps = {c['max_per_source']: c for c in PLAN['source_caps']}
        for number in (PLAN['bank']['questions'], PLAN['target'],
                       caps[8]['structures_for_target'], caps[15]['structures_for_target'],
                       caps[8]['more_structures_needed'], PLAN['papers']['papers_at_share']):
            self.assertIn(str(number), MEETING, number)

    def test_the_frozen_record_is_not_rewritten(self):
        # what the old test_rebuilding_the_plan_changes_nothing guarded, for a record that no longer follows the data
        for rel in ('MEETING_2026-11-04.md', 'docs/data/scale-plan.json'):
            self.assertEqual((ROOT / rel).read_bytes(), at_frozen(rel), rel + ' 已冻结（2026-11-14），不要再改')

    def test_the_tool_refuses_to_rewrite_it(self):
        with self.assertRaises(SystemExit):
            scale.main()

if __name__ == '__main__':
    unittest.main()
