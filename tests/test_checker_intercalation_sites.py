"""intercalation_choice checker against the L2 review (gpt-6.1-sol, 2026-11-13): spec section 8 (flat gap faces, checked
for every host) and spec section 4.2(a) (every atom's projection onto the mid-plane is a candidate site, not only the
atoms of the two gap faces). Both tests must fail on the checker before the fix."""
import unittest

from checkers import cells, intercalation
from checkers.common import ROOT, CheckError

ASSETS = ROOT / 'docs' / 'assets' / 'materials'


def table(cod, name):
    params, atoms = cells.cif_cell(ASSETS / ('%s.cif' % cod))
    params = {k: round(v, 5 if k in 'abc' else 3) for k, v in params.items()}
    head = ('%s; cell a = %.5f b = %.5f c = %.5f angstrom, alpha = %.3f beta = %.3f gamma = %.3f degree; '
            '%d atoms; element x y z (fractional)' % ((name,) + tuple(params[k] for k in ('a', 'b', 'c', 'alpha', 'beta', 'gamma'))
                                                       + (len(atoms),)))
    text = '\n'.join([head] + ['%s %.8f %.8f %.8f' % ((e,) + tuple(f)) for e, f in atoms])
    return cells.parse_table(text)


class FlatFaces(unittest.TestCase):
    def test_corrugated_host_is_refused(self):
        """1T'-MoTe2: the face Te sit at two heights 0.61 A apart (spec section 8 keeps it out of the pool)."""
        params, rows = table('2310356', "1T'-MoTe2")
        with self.assertRaisesRegex(CheckError, 'not flat'):
            intercalation._analyse(params, rows, 0.76)

    def test_flat_hosts_pass(self):
        for cod, name in (('9012191', '2H-WS2'), ('1537865', '1T-TiS2')):
            params, rows = table(cod, name)
            intercalation._analyse(params, rows, 0.76)


class InteriorProjections(unittest.TestCase):
    def test_site_above_an_interior_atom_is_a_candidate(self):
        """A rectangular Se face (3.5 x 6.0 A) has no triangle within 1.2 x the shortest distance, so the face alone
        offers only on-top sites (expansion about 1.1 A for K+). The Ti of the layer projects onto the centre of the
        rectangle, 3.47 A from the four nearest Se in the plane: there K+ needs no expansion at all."""
        params = dict(a=3.5, b=6.0, c=8.0, alpha=90.0, beta=90.0, gamma=90.0)
        rows = [('Se', (0.0, 0.0, 0.35)), ('Ti', (0.5, 0.5, 0.5)), ('Se', (0.0, 0.0, 0.65))]
        out = intercalation._analyse(params, rows, 1.38)
        self.assertAlmostEqual(out['delta'], 0.0, places=6)


if __name__ == '__main__':
    unittest.main()
