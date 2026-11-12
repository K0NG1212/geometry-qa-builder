"""Preconditions of the substitution_site checker (spec section 6), with packets built checker-side only.

No generation code is used: the table comes from checkers.cells' own CIF expansion, the question is the
spec section 2 text, and the key is the recomputed winner.
"""
import unittest

from checkers import cells, common
from checkers.common import CheckError
from checkers.substitution import SHANNON, substitution_site

ASSET = 'assets/materials/9007496.cif'      # corundum
NAME = 'corundum'


def _packet(site_el, site_index, ions, correct_label):
    digest, path = common.sha256_file(ASSET)
    params, atoms = cells.cif_cell(path)
    lines = ['%s; cell a = %.5f b = %.5f c = %.5f angstrom, alpha = %.3f beta = %.3f gamma = %.3f degree; '
             '%d atoms; element x y z (fractional)' % ((NAME,) + tuple(params[k] for k in
                                                        ('a', 'b', 'c', 'alpha', 'beta', 'gamma')) + (len(atoms),))]
    lines += ['%s %.8f %.8f %.8f' % ((e,) + tuple(f)) for e, f in atoms]
    site = [f for e, f in atoms if e == site_el][site_index]
    radii = '; '.join('%s: %s' % (i, ', '.join('CN%d %s' % (cn, SHANNON[i][cn]) for cn in sorted(SHANNON[i])))
                      for i in ions)
    q = ("The table lists every atom of one conventional cell (cell parameters in the first line of the table) of %s. "
         "Treat the crystal as infinite and periodic. Consider the %s site at fractional (%.4f, %.4f, %.4f). Its "
         "coordination polyhedron consists of every O atom, periodic images included, whose distance from the site is "
         "at most 1.2 times the shortest %s–O distance; its coordination number is the number of those O atoms and its "
         "observed bond length is their mean distance from the site. One of four candidate dopant ions of the same "
         "charge is to replace %s on this site. Shannon effective ionic radii (Å) by coordination number: %s. Take O²⁻ "
         "as 1.40 Å. A candidate's expected bond length is its radius at the site's coordination number plus 1.40 Å, "
         "and its misfit is |expected − observed| / observed. Which candidate has the smallest misfit?"
         % (NAME, site_el, site[0], site[1], site[2], site_el, site_el, radii))
    packet = dict(question=q, options=[dict(label=l, value=i) for l, i in zip(common.LABELS, ions)],
                  inputs=[dict(format='fractional-cell-table', text='\n'.join(lines) + '\n')])
    key = dict(correct_label=correct_label, numeric_answer=None, input_hashes={ASSET: digest})
    return packet, key


class SubstitutionPreconditions(unittest.TestCase):
    def test_valid_foreign_candidates_pass(self):
        packet, key = _packet('Al', 0, ['Y³⁺', 'Cr³⁺', 'La³⁺', 'Sc³⁺'], 'B')
        result = substitution_site(packet, key)
        self.assertEqual(result['recomputed'], 'Cr³⁺')
        self.assertEqual(result['parameters']['cn'], 6)

    def test_host_element_candidate_fails_before_margins(self):
        # Al3+ is also the best-fitting ion by a wide margin, so the key and the margins are self-consistent;
        # only the host-element rule can reject this question.
        packet, key = _packet('Al', 0, ['Y³⁺', 'Al³⁺', 'La³⁺', 'Sc³⁺'], 'B')
        with self.assertRaises(CheckError) as ctx:
            substitution_site(packet, key)
        self.assertIn('foreign', str(ctx.exception))
        self.assertIn('Al³⁺', str(ctx.exception))

    def test_host_element_other_valence_form_fails(self):
        # Same element rule on a different position of the option order.
        packet, key = _packet('Al', 0, ['Al³⁺', 'Cr³⁺', 'La³⁺', 'Sc³⁺'], 'B')
        with self.assertRaises(CheckError) as ctx:
            substitution_site(packet, key)
        self.assertIn('site element Al', str(ctx.exception))


if __name__ == '__main__':
    unittest.main()
