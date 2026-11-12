"""Extract small public inputs for task families from a local QM7-X shard (8000.hdf5, 7000.hdf5, 5000.hdf5, ...).

QM7-X (Hoja et al., Sci. Data 8, 43 (2021); Zenodo 10.5281/zenodo.4288677) is CC BY 4.0.
The hdf5 file is not in Git; this script records what was taken so the committed
JSON assets can be traced. Existing assets are never overwritten.

python tools/build_family_assets.py --hdf5 PATH/8000.hdf5 --force 7001 7002 7035 7040:d2 --conformers 7050 7206 7049
python tools/build_family_assets.py --hdf5 PATH/7000.hdf5 --xz PATH/7000.xz --stereo 6123 --molecules 6200

--force takes MOL (displacement d1) or MOL:dN for another QM7-X displaced structure of conformer c1.
--molecules writes one optimized geometry per molecule to docs/assets/families/optgeom/, in the same shape as a
conformer-pool asset but holding a single conformer: those molecules are registered in templates/structures.json
for the bond-geometry and isotopologue families only. A pool for the conformer-design family goes to --conformers
instead; no enumerator reads optgeom/, so a molecule placed there proposes no conformer-design instance.

QM7-X's own list of duplicated equilibrium structures (DupMols.dat, committed as
templates/qm7x-duplicate-structures.json) is a hard gate: such a structure never enters a conformer pool or a
stereoisomer group. Where the mode names one structure (--force, --molecules) there is nothing to drop, so the
run stops instead. tests/test_qm7x_duplicates.py re-checks every committed asset.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/assets/families'
SYMBOL = {1: 'H', 6: 'C', 7: 'N', 8: 'O', 16: 'S', 17: 'Cl'}
SOURCE = dict(dataset='QM7-X', doi="https://www.nature.com/articles/s41597-021-00812-2",
              record="https://zenodo.org/records/4288677", license='CC BY 4.0', file='8000.xz / 8000.hdf5')
DUPLICATES = ROOT / 'templates/qm7x-duplicate-structures.json'
DUPLICATE_REASON = ('QM7-X DupMols.dat lists this optimized structure as a duplicate of another one in the '
                    'dataset; see templates/qm7x-duplicate-structures.json.')


def duplicate_structures():
    """QM7-X's own DupMols.dat, as committed. A listed structure is the same equilibrium geometry as another
    one under a different label, so it must not become a candidate in a conformer pool or a stereoisomer group:
    the families de-duplicate by comparing distances atom index by atom index, which does not see a twin that
    differs by a relabelling or a reflection (7063 i1-c5 / i1-c6 are 0.65 A apart by that measure)."""
    return set(json.loads(DUPLICATES.read_text(encoding='utf-8'))['structures'])


def source_of(args):
    """The shard an asset was taken from, named and hashed. Zenodo publishes an md5 per .xz file, so recording the
    .xz md5 beside the hdf5 sha256 lets a reader check a download against the record without decompressing it.
    Without --xz the record has only the hdf5 sha256, as before S7."""
    name = Path(args.hdf5).name
    digest = hashlib.sha256(Path(args.hdf5).read_bytes()).hexdigest()
    if not args.xz:
        return dict(SOURCE, hdf5_sha256=digest)       # the record shape of every asset built before S7, byte for byte
    source = dict(SOURCE, file='%s / %s' % (name[:-5] + '.xz', name), hdf5_file=name, hdf5_sha256=digest)
    source.update(xz_file=Path(args.xz).name, xz_md5=hashlib.md5(Path(args.xz).read_bytes()).hexdigest())
    return source


def write(path, data):
    if path.exists():
        raise SystemExit('Refusing to overwrite ' + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1) + '\n', encoding='utf-8', newline='\n')


def check_published(qa_prefix, data, displaced_suffix='B'):
    """Where an existing QA used the same pair, confirm identical coordinates."""
    for key, suffix in (('reference_xyz', 'A'), ('displaced_xyz', displaced_suffix)):
        hits = sorted((ROOT / 'docs/assets/qa').glob('%s*-%s.xyz' % (qa_prefix, suffix)))
        if not hits:
            return None
        rows = [l.split()[1:] for l in hits[0].read_text().splitlines()[2:] if l.strip()]
        if max(abs(float(x) - y) for r, p in zip(rows, data[key]) for x, y in zip(r, p)) > 1e-5:
            raise SystemExit('Published asset mismatch for ' + qa_prefix)
    return qa_prefix


def keep(opts, duplicates, mol, kind):
    """Drop the structures DupMols.dat lists, and say which. Raises if nothing is left to build from."""
    dropped = [k for k in opts if k in duplicates]
    rest = [k for k in opts if k not in duplicates]
    if dropped:
        print('%s %s: leaving out %s (QM7-X DupMols.dat)' % (kind, mol, ', '.join(dropped)))
    if not rest:
        raise SystemExit('Every optimized structure of %s is listed in DupMols.dat' % mol)
    return rest, dropped


def main(args):
    import h5py
    source = source_of(args)
    duplicates = duplicate_structures()
    f = h5py.File(args.hdf5, 'r')
    published = {'7001': 'QNP001', '7002': 'QNI001', '7035': 'QNI002', '7040': 'QNI003'}
    for token in args.force or []:
        mol, _, dn = token.partition(':')
        dn = dn or 'd1'
        if 'Geom-m%s-i1-c1-opt' % mol in duplicates:
            raise SystemExit('Geom-m%s-i1-c1-opt is listed in DupMols.dat; it cannot be a force-path reference' % mol)
        ref, disp = f[mol]['Geom-m%s-i1-c1-opt' % mol], f[mol]['Geom-m%s-i1-c1-%s' % (mol, dn)]
        data = dict(source=source, molecule=mol,
                    reference_id='Geom-m%s-i1-c1-opt' % mol, displaced_id='Geom-m%s-i1-c1-%s' % (mol, dn),
                    coordinate_unit='angstrom', force_unit='eV/angstrom', force_key='totFOR',
                    elements=[SYMBOL[int(z)] for z in ref['atNUM'][:]],
                    reference_xyz=[[float(x) for x in r] for r in ref['atXYZ'][:]],
                    displaced_xyz=[[float(x) for x in r] for r in disp['atXYZ'][:]],
                    forces_at_displaced=[[float(x) for x in r] for r in disp['totFOR'][:]])
        # QNI003 (7040) published d1 and d2 under their own suffixes; the older pairs used A / B.
        data['matches_published_qa'] = check_published(published.get(mol, 'none'), data, dn if mol == '7040' else 'B')
        write(OUT / 'force-path' / ('QM7X-%s-c1-%s.json' % (mol, dn)), data)
    for mol in args.conformers or []:
        opts, dropped = keep(sorted(k for k in f[mol].keys() if k.endswith('-opt') and '-i1-' in k),
                             duplicates, mol, 'conformer pool')
        first = f[mol][opts[0]]
        data = dict(source=source, molecule=mol, isomer='i1',
                    level='PBE0+MBD single points at DFTB3+MBD-optimized geometries (QM7-X "opt" structures)')
        if dropped:
            data['duplicates_excluded'] = dict(structures=dropped, reason=DUPLICATE_REASON)
        data.update(elements=[SYMBOL[int(z)] for z in first['atNUM'][:]], conformers=[])
        for k in opts:
            g = f[mol][k]
            if [SYMBOL[int(z)] for z in g['atNUM'][:]] != data['elements']:
                raise SystemExit('Atom order differs within ' + mol)
            data['conformers'].append(dict(id=k, xyz=[[float(x) for x in r] for r in g['atXYZ'][:]],
                                           e_pbe0_mbd_eV=float(g['ePBE0+MBD'][0]), dipole_eA=float(g['DIP'][0]),
                                           vdip_eA=[float(x) for x in g['vDIP'][:]]))
        write(OUT / 'conformers' / ('QM7X-%s-i1-opt.json' % mol), data)
    for mol in args.stereo or []:
        # All stereoisomers (i1, i2, ...) with all optimized conformers: needed to tell
        # conformers, enantiomers and diastereomers apart and to supply property evidence.
        opts, dropped = keep(sorted(k for k in f[mol].keys() if k.endswith('-opt')),
                             duplicates, mol, 'stereoisomer group')
        first = f[mol][opts[0]]
        elements = [SYMBOL[int(z)] for z in first['atNUM'][:]]
        counts = {e: elements.count(e) for e in sorted(set(elements))}
        data = dict(source=source, molecule=mol,
                    formula=''.join('%s%d' % kv for kv in counts.items()),
                    level='PBE0+MBD single points at DFTB3+MBD-optimized geometries (QM7-X "opt" structures)',
                    note='Isomer labels i1, i2, ... are QM7-X stereoisomers of one SMILES; atom order is shared within the molecule.')
        if dropped:
            data['duplicates_excluded'] = dict(structures=dropped, reason=DUPLICATE_REASON)
        data.update(elements=elements, conformers=[])
        for k in opts:
            g = f[mol][k]
            if [SYMBOL[int(z)] for z in g['atNUM'][:]] != elements:
                raise SystemExit('Atom order differs within ' + mol)
            data['conformers'].append(dict(id=k, isomer=k.split('-')[2], xyz=[[float(x) for x in r] for r in g['atXYZ'][:]],
                                           e_pbe0_mbd_eV=float(g['ePBE0+MBD'][0]), dipole_eA=float(g['DIP'][0]),
                                           vdip_eA=[float(x) for x in g['vDIP'][:]]))
        write(OUT / 'stereo' / ('QM7X-%s.json' % mol), data)
    for mol in args.molecules or []:
        # One optimized geometry, for the families that only need the molecule itself (named bond distance and
        # angle, isotopologue design). The first conformer of stereoisomer i1 in QM7-X key order, as the molecule
        # XYZ builder takes from a conformer pool; no conformer pool and no stereoisomer set is implied.
        opts = sorted(k for k in f[mol].keys() if k.endswith('-opt') and '-i1-' in k)
        if opts[0] in duplicates:
            raise SystemExit('%s is listed in DupMols.dat; it cannot be the registered geometry of %s'
                             % (opts[0], mol))
        g = f[mol][opts[0]]
        elements = [SYMBOL[int(z)] for z in g['atNUM'][:]]
        data = dict(source=source, molecule=mol, isomer='i1',
                    level='PBE0+MBD single points at DFTB3+MBD-optimized geometries (QM7-X "opt" structures)',
                    note='One optimized geometry only; registered for the bond-geometry and isotopologue families.',
                    elements=elements,
                    conformers=[dict(id=opts[0], xyz=[[float(x) for x in r] for r in g['atXYZ'][:]],
                                     e_pbe0_mbd_eV=float(g['ePBE0+MBD'][0]), dipole_eA=float(g['DIP'][0]),
                                     vdip_eA=[float(x) for x in g['vDIP'][:]])])
        write(OUT / 'optgeom' / ('QM7X-%s-%s.json' % (mol, opts[0].split('-', 2)[2])), data)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--hdf5', required=True)
    p.add_argument('--xz', help='the .xz the hdf5 was decompressed from, so its published md5 is recorded')
    p.add_argument('--force', nargs='*')
    p.add_argument('--conformers', nargs='*')
    p.add_argument('--stereo', nargs='*')
    p.add_argument('--molecules', nargs='*')
    main(p.parse_args())
