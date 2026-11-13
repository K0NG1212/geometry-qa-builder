"""intercalation_choice checker: every host must satisfy the extended-network condition (F3 spec section 5)."""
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


class ExtendedNetwork(unittest.TestCase):
    def test_molecular_crystal_rejected(self):
        params, rows = table('2103865', 'Mn2(CO)10')
        with self.assertRaises(CheckError) as cm:
            intercalation._require_extended(params, rows, 3)
        self.assertIn('extended-network', str(cm.exception))
        self.assertIn('Table 3', str(cm.exception))

    def test_layered_hosts_pass(self):
        for cod, name in (('9012191', '2H-WS2'), ('1537865', '1T-TiS2')):
            params, rows = table(cod, name)
            intercalation._require_extended(params, rows, 1)


if __name__ == '__main__':
    unittest.main()
