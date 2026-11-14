"""Residue numbering edge cases found by the S8 capacity probe (runs/s8-enum-v41, 2026-11-13): 15 checker mismatches.

1. Residues numbered 0 or below (N-terminal tags and linkers: 2ZTD -6..0, 3P73 -1..0, 1EL1 -1) were proposed and
   written as 'Arg-4', 'C(-3)'; the checkers read unsigned numbers only. The enumerator no longer proposes them.
2. Insertion codes (4I8H Gly184 / Tyr184A, 12E8 Asp52 / Pro52A): read_pdb_residues keyed residues by number, so the
   inserted residue's atoms overwrote the first one's under the first one's name, and generator and checker measured
   different atoms (EN-4I8H-FD-25-29-184: 'Key label disagrees with recomputed choice'). Such numbers are now unusable.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import enumerators  # noqa: E402
from task_families import protein_design  # noqa: E402
from task_families.local_geometry import read_pdb_residues  # noqa: E402

SEED = 'geobench-family-v1'
FAMILIES = ('backbone_torsion', 'secondary_structure', 'disulfide_design', 'fret_design', 'fret_efficiency')


def structure(pdb, chain):
    return next(s for s in enumerators.load_structures(ROOT) if s['pdb'] == pdb and s['chain'] == chain)


def proposals(pdb, chain, families=FAMILIES):
    s = structure(pdb, chain)
    return [p for f in families for p in enumerators.ENUMERATORS[f](ROOT, s)]


def residues_named(p):
    """Every residue number a proposal puts into its question or options."""
    out = set()
    if 'residue' in p:
        out.add(p['residue'])
    for pair in p.get('pairs', []):
        out |= set(pair)
    for k in ('donor', 'acceptor'):
        if k in p:
            out.add(p[k][0])
    return out


# The two S8 proposals with insertion-code residues, as the old enumerator wrote them (runs/ is not in the repository).
FD_4I8H = {"id": "EN-4I8H-FD-25-29-184", "family": "fret_design", "asset": "assets/bio/4I8H.pdb", "pdb": "4I8H",
           "chain": "A", "context": "Bovine trypsin at 0.75 resolution (X-RAY DIFFRACTION, 0.75 Å)",
           "source": "https://www.rcsb.org/structure/4I8H", "license": "wwPDB (CC0)",
           "scope": "ATOM 片段逐行照抄；点偶极、R0 为题设模型参数（取向因子含于 R0）。", "atom": "CA", "r0_nm": 2.0,
           "target": 0.25, "pairs": [[29, 184], [128, 161], [154, 171], [85, 136]]}
DS_12E8 = {"id": "EN-12E8-DS-52-71", "family": "disulfide_design", "asset": "assets/bio/12E8.pdb", "pdb": "12E8",
           "chain": "H", "context": "2E8 Fab fragment, heavy chain, X-ray", "source": "https://www.rcsb.org/structure/12E8",
           "license": "wwPDB (CC0)", "scope": "ATOM 片段逐行照抄；筛选窗口为题干给出的几何标准；不评估二面角与稳定性。",
           "pairs": [[52, 71], [117, 146], [121, 206], [7, 10]]}


class NonPositiveNumbers(unittest.TestCase):
    def test_no_proposal_names_a_residue_numbered_zero_or_below(self):
        for pdb, chain in (('2ZTD', 'A'), ('3P73', 'A'), ('1EL1', 'A')):
            found = proposals(pdb, chain)
            self.assertTrue(found, pdb)                                   # the structures still give questions
            bad = [p['id'] for p in found if min(residues_named(p)) <= 0]
            self.assertEqual(bad, [], pdb)

    def test_the_s8_mismatches_are_not_proposed(self):
        found = {p['id']: p for pdb in ('2ZTD', '3P73', '1EL1') for p in proposals(pdb, 'A')}
        # The residue <= 0 was the asked or answer residue: the question is gone.
        for gone in ('EN-2ZTD-TOR--2-PHI', 'EN-3P73-TOR-0-PHI', 'EN-2ZTD-FRET--6-8', 'EN-2ZTD-FRET--6-124',
                     'EN-2ZTD-DS--4-76', 'EN-2ZTD-FD-25--1-180'):
            self.assertNotIn(gone, found)
        # The residue <= 0 was only a distractor (1EL1 'Ser-1-Gln41', 2ZTD 'Arg-4-Leu74'): the id (answer pair) can
        # stay, with distractors drawn from residues numbered 1 and up.
        for kept in ('EN-1EL1-DS-26-120', 'EN-2ZTD-DS-127-130', 'EN-2ZTD-FD-50-43-194'):
            if kept in found:
                self.assertGreater(min(residues_named(found[kept])), 0, kept)


class InsertionCodes(unittest.TestCase):
    def test_numbers_with_insertion_codes_are_unusable(self):
        for pdb, chain, numbers in (('4I8H', 'A', {184, 188, 221}), ('12E8', 'H', {52, 82, 100})):
            text = (ROOT / 'docs' / structure(pdb, chain)['asset']).read_text(encoding='utf-8')
            _, _, unusable = read_pdb_residues(text, chain)
            self.assertTrue(numbers <= unusable, pdb)

    def test_generator_refuses_the_old_proposals(self):
        with self.assertRaises(ValueError):
            protein_design.build_fret(dict(FD_4I8H, target_position=1), ROOT, SEED)
        with self.assertRaises(ValueError):
            protein_design.build_disulfide(dict(DS_12E8, target_position=1), ROOT, SEED)

    def test_no_proposal_names_an_inserted_number(self):
        for pdb, chain, numbers in (('4I8H', 'A', {184, 188, 221}), ('12E8', 'H', {52, 82, 100})):
            found = proposals(pdb, chain, ('disulfide_design', 'fret_design', 'fret_efficiency', 'backbone_torsion'))
            self.assertEqual([p['id'] for p in found if residues_named(p) & numbers], [], pdb)
            self.assertNotIn('EN-4I8H-FD-25-29-184', {p['id'] for p in found})


if __name__ == '__main__':
    unittest.main()
