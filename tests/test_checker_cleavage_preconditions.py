"""Checker-side tests: cleavage_plane must reject the excluded crystal classes of spec section 8.

Packets are built here from the public CIFs per spec sections 2-3; no generation code is imported.
"""
import hashlib
import itertools
import math
import unittest

import numpy as np

from checkers import cells, cleavage
from checkers.common import ROOT, CheckError

QUESTION = (
    'The table lists every atom of one conventional cell (cell parameters in the first line of the table) of {NAME}. '
    'Treat the crystal as infinite and periodic. Use the broken-bond model of cleavage. The shortest distance of an atom '
    'is its distance to the nearest other atom; the first-shell elements of an atom are the elements whose nearest atom '
    'lies within 0.001 Å of its shortest distance. Two atoms are bonded if, for at least one of them, the other '
    "atom's element is one of its first-shell elements and their distance is at most 1.2 times its shortest distance. "
    'For a family of planes (h k l), with Miller indices of this conventional cell, a cut is one plane of the family '
    'that passes through no atom; its cost is the number of bonds it crosses per unit area, and the family\'s cost is '
    'the cost of its cheapest cut. Which plane family in the options is predicted to cleave most easily, that is, has '
    'the lowest cost?')


def build(cod, name):
    rel = 'assets/materials/%d.cif' % cod
    path = ROOT / 'docs' / rel
    params, atoms = cells.cif_cell(path)
    head = ('%s; cell a = %.5f b = %.5f c = %.5f angstrom, alpha = %.3f beta = %.3f gamma = %.3f degree; '
            '%d atoms; element x y z (fractional)' % ((name,) + tuple(params[k] for k in ('a', 'b', 'c', 'alpha', 'beta', 'gamma'))
                                                      + (len(atoms),)))
    lines = [head] + ['%s %.8f %.8f %.8f' % ((e,) + tuple(f)) for e, f in atoms]
    text = '\n'.join(lines)
    _, rows = cells.parse_table(text)
    G = cells.metric(params)
    Ginv, vol = np.linalg.inv(G), math.sqrt(float(np.linalg.det(G)))
    bonds, _ = cleavage._bonds(G, Ginv, rows)
    rng = range(-2, 3)
    planes = {}
    for hkl in itertools.product(rng, rng, rng):
        if any(hkl) and math.gcd(math.gcd(abs(hkl[0]), abs(hkl[1])), abs(hkl[2])) == 1:
            planes.setdefault(cleavage._canon(hkl), cleavage._cost(Ginv, rows, bonds, hkl, vol)[0])
    ranked = sorted(planes.items(), key=lambda kv: kv[1])
    ans = ranked[0]
    picks = [ans]
    for hkl, c in ranked[1:]:
        if c >= ans[1] / 0.85 + 1e-9 and all(c > p[1] * (1 + 1e-6) for p in picks):
            picks.append((hkl, c))
        if len(picks) == 4:
            break
    if len(picks) < 4:                                  # few cost tiers (bcc): any four planes; class check comes first
        picks = ranked[:4]
    picks = picks[1:] + picks[:1]                      # answer last -> label D, whatever
    opts = [{'label': l, 'value': '(%d %d %d)' % p[0]} for l, p in zip('ABCD', picks)]
    packet = {'question': QUESTION.replace('{NAME}', name),
              'inputs': [{'format': 'fractional-cell-table', 'text': text}], 'options': opts}
    key = {'input_hashes': {rel: hashlib.sha256(path.read_bytes()).hexdigest()}, 'correct_label': 'D',
           'numeric_answer': None}
    return packet, key


class CleavagePreconditions(unittest.TestCase):
    def test_sphalerite_fails_polar_exclusion(self):
        packet, key = build(1100043, 'sphalerite (ZnS, COD 1100043)')
        with self.assertRaises(CheckError) as cm:
            cleavage.cleavage_plane(packet, key)
        self.assertIn('polar tetrahedral', str(cm.exception))

    def test_alpha_iron_fails_bcc_exclusion(self):
        packet, key = build(9000657, 'iron (alpha-Fe, bcc, COD 9000657)')
        with self.assertRaises(CheckError) as cm:
            cleavage.cleavage_plane(packet, key)
        self.assertIn('bcc metal', str(cm.exception))

    def test_silicon_still_passes(self):
        packet, key = build(9008565, 'silicon (Si, COD 9008565)')
        self.assertEqual(cleavage.cleavage_plane(packet, key)['label'], 'D')

    def test_layered_fese_still_passes(self):
        packet, key = build(4329645, 'iron selenide (Fe Se, COD 4329645)')
        self.assertEqual(cleavage.cleavage_plane(packet, key)['label'], 'D')


    def test_class_test_plane_set_matches_spec(self):
        self.assertEqual(cleavage.PLANE_RANGE, 2)
        fam = cleavage._plane_families()
        self.assertTrue(all(max(abs(x) for x in h) <= 2 for h in fam))
        self.assertTrue(all(math.gcd(math.gcd(abs(h[0]), abs(h[1])), abs(h[2])) == 1 for h in fam))
        ref = [h for h in itertools.product(range(-2, 3), repeat=3) if any(h)
               and math.gcd(math.gcd(abs(h[0]), abs(h[1])), abs(h[2])) == 1]
        self.assertEqual(len(fam), len(ref) // 2)
        self.assertEqual(len(set(fam)), len(fam))


if __name__ == '__main__':
    unittest.main()
