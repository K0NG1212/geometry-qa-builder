"""crosslink_design (F11, 2026-11-13): the crosslinkability rule, misreading classes, enumeration rules and the
generator against the independent checker (checkers/crosslink.py, written by another model from
templates/family-specs/crosslink_design.md alone)."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import checkers  # noqa: E402
import enumerators  # noqa: E402
from checkers.common import CheckError  # noqa: E402
from task_families import crosslink  # noqa: E402

SEED = 'geobench-family-v1'


def structure(pdb):
    return next(s for s in enumerators.load_structures(ROOT) if s['pdb'] == pdb and s.get('kind') == 'protein')


def proposals(pdb):
    return list(enumerators.crosslink_design(ROOT, structure(pdb)))


def run_checker(spec, built, key_label=None):
    packet = dict(id=spec['id'], family='crosslink_design', ability='design', question=built['question'],
                  scope=built['scope'], inputs=built['inputs'], options=built['options'],
                  response_format='one label: A/B/C/D')
    key = dict(id=spec['id'], family='crosslink_design', correct_label=key_label or built['correct_label'],
               input_hashes=built['input_hashes'], numeric_answer=None)
    return packet, key, checkers.CHECKERS['crosslink_design'](packet, key)


class RuleTests(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(crosslink.limit('DSG'), 10.4)
        self.assertEqual(crosslink.limit('DSS'), 14.1)
        self.assertEqual(crosslink.limit('BS(PEG)5'), 24.4)

    def test_crosslinkable_needs_both_criteria(self):
        self.assertTrue(crosslink.crosslinkable(dict(dN=10.0, dC=12.0), 14.1))
        self.assertFalse(crosslink.crosslinkable(dict(dN=13.0, dC=11.0), 14.1))       # side chains point away
        self.assertFalse(crosslink.crosslinkable(dict(dN=15.0, dC=16.0), 14.1))       # too far

    def test_misreading_classes(self):
        lim = 14.1
        self.assertEqual(crosslink.classify(dict(dN=16.0, dC=12.0, mixed=13.0, gap=30), lim, 10), 'calpha_only')
        self.assertEqual(crosslink.classify(dict(dN=12.0, dC=10.0, mixed=11.0, gap=30), lim, 10), 'side_chains_away')
        self.assertEqual(crosslink.classify(dict(dN=18.0, dC=19.0, mixed=13.5, gap=30), lim, 10), 'nz_ca_mixed')
        self.assertEqual(crosslink.classify(dict(dN=25.0, dC=26.0, mixed=24.0, gap=4), lim, 10), 'sequence_spacing')
        self.assertEqual(crosslink.classify(dict(dN=25.0, dC=26.0, mixed=24.0, gap=8), lim, 10), 'not_crosslinkable')


class EnumerationTests(unittest.TestCase):
    def test_proposals_follow_the_residue_rules(self):
        for pdb in ('1A6M', '4I8H', '2ZTD'):
            for p in proposals(pdb):
                numbers = [n for pair in p['pairs'] for n in pair]
                self.assertEqual(len(set(numbers)), 8, p['id'])
                self.assertGreater(min(numbers), 0, p['id'])
                self.assertIn(p['crosslinker'], crosslink.CROSSLINKERS)

    def test_every_proposal_builds(self):
        for p in proposals('1A6M'):
            crosslink.build(dict(p, target_position=1), ROOT, SEED)


class IndependentCheckerTests(unittest.TestCase):
    def test_checker_agrees_for_each_crosslinker(self):
        seen = set()
        for k, p in enumerate(proposals('1A6M')):
            if p['crosslinker'] in seen:
                continue
            seen.add(p['crosslinker'])
            spec = dict(p, target_position=1 + k % 4)
            built = crosslink.build(spec, ROOT, SEED)
            _, _, result = run_checker(spec, built)
            self.assertEqual(result['label'], built['correct_label'])
        self.assertTrue(seen)

    def test_wrong_label_fails(self):
        spec = dict(proposals('1A6M')[0], target_position=2)
        built = crosslink.build(spec, ROOT, SEED)
        with self.assertRaises(CheckError):
            run_checker(spec, built, key_label='A')

    def test_a_shorter_crosslinker_in_the_question_fails(self):
        """The same options under a stated crosslinker whose limit the answer pair exceeds: no pair is crosslinkable."""
        for p in proposals('1A6M'):
            if p['crosslinker'] == 'BS(PEG)5':
                spec = dict(p, target_position=1)
                built = crosslink.build(spec, ROOT, SEED)
                answer = next(x for x in built['checks']['pairs'] if x['label'] ==
                              next(o['value'] for o in built['options'] if o['label'] == built['correct_label']))
                if answer['NZ_NZ_A'] > crosslink.limit('DSG') + 1:
                    break
        packet, key, _ = run_checker(spec, built)
        bad = copy.deepcopy(packet)
        bad['question'] = bad['question'].replace('BS(PEG)5 (spacer arm 21.7', 'DSG (spacer arm 7.7').replace('24.4 \xc5', '10.4 \xc5')
        with self.assertRaises(CheckError):
            checkers.CHECKERS['crosslink_design'](bad, key)


if __name__ == '__main__':
    unittest.main()
