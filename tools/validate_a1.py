"""A1: drop the downloaded structures the readers cannot use, before anything is enumerated from them.

A search hit is not a usable structure. Several COD entries carry partial occupancy or an element the cell reader
does not know, and a PDB hit may have no chain A or too few residues to ask anything about. This pass tries each
newly registered A1 structure with the same reader the enumerators use, removes the failures from
templates/structures.json and from docs/assets, and records every rejection with its reason in the A1 sources file,
so the count in the plan and the count in the registry never drift apart silently.

python tools/validate_a1.py [--dry-run] [--date YYYY-MM-DD]
"""
import argparse
import hashlib
import json
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from task_families.cell import read_cif  # noqa: E402
from task_families.local_geometry import read_pdb_residues  # noqa: E402

REGISTRY = ROOT / 'templates/structures.json'
RECORDS = {'cod': ROOT / 'docs/assets/materials/sources-a1-2026-11-07.json',
           'pdb': ROOT / 'docs/assets/bio/sources-a1-2026-11-07.json'}
ASSEMBLY_PLAN = ROOT / 'templates/a1-download-plan-assembly-2026-11-07.json'
ASSEMBLY_INDEX = ROOT / 'inputs/pdb/a1-assemblies.json'
ASSEMBLY_SOURCES = ROOT / 'docs/assets/families/assemblies/sources.json'
# A protein needs a stretch long enough to ask about secondary structure; a DNA or RNA duplex of 8 base pairs is a
# whole structure in its own right, so nucleic acids get the lower bar.
MIN_RESIDUES = dict(protein=12, nucleic=8)
# The COD keyword search can return a readable crystal outside the named scientific target.
# Keep such a hit out of the registry rather than attributing it to the empty target pixel.
TARGET_MISMATCH = {
    '4066105': 'P1 超导目标不符：COD 公式 C41.5 H31 Cl2 Hg2 N4 O0.5 Pd 是有机金属配合物，计划条目无超导证据',
}
# S2 生物批（2026-11-11）：候选时条目元数据是全长，读入后可用残基远短于 100（计划要求 100–350），丢弃。
REJECT_PDB = {
    '6S2M': '计划要求 100–350 残基；链 A 只有 40 个可用残基（perdeuterated 条目大量缺 CA），达不到单链族的取材线',
}


def check_crystal(asset):
    cell, atoms = read_cif(ROOT / 'docs' / asset)[:2]
    if len(atoms) < 2:
        raise ValueError('只有 %d 个原子，问不出几何量' % len(atoms))
    return '%d 原子' % len(atoms)


def check_structure(asset, chain, kind='protein'):
    text = (ROOT / 'docs' / asset).read_text(encoding='utf-8')
    residues, order, altloc = read_pdb_residues(text, chain)
    usable = [n for n in order if n not in altloc]
    names = {atom for n in usable for atom in residues[n]['atoms']}
    expected = {'CA'} if kind == 'protein' else {'P', "C1'"}
    if not names & expected:
        raise ValueError('链 %s 的原子记录与登记类型 %s 不符（缺少 %s）' %
                         (chain, kind, '/'.join(sorted(expected))))
    least = MIN_RESIDUES[kind]
    if len(usable) < least:
        raise ValueError('链 %s 只有 %d 个可用残基（少于 %d）' % (chain, len(usable), least))
    return '链 %s，%d 个可用残基（%s）' % (chain, len(usable), kind)


def register_assemblies(data, dry_run=False, extra_plans=(), date='2026-11-07'):
    """Verify the exact deposited-point asset and its provenance before registration.

    extra_plans: 追加的组装体计划文件（2026-11-11 S2/S3 批）；默认仍只处理 11-07 计划，行为不变。"""
    from task_families import assembly
    plans = [ASSEMBLY_PLAN] + [Path(p) for p in extra_plans]
    index = json.loads(ASSEMBLY_INDEX.read_text(encoding='utf-8'), object_pairs_hook=OrderedDict)
    sources = json.loads(ASSEMBLY_SOURCES.read_text(encoding='utf-8'))['files']
    existing = {p['pdb'] for p in data['assemblies']}
    added, rejected = [], OrderedDict()
    for plan_path in plans:
        plan = json.loads(Path(plan_path).read_text(encoding='utf-8'))
        for target in plan['targets']:
            for entry in target['entries']:
                pdb = entry['id'].upper()
                if pdb in existing:
                    continue
                try:
                    record = index['files'][pdb]
                    if record.get('capsid_error'):
                        raise ValueError('capsid expansion failed at build time: ' + record['capsid_error'])
                    raw = ROOT / record['raw_path']
                    if hashlib.sha256(raw.read_bytes()).hexdigest() != record['sha256']:
                        raise ValueError('raw SHA-256 mismatch')
                    asset_name = record.get('asset', pdb + '-a1-deposited-CA.xyz')
                    asset = 'assets/families/assemblies/' + asset_name
                    source = sources[asset_name]
                    if source['sha256'] != record['sha256']:
                        raise ValueError('asset source hash differs from raw record')
                    if hashlib.sha256((ROOT / 'docs' / asset).read_bytes()).hexdigest() != source['asset_sha256']:
                        raise ValueError('published asset SHA-256 mismatch')
                    _, fmt, _, points, _ = assembly.load(ROOT, {'asset': asset})
                    expected_fmt = 'xyz' if source.get('suggested_registry_kind', 'xyz') == 'xyz' else 'centroid-table'
                    if fmt != expected_fmt or len(points) != source['points'] or len(points) < 2:
                        raise ValueError('parsed format (%s, want %s) or point count (%s vs %s) differs from source record'
                                         % (fmt, expected_fmt, len(points), source['points']))
                    dmax_nm = assembly.dmax_pair(points)[0] / 10
                    if not 0.1 <= dmax_nm < 1000:
                        raise ValueError('measured Dmax %.3f nm outside declared scale window' % dmax_nm)
                    scope = (source['reduction'] + ' No symmetry operators or missing-atom reconstruction; '
                             'this deposited point set is not asserted to be a complete biological assembly.')
                    capsid = bool(entry.get('capsid'))
                    if capsid:
                        scope = (source['reduction'] + ' Operators and chains are exactly those deposited in '
                                 '_pdbx_struct_oper_list / _pdbx_struct_assembly_gen of the entry.')
                    domain = ('biology' if target['pixel'].startswith('B') else
                              'materials' if target['pixel'].startswith('M') else 'physics')
                    item = OrderedDict(asset=asset, pdb=pdb, source=record['url'], license='wwPDB (CC0)',
                        context=('PDB %s: %s. Supplied representation: %s from the deposited model only; '
                                 'no biological or crystallographic symmetry expansion.' %
                                 (pdb, entry['title'], source['representation'])) if not capsid else
                                ('PDB %s: %s. Supplied representation: %s.' % (pdb, entry['title'], source['representation'])),
                        scope=scope, noun='the selected first deposited protein model from PDB ' + pdb,
                        representation=source['representation'], kind=source.get('suggested_registry_kind', fmt),
                        domain=domain, subunits_only=False, pentamer_only=False, capsid=capsid)
                    if entry.get('component'):
                        item['component'] = entry['component']
                    if entry.get('capsomer_form'):
                        item['capsomer_form'] = entry['capsomer_form']
                    if capsid and entry.get('t_number'):
                        item['t_number'] = entry['t_number']
                    print('%-8s assembly 可用  %d 点，Dmax %.3f nm%s' % (pdb, len(points), dmax_nm,
                          '，capsid T=%s' % entry.get('t_number') if capsid else ''))
                    added.append((item, dmax_nm))
                except (KeyError, OSError, ValueError) as exc:
                    rejected[pdb] = '%s: %s' % (type(exc).__name__, str(exc)[:180])
                    print('%-8s assembly 丢弃  %s' % (pdb, rejected[pdb]))
    if not dry_run:
        data['assemblies'].extend(item for item, _ in added)
        index.setdefault('validation', OrderedDict())[date] = OrderedDict(
            kept={item['pdb']: {'asset': item['asset'], 'points': sources[item['asset'].rsplit('/', 1)[-1]]['points'],
                                'dmax_nm': round(dmax, 4)} for item, dmax in added}, rejected=rejected)
        ASSEMBLY_INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return len(added), len(rejected)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--register-assemblies', action='store_true',
                        help='validate and register the reduced multi-chain subset in the A1 assembly plan')
    parser.add_argument('--plan', action='append', default=[],
                        help='追加的组装体计划文件（可多次），与 --register-assemblies 合用；默认行为不变')
    parser.add_argument('--date', default='2026-11-07',
                        help='A1 批次日期：读 docs/assets/<db>/sources-a1-<date>.json'
                             '（默认 2026-11-07，与旧行为一致）')
    args = parser.parse_args()
    records = {'cod': ROOT / ('docs/assets/materials/sources-a1-%s.json' % args.date),
               'pdb': ROOT / ('docs/assets/bio/sources-a1-%s.json' % args.date)}
    data = json.loads(REGISTRY.read_text(encoding='utf-8'), object_pairs_hook=OrderedDict)
    rejected = {'cod': OrderedDict(), 'pdb': OrderedDict()}
    kept = {'cod': 0, 'pdb': 0}

    for kind, section, key in (('cod', 'crystals', 'cod'), ('pdb', 'structures', 'pdb')):
        record_path = records[kind]
        if not record_path.exists():
            continue
        record = json.loads(record_path.read_text(encoding='utf-8'), object_pairs_hook=OrderedDict)
        mine = {entry['id'].upper() for entry in record['files'].values()}
        survivors = []
        for item in data[section]:
            ident = str(item[key]).upper()
            if ident not in mine:
                survivors.append(item)
                continue
            try:
                if ident in TARGET_MISMATCH:
                    raise ValueError(TARGET_MISMATCH[ident])
                if ident in REJECT_PDB:
                    raise ValueError(REJECT_PDB[ident])
                detail = (check_crystal(item['asset']) if kind == 'cod'
                          else check_structure(item['asset'], item['chain'], item.get('kind', 'protein')))
            except Exception as exc:                      # a reader refusing the file is the answer we are after
                rejected[kind][ident] = '%s: %s' % (type(exc).__name__, str(exc).strip()[:120])
                print('%-8s 丢弃  %s' % (ident, rejected[kind][ident]))
                continue
            kept[kind] += 1
            print('%-8s 可用  %s' % (ident, detail))
            survivors.append(item)
            for name in list(record.get('rejected', {})):      # a bar that moved can let an earlier reject back in
                if record['rejected'][name]['id'].upper() == ident:
                    record['files'][name] = OrderedDict(
                        (k, v) for k, v in record['rejected'].pop(name).items() if k != 'rejected_because')
        if args.dry_run:
            continue
        data[section] = survivors
        names = {entry['id'].upper(): name for name, entry in record['files'].items()}
        for ident, why in rejected[kind].items():
            name = names[ident]
            record.setdefault('rejected', OrderedDict())[name] = OrderedDict(
                dict(record['files'].pop(name)), rejected_because=why)
            asset = ROOT / 'docs/assets' / ('materials' if kind == 'cod' else 'bio') / name
            if asset.exists():
                asset.unlink()
        validated_note = ('读不进来的条目（部分占据、未知元素、链太短）已由 tools/validate_a1.py 移出注册表，'
                          '原因记在 rejected 里；原始下载仍留在 inputs/，不再发布。')
        if validated_note not in record['note']:
            record['note'] += ' ' + validated_note
        record_path.write_bytes((json.dumps(record, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))

    assembly_counts = register_assemblies(data, args.dry_run, args.plan, args.date) if args.register_assemblies else (0, 0)
    if not args.dry_run:
        REGISTRY.write_bytes((json.dumps(data, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    print('\n可用 COD %d + PDB %d；丢弃 COD %d + PDB %d' %
          (kept['cod'], kept['pdb'], len(rejected['cod']), len(rejected['pdb'])))
    print('注册表现在：crystals %d, structures %d, molecules %d, assemblies %d' %
          tuple(len(data[s]) for s in ('crystals', 'structures', 'molecules', 'assemblies')))
    if args.register_assemblies:
        print('组装体可用 %d；丢弃 %d' % assembly_counts)


if __name__ == '__main__':
    main()
