"""checkers/cells.same_cell compares the printed table header with the CIF printed the same way (2026-11-12).

The header prints lengths with 5 decimals and angles with 3 (task_families/cell.py). A flat 1e-4 tolerance rejected
myo-inositol (COD 2312417): beta = 93.9791 in the CIF, 93.979 in the table.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from checkers import cells  # noqa: E402
from checkers.common import CheckError  # noqa: E402

CIF = ROOT / 'docs/assets/materials/2312417.cif'


def printed(params):
    return {k: float(('%.5f' if k in ('a', 'b', 'c') else '%.3f') % v) for k, v in params.items()}


class SameCellTests(unittest.TestCase):
    def setUp(self):
        self.src, self.atoms = cells.cif_cell(CIF)
        self.rows = [(e, f) for e, f in self.atoms]

    def test_header_rounded_as_printed_passes(self):
        self.assertAlmostEqual(self.src['beta'], 93.9791)
        self.assertEqual(cells.same_cell(printed(self.src), self.rows, CIF), len(self.atoms))

    def test_any_other_value_fails(self):
        for key, delta in (('beta', 0.001), ('a', 0.00001), ('c', -0.00001)):
            bad = printed(self.src)
            bad[key] += delta
            with self.assertRaises(CheckError):
                cells.same_cell(bad, self.rows, CIF)

    def test_a_duplicated_row_cannot_replace_a_missing_atom(self):
        # L2 review 2026-11-12 (Codex): the row count and "every row is somewhere in the CIF" both hold, yet one atom
        # is missing; the match must be one to one.
        rows = list(self.rows)
        rows[1] = rows[0]
        with self.assertRaises(CheckError):
            cells.same_cell(printed(self.src), rows, CIF)


if __name__ == '__main__':
    unittest.main()
