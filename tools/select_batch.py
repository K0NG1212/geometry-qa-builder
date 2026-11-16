"""The step RUNBOOK section 4.2 lists as missing: pick instances for production under the diversity caps.

tools/enumerate_instances.py only measures capacity and tools/batch_plan.py only measures the gap; neither puts an
instance into templates/family-manifest.json. This does, and it is the only way the bank grows by breadth rather
than by asking one structure many times.

  python tools/select_batch.py --dry-run           # what would be added, per cell, family and source
  python tools/select_batch.py --write             # append the chosen specs to templates/family-manifest.json

Rule v0.2 (templates/batch-selection-rule.json, 2026-11-11). A cell is domain x ability: the domain of the subdomain
leaf the structure belongs to (tools/subdomain_map.Tree), the ability the family declares. The caps act together and
count what the manifest already holds:
  * cell target            200   a cell that has reached its target takes nothing more
  * max_family_share       0.25  one family holds at most a quarter of a cell's target (50)
  * max_per_family_source  4     one structure answers at most four questions of the same family
  * max_per_source         15    one structure answers at most fifteen questions in all
  * network_dimensionality      at most one per crystal; an already-held subnet blocks further additions
Caps only bind additions: a family or structure already above a cap keeps its questions and gets no more.
Order is deterministic (SHA-256 of the signature) and greedy: the cells furthest below target first, then the
scarcest structure (one with no questions yet before one that has some), then the family the structure has never
been used for. Nothing is admitted to the catalog here -- that is still family_engine, verify_all and
tools/admit_family_instances.py.
"""
import argparse
import datetime
import json
import sys
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
import enumerators  # noqa: E402
from task_families import FAMILIES, kit  # noqa: E402
import subdomain_map  # noqa: E402
from batch_plan import canonical_source, cell_key  # noqa: E402

MANIFEST = ROOT / 'templates/family-manifest.json'
RULE = ROOT / 'templates/batch-selection-rule.json'
PRUNED = ROOT / 'templates/pruned-instances.json'
CATALOG = ROOT / 'docs/data/catalog.json'
# Enumerated per residue pair, so O(n^2) in chain length: 3W4T alone (446 residues) takes minutes, and the caps let
# these two contribute a few dozen questions at most. Left out unless asked for, because the no-argument run is the
# one someone tries first and it does not come back.
SLOW_FAMILIES = ('fret_efficiency', 'fret_design')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=OrderedDict)


def caps_of(rule):
    c, g = rule['cell'], rule['global']
    return dict(cell_target=c['target'], max_per_family_in_cell=int(c['target'] * c['max_family_share']),
                max_per_family_source=g['max_per_family_source'], max_per_source=g['max_per_source'])


def cell_of_structure(tree, family, structure):
    """The cell a proposal lands in, by the same leaf assignment as the enumeration capacity rows."""
    try:
        leaf = tree.capacity(dict(structure=str(structure), family=family))
    except KeyError:
        return None
    return cell_key(tree.leaf[leaf]['domain'], FAMILIES[family]['ability'])


class Held:
    """What the manifest already holds, counted the way the caps count."""

    def __init__(self):
        self.cell, self.family, self.source, self.pair = Counter(), Counter(), Counter(), Counter()
        self.signatures = set()

    def add(self, cell, family, source, signature=None):
        self.cell[cell] += 1
        self.family[(cell, family)] += 1
        self.source[source] += 1
        self.pair[(family, source)] += 1
        if signature is not None:
            self.signatures.add(signature)


def held_from_manifest(items, tree, questions):
    """Count the manifest; an admitted item takes the cell its catalog question was assigned to."""
    by_instance = {q.get('familyInstance'): q for q in questions if q.get('lifecycle') == 'active'}
    held = Held()
    for item in items:
        q = by_instance.get(item['id'])
        if q is not None:
            cell = cell_key(tree.leaf[tree.question(q)]['domain'], q['ability'])
        else:
            cell = cell_of_structure(tree, item['family'], enumerators.structure_of(item) or canonical_source(item))
        held.add(cell, item['family'], canonical_source(item, q), enumerators.signature(item))
    return held


def select(fresh, held, caps, limit=0, priority=lambda source: 0):
    """Greedy pick under all caps. fresh: [(cell, family, source, signature, spec)]. Mutates held.

    Returns (chosen specs, Counter of reasons a candidate was turned away).
    """
    start = Counter(held.cell)
    order = sorted(fresh, key=lambda r: (
        r[0] is None, round(start[r[0]] / caps['cell_target'], 1), held.source[r[2]], held.pair[(r[1], r[2])],
        priority(r[2]), held.family[(r[0], r[1])], kit.digest('select-2026-11-11', r[3])))
    chosen, blocked = [], Counter()
    for cell, family, source, signature, spec in order:
        if limit and len(chosen) >= limit:
            break
        if cell is None:
            blocked['归不进格子'] += 1
        elif held.cell[cell] >= caps['cell_target']:
            blocked['格子已满 %d' % caps['cell_target']] += 1
        elif family == 'network_dimensionality' and held.pair[(family, source)] >= 1:
            blocked['NDIM 每晶体最多一道'] += 1
        elif held.pair[(family, source)] >= caps['max_per_family_source']:
            blocked['族×来源上限 %d' % caps['max_per_family_source']] += 1
        elif held.source[source] >= caps['max_per_source']:
            blocked['来源上限 %d' % caps['max_per_source']] += 1
        elif held.family[(cell, family)] >= caps['max_per_family_in_cell']:
            blocked['格内单族上限 %d' % caps['max_per_family_in_cell']] += 1
        elif signature in held.signatures:
            blocked['与已选重复'] += 1
        else:
            held.add(cell, family, source, signature)
            chosen.append(dict(spec, _cell=cell))
            continue
    return chosen, blocked


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--families', help='只选这些族（逗号分隔）')
    parser.add_argument('--include-slow', action='store_true',
                        help='连 %s 一起枚举（按残基对展开，蛋白一大就要几分钟一族）' % '、'.join(SLOW_FAMILIES))
    parser.add_argument('--limit', type=int, default=0, help='最多选这么多道（0 表示不限）')
    parser.add_argument('--date', default=datetime.date.today().isoformat(), help='批次记录日期')
    parser.add_argument('--batch', default='', help='同日补选批次后缀，避免覆盖先前的选题记录')
    args = parser.parse_args()
    datetime.date.fromisoformat(args.date)
    record = ROOT / ('templates/batch-selection-%s%s.json' %
                     (args.date, '-' + args.batch if args.batch else ''))
    if args.write and record.exists():
        parser.error('批次记录已存在；用 --batch 保留新一轮的独立记录')
    if not args.write and not args.dry_run:
        parser.error('要么 --dry-run，要么 --write')

    rule = read(RULE)
    caps = caps_of(rule)
    tree = subdomain_map.Tree(subdomain_map.read(subdomain_map.TAXONOMY))
    manifest = read(MANIFEST)
    held = held_from_manifest(manifest['items'], tree, read(CATALOG)['questions'])
    taken_ids = {item['id'] for item in manifest['items']}
    # Pruning is persistent: a rejected proposal must not re-enter on the next top-up.
    if PRUNED.exists():
        for batch in read(PRUNED).get('batches', {}).values():
            taken_ids.update(batch.get('ids', {}))

    if args.families:
        families = args.families.split(',')
    elif args.include_slow:
        families = None
    else:
        families = [f for f in enumerators.ENUMERATORS if f not in SLOW_FAMILIES]
    print('枚举提案中…（结构多了之后这一步要几分钟）%s'
          % ('' if families is None else '；本次枚举 %d 个族' % len(families)))
    proposals = enumerators.propose(ROOT, families)
    fresh = []
    for family, specs in proposals.items():
        for spec in specs:
            signature = enumerators.signature(spec)
            if signature in held.signatures or spec['id'] in taken_ids:
                continue
            source = canonical_source(spec)
            cell = cell_of_structure(tree, family, enumerators.structure_of(spec) or source)
            fresh.append((cell, family, source, signature, spec))
    print('去掉清单里已有的之后，候选 %d 道（%d 个族）' % (len(fresh), len({r[1] for r in fresh})))

    before = Counter(held.cell)
    chosen, blocked = select(fresh, held, caps, args.limit)

    print('\n选中 %d 道' % len(chosen))
    print('\n按格子（现有 → 选后 / 目标 %d）：' % caps['cell_target'])
    for domain in rule['cell_axes']['domains']:
        for ability in rule['cell_axes']['abilities']:
            cell = cell_key(domain, ability)
            print('  %-22s %3d → %3d' % (cell, before[cell], held.cell[cell]))
    by_family = Counter((spec['_cell'], spec['family']) for spec in chosen)
    print('\n按族：')
    for (cell, family), count in sorted(by_family.items(), key=lambda x: (x[0][0], -x[1])):
        print('  %-22s %-30s +%-4d (格内将有 %d)' % (cell, family, count, held.family[(cell, family)]))
    print('\n被上限挡下的：')
    for why, count in blocked.most_common():
        print('  %-20s %d' % (why, count))
    sources = Counter(canonical_source(spec) for spec in chosen)
    print('\n涉及 %d 个来源，单个来源最多 +%d 道' % (len(sources), max(sources.values()) if sources else 0))

    if args.write and chosen:
        manifest['items'].extend(OrderedDict((k, v) for k, v in spec.items() if k != '_cell') for spec in chosen)
        MANIFEST.write_bytes((json.dumps(manifest, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
        record.write_bytes((json.dumps(OrderedDict(
            kind='batch_selection', date=args.date, rule='templates/batch-selection-rule.json',
            rule_version=rule['version'], caps=OrderedDict(caps),
            note='tools/select_batch.py 选出的批次：离目标最远的格子先选，同格内没题的结构先上，确定性顺序；'
                 'network_dimensionality 每晶体最多一道新题，已有同族题时不再增加；'
                 '选中只是进清单，是否成题由 family_engine 判定，入库另走 admit。',
            candidates=len(fresh), chosen=len(chosen), blocked=OrderedDict(blocked.most_common()),
            by_cell=OrderedDict(sorted(Counter(spec['_cell'] for spec in chosen).items())),
            by_family=OrderedDict(sorted(Counter(spec['family'] for spec in chosen).items())),
            ids=[spec['id'] for spec in chosen]), ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
        print('\n已写入 %s（清单现在 %d 条）和 %s' % (MANIFEST.relative_to(ROOT).as_posix(), len(manifest['items']),
                                             record.relative_to(ROOT).as_posix()))


if __name__ == '__main__':
    main()
