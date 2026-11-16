"""Withdrawal must prevent both residue and assembly proposals without deleting sources."""
import json
import tempfile
import unittest
from pathlib import Path

import enumerators


class WithdrawnPdbTests(unittest.TestCase):
    def test_filters_both_loaders_and_keeps_other_constructs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'templates').mkdir()
            rows = [{'pdb': p} for p in ('3LZM', '2LZM', '3EBX', '1SX4')]
            (root / enumerators.STRUCTURES).write_text(json.dumps(dict(structures=rows, assemblies=rows)))
            (root / enumerators.WITHDRAWN).write_text(json.dumps(dict(structures=[{'pdb': '3LZM'}])))
            for loader in (enumerators.load_structures, enumerators.load_assemblies):
                self.assertEqual([s['pdb'] for s in loader(root)], ['2LZM', '3EBX', '1SX4'])
