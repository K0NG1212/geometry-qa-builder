"""layer_gap checker: the layer_thickness >= 0.5 A precondition (spec section 5). Checker-side code only."""
import copy
import hashlib
import itertools
import math
import re
import unittest
from decimal import Decimal, ROUND_HALF_UP

import numpy as np

from checkers import cells, layers
from checkers.cleavage import _bonds
from checkers.common import ROOT, CheckError

ASSETS = ROOT / 'docs' / 'assets' / 'materials'


def build(cod, name, ask, decoys):
    path = ASSETS / ('%s.cif' % cod)
    params, atoms = cells.cif_cell(path)
    params = {k: round(v, 5 if k in 'abc' else 3) for k, v in params.items()}
    head = ('%s; cell a = %.5f b = %.5f c = %.5f angstrom, alpha = %.3f beta = %.3f gamma = %.3f degree; '
            '%d atoms; element x y z (fractional)' % ((name,) + tuple(params[k] for k in ('a', 'b', 'c', 'alpha', 'beta', 'gamma'))
                                                       + (len(atoms),)))
    text = '\n'.join([head] + ['%s %.8f %.8f %.8f' % ((e,) + tuple(f)) for e, f in atoms])
    p2, rows = cells.parse_table(text)
    G = cells.metric(p2)
    Ginv = np.linalg.inv(G)
    bonds, _ = _bonds(G, Ginv, rows)
    best = None
    for c in itertools.product(range(-2, 3), repeat=3):
        if any(c) and math.gcd(math.gcd(abs(c[0]), abs(c[1])), abs(c[2])) == 1 and layers._canon(c) == c:
            s = layers._structure(Ginv, rows, bonds, c)
            if s['n'] >= 1 and (best is None or s['d'] > best[1]['d']):
                best = (c, s)
    hkl, s = best
    value = {'gap': s['gaps'][0], 'layer_thickness': s['layers'][0], 'interlayer_spacing': s['d'] / s['n']}[ask]
    right = Decimal(repr(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    vals = [right] + [right + Decimal(x) for x in decoys]
    vals = [v.quantize(Decimal('0.01')) for v in vals]
    labels = 'ABCD'
    question = ('The table lists every atom of one conventional cell (cell parameters in the first line of the table) of %s.'
                ' Treat the crystal as infinite and periodic. The shortest distance of an atom is its distance to the nearest other atom;'
                ' the first-shell elements of an atom are the elements whose nearest atom lies within 0.001 Å of its shortest distance.'
                ' Two atoms are bonded if, for at least one of them, the other atom\'s element is one of its first-shell elements'
                ' and their distance is at most 1.2 times its shortest distance.'
                ' The crystal is layered along the (%d %d %d) planes (Miller indices of this conventional cell): a plane of this family'
                ' can lie between two layers without crossing any bond, and a layer is the slab of atoms between two such bond-free gaps.'
                ' Measure along the normal to these planes. %s Distances are rounded to 0.01 Å.'
                % ((name,) + hkl + (layers.ASKS[ask],)))
    packet = dict(question=question, inputs=[dict(format='fractional-cell-table', text=text)],
                  options=[dict(label=l, value=str(v), unit='angstrom') for l, v in zip(labels, vals)])
    key = dict(correct_label='A', numeric_answer=dict(value=str(right), unit='angstrom', decimals=2, tolerance='0.005'),
               input_hashes={'assets/materials/%s.cif' % cod: hashlib.sha256(path.read_bytes()).hexdigest()})
    return packet, key, value


class LayerThicknessPrecondition(unittest.TestCase):
    def test_single_plane_layer_hbn_thickness_fails(self):
        packet, key, value = build(2016173, 'hexagonal boron nitride', 'layer_thickness', ['0.60', '1.30', '2.10'])
        self.assertLess(value, 0.5)
        with self.assertRaises(CheckError) as cm:
            layers.layer_gap(packet, key)
        self.assertIn('layer_thickness precondition', str(cm.exception))
        self.assertIn('thickness', str(cm.exception))

    def test_hbn_other_asks_not_blocked_by_precondition(self):
        packet, key, _ = build(2016173, 'hexagonal boron nitride', 'interlayer_spacing', ['0.60', '1.30', '2.10'])
        try:
            layers.layer_gap(packet, key)
        except CheckError as e:
            self.assertNotIn('precondition', str(e))

    def test_valid_layer_thickness_passes(self):
        for cod, name in ((9012191, '2H-WS2'), (9012064, 'Bi2Te3')):
            with self.subTest(cod=cod):
                packet, key, value = build(cod, name, 'layer_thickness', ['0.60', '1.30', '2.10'])
                self.assertGreaterEqual(value, 0.5)
                result = layers.layer_gap(copy.deepcopy(packet), key)
                self.assertEqual(result['label'], 'A')


class ExtendedNetworkPrecondition(unittest.TestCase):
    """Spec section 5: the bond network must extend (walk from the first atom reaches an image with max|n| >= 2)."""

    def test_molecular_crystal_mn2co10_fails(self):
        packet, key, value = build(2103865, 'dimanganese decacarbonyl', 'gap', ['0.60', '1.30', '2.10'])
        hkl = tuple(int(x) for x in re.search(r'layered along the \((-?\d+) (-?\d+) (-?\d+)\)', packet['question']).groups())
        # build() picked the largest-d family with a bond-free cut, so the family check alone would not reject this
        params, rows = cells.parse_table(packet['inputs'][0]['text'])
        G = cells.metric(params)
        Ginv = np.linalg.inv(G)
        bonds, _ = _bonds(G, Ginv, rows)
        self.assertGreaterEqual(layers._structure(Ginv, rows, bonds, hkl)['n'], 1, 'chosen %s has a bond-free cut' % (hkl,))
        with self.assertRaises(CheckError) as cm:
            layers.layer_gap(packet, key)
        self.assertIn('Extended-network precondition', str(cm.exception))
        self.assertIn('molecular crystal', str(cm.exception))

    def test_layered_ws2_still_passes(self):
        packet, key, _ = build(9012191, '2H-WS2', 'gap', ['0.60', '1.30', '2.10'])
        self.assertEqual(layers.layer_gap(copy.deepcopy(packet), key)['label'], 'A')


if __name__ == '__main__':
    unittest.main()
