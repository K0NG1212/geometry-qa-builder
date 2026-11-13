"""salt_bridge (F10, 2026-11-13): measurements on a known chain, the preconditions, enumeration rules, and the generator
against the independent checker (checkers/salt_bridge.py, written by another model from
templates/family-specs/salt_bridge.md alone)."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import checkers  # noqa: E402
import enumerators  # noqa: E402
from checkers.common import CheckError  # noqa: E402
from task_families import salt_bridge  # noqa: E402

SEED = 'geobench-family-v1'


def structure(pdb):
    return next(s for s in enumerators.load_structures(ROOT) if s['pdb'] == pdb and s.get('kind') == 'protein')


def proposals(pdb):
    return list(enumerators.salt_bridge(ROOT, structure(pdb)))


def run_checker(spec, built):
    packet = dict(id=spec['id'], family='salt_bridge', ability='perception', question=built['question'],
                  scope=built['scope'], inputs=built['inputs'], options=built['options'],
                  response_format='one label: A/B/C/D')
    key = dict(id=spec['id'], family='salt_bridge', correct_label=built['correct_label'],
               input_hashes=built['input_hashes'], numeric_answer=None)
    return packet, key, checkers.CHECKERS['salt_bridge'](packet, key)


class MeasurementTests(unittest.TestCase):
    def test_ubiquitin_asp52_lys27(self):
        res, numbers = enumerators.residues_of(ROOT, structure('1UBQ'))
        sc, ca, anyon = salt_bridge.measure(res, 52, 27)
        self.assertLessEqual(sc, salt_bridge.ANSWER_MAX)                 # the known Asp52-Lys27 salt bridge
        self.assertLessEqual(anyon, sc)                                  # any-O to any-N includes the side chains

    def test_classes(self):
        self.assertEqual(salt_bridge.classify((5.5, 6.0, 5.0), 8.0), 'calpha_closer')
        self.assertEqual(salt_bridge.classify((5.5, 9.0, 3.5), 8.0), 'backbone_atoms')
        self.assertEqual(salt_bridge.classify((4.6, 9.0, 4.6), 8.0), 'loose_cutoff')
        self.assertEqual(salt_bridge.classify((7.0, 9.0, 6.0), 8.0), 'no_contact')


class EnumerationTests(unittest.TestCase):
    def test_proposals_follow_the_residue_rules(self):
        for pdb in ('1UBQ', '2ZTD', '4I8H'):
            for p in proposals(pdb):
                numbers = [n for pair in p['pairs'] for n in pair]
                self.assertEqual(len(set(numbers)), 8, p['id'])
                self.assertGreater(min(numbers), 0, p['id'])                 # no residue numbered 0 or below
                self.assertFalse({184, 188, 221} & set(numbers) and pdb == '4I8H', p['id'])   # insertion codes

    def test_every_proposal_builds(self):
        for p in proposals('1UBQ'):
            salt_bridge.build(dict(p, target_position=1), ROOT, SEED)


class IndependentCheckerTests(unittest.TestCase):
    def test_checker_agrees(self):
        for k, p in enumerate(proposals('1UBQ')[:4]):
            spec = dict(p, target_position=1 + k % 4)
            built = salt_bridge.build(spec, ROOT, SEED)
            _, _, result = run_checker(spec, built)
            self.assertEqual(result['label'], built['correct_label'])

    def test_wrong_label_fails(self):
        spec = dict(proposals('1UBQ')[0], target_position=2)
        built = salt_bridge.build(spec, ROOT, SEED)
        packet, key, _ = run_checker(spec, built)
        with self.assertRaises(CheckError):
            checkers.CHECKERS['salt_bridge'](packet, dict(key, correct_label='A'))

    def test_a_second_bridge_among_the_options_fails(self):
        """Replace a wrong option by another bridging pair from the same chain: two bridges, the checker must refuse."""
        for pdb in ('4I8H', '1UBQ', '2ZTD', '12E8', '1A6M'):
            props = proposals(pdb)
            if not props:
                continue
            used = {n for pair in props[0]['pairs'] for n in pair}
            others = [q['pairs'][0] for q in props[1:] if not set(q['pairs'][0]) & used]      # another bridging pair
            if others:
                other = others[0]
                break
        spec = dict(props[0], target_position=1)
        built = salt_bridge.build(spec, ROOT, SEED)
        packet, key, _ = run_checker(spec, built)
        res, _ = enumerators.residues_of(ROOT, structure(pdb))
        label_of = lambda p: '%s–%s' % (salt_bridge.name(res, p[0]), salt_bridge.name(res, p[1]))
        wrong = next(o for o in packet['options'] if o['label'] != key['correct_label'])
        replaced = next(p for p in spec['pairs'] if label_of(p) == wrong['value'])
        bad = copy.deepcopy(packet)
        for o in bad['options']:
            if o['label'] == wrong['label']:
                o['value'] = label_of(other)
        numbers = sorted((used - set(replaced)) | set(other))
        bad['inputs'][0]['text'] = '\n'.join(l for n in numbers for l in res[n]['lines']) + '\nEND\n'
        with self.assertRaises(CheckError):
            checkers.CHECKERS['salt_bridge'](bad, key)


class CompleteExcerptTests(unittest.TestCase):
    """Spec section 3 (L2 review, gpt-6.1-sol, 2026-11-13): the excerpt holds every ATOM line of the eight residues."""

    def test_a_dropped_backbone_line_fails(self):
        spec = dict(proposals('1UBQ')[0], target_position=1)
        built = salt_bridge.build(spec, ROOT, SEED)
        packet, key, _ = run_checker(spec, built)
        bad = copy.deepcopy(packet)
        lines = bad['inputs'][0]['text'].splitlines()
        drop = next(i for i, l in enumerate(lines) if l.startswith('ATOM') and l[12:16].strip() == 'N')
        bad['inputs'][0]['text'] = '\n'.join(lines[:drop] + lines[drop + 1:]) + '\n'
        with self.assertRaisesRegex(CheckError, 'lacks'):
            checkers.CHECKERS['salt_bridge'](bad, key)


if __name__ == '__main__':
    unittest.main()
