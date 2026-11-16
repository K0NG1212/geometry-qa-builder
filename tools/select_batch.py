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

Rule v0.3 (2026-11-16) adds three rules on top, all inside the cell order above:
  * pixel floor (user 11-15/16) within a cell, candidates of a meaningful pixel (level-1 sub-domain x reasoning scale)
                                that held fewer than pixel_floor (10) questions go first, thinnest pixel first, and may
                                pass the cell target (200) and the family-in-cell cap (50) until the pixel reaches the
                                floor; then the normal order and all caps resume.
  * empty small cell (11-16)    a candidate of a meaningful pixel x ability small cell that held nothing goes first
                                and may pass the cell target and the family-in-cell cap, until that small cell holds
                                empty_small_cell_fill (10).
    Under both, family x source (4), source (15) and NDIM (one per crystal) always bind; picks that passed a cap are
    listed as exceptions, the two kinds apart.
  * conclusion quota (11-16)    for a family registered in conclusion_quota (family -> spec field), new picks are equal
                                per value of that field, as many as the scarcest value allows after the caps.
  * restore_pruned (11-16)      pruned instances listed in the rule re-enter as candidates (templates/pruned-instances.json
                                is otherwise final); the log lists each with its prune record and what happened to it.
                                tools/check_handoff.py accepts exactly these back in the manifest.
A proposal's pixel is predicted before it is generated: its leaf by Tree.capacity (as for its cell), its scale from
the enumeration-capacity sample of the same family and structure (most frequent scale), else of the family, else
the family's single registered scale. The generated question's reasoning_nm decides the pixel it is reported in.
"""
import argparse
import copy
import datetime
import json
import sys
from collections import Counter, OrderedDict, defaultdict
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
CAPACITY = ROOT / 'docs/data/enumeration-capacity.json'
REGISTRY = ROOT / 'templates/registry.json'
ABILITIES = ('perception', 'inference', 'design')
# Enumerated per residue pair, so O(n^2) in chain length: 3W4T alone (446 residues) takes minutes, and the caps let
# these two contribute a few dozen questions at most. Left out unless asked for, because the no-argument run is the
# one someone tries first and it does not come back.
SLOW_FAMILIES = ('fret_efficiency', 'fret_design')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=OrderedDict)


def caps_of(rule):
    """The caps select() reads. pixel_floor and empty_small_cell_fill are 0 (rule off) when the rule lacks them."""
    c, g = rule['cell'], rule['global']
    return dict(cell_target=c['target'], max_per_family_in_cell=int(c['target'] * c['max_family_share']),
                max_per_family_source=g['max_per_family_source'], max_per_source=g['max_per_source'],
                pixel_floor=g.get('pixel_floor', 0) if rule.get('pixel_priority', {}).get('enabled') else 0,
                empty_small_cell_fill=rule.get('empty_small_cell_exception', {}).get('fill_to', 0))


def quota_fields_of(rule):
    """{family: {field, values}} for the conclusion quota (rule 3); a family with no candidates is simply idle."""
    return {f: dict(field=v['field'], values=v.get('values')) for f, v in
            rule.get('conclusion_quota', {}).get('families', {}).items()}


def pixel_key(l1, scale):
    return '%s %s' % (l1, scale)


class PixelIndex:
    """Predicted pixel of a proposal and enumeration capacity per pixel.

    pixel(family, structure) -> 'B3 10-100' for a meaningful pixel, None when the leaf is unknown, the scale cannot
    be predicted, or the scale is not meaningful for that level-1 sub-domain (such a question is pruned anyway).
    """

    def __init__(self, tree, capacity_rows, registry_templates=()):
        self.tree = tree
        self.row_scale, family = {}, defaultdict(Counter)
        self.capacity = Counter()           # meaningful pixel -> estimated admissible (as tools/subdomain_map.build)
        for r in capacity_rows:
            scales = Counter()
            for cell, n in r.get('cells', {}).items():
                sc = cell.split(' ', 1)[1]
                if sc in subdomain_map.SCALES and n:
                    scales[sc] += n
            if scales:
                self.row_scale[(r['family'], str(r['structure']))] = self.dominant(scales)
                family[r['family']].update(scales)
                try:
                    l1 = tree.leaf[tree.capacity(r)]['l1']
                except KeyError:
                    continue
                total = sum(r['cells'].values()) or 1
                for sc, n in scales.items():
                    key = self.meaningful(l1, sc)
                    if key:
                        self.capacity[key] += r.get('estimated_admissible', 0) * n / total
        self.family_scale = {f: self.dominant(c) for f, c in family.items()}
        registered = defaultdict(set)
        for t in registry_templates:
            for f in t.get('engine_families') or []:
                registered[f].update(t.get('scale_cells') or [])
        self.registered_scale = {f: next(iter(s)) for f, s in registered.items() if len(s) == 1}

    @staticmethod
    def dominant(scales):
        return max(scales, key=lambda sc: (scales[sc], -subdomain_map.SCALES.index(sc)))

    def meaningful(self, l1, scale):
        return pixel_key(l1, scale) if scale in self.tree.level1[l1]['scales'] else None

    def scale(self, family, structure):
        return (self.row_scale.get((family, str(structure))) or self.family_scale.get(family)
                or self.registered_scale.get(family))

    def pixel(self, family, structure):
        try:
            l1 = self.tree.leaf[self.tree.capacity(dict(structure=str(structure), family=family))]['l1']
        except KeyError:
            return None
        scale = self.scale(family, structure)
        return self.meaningful(l1, scale) if scale else None

    def of_question(self, q):
        """The pixel a catalog question is reported in (tools/subdomain_map.build), None if not meaningful."""
        l1 = self.tree.leaf[self.tree.question(q)]['l1']
        return self.meaningful(l1, subdomain_map.scale_of(q['reasoningSizeNm']))

    def all_pixels(self):
        return [pixel_key(l1, sc) for l1, v in self.tree.level1.items() for sc in subdomain_map.SCALES
                if sc in v['scales']]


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
        self.pixel, self.small = Counter(), Counter()     # meaningful pixel; (pixel, ability) small cell
        self.signatures = set()

    def add(self, cell, family, source, signature=None, pixel=None):
        self.cell[cell] += 1
        self.family[(cell, family)] += 1
        self.source[source] += 1
        self.pair[(family, source)] += 1
        if pixel is not None:
            self.pixel[pixel] += 1
            if cell is not None:
                self.small[(pixel, ability_of(cell))] += 1
        if signature is not None:
            self.signatures.add(signature)


def ability_of(cell):
    return cell.split(' ', 1)[1]


def held_from_manifest(items, tree, questions, pixels=None):
    """Count the manifest; an admitted item takes the cell and pixel its catalog question was assigned to.

    pixels (a PixelIndex) also counts pixels and small cells: the reported pixel for an admitted item, the predicted
    one for an item not (yet) in the catalog.
    """
    by_instance = {q.get('familyInstance'): q for q in questions if q.get('lifecycle') == 'active'}
    held = Held()
    for item in items:
        q = by_instance.get(item['id'])
        structure = enumerators.structure_of(item) or canonical_source(item)
        if q is not None:
            cell = cell_key(tree.leaf[tree.question(q)]['domain'], q['ability'])
        else:
            cell = cell_of_structure(tree, item['family'], structure)
        pixel = None
        if pixels is not None:
            pixel = pixels.of_question(q) if q is not None else pixels.pixel(item['family'], structure)
        held.add(cell, item['family'], canonical_source(item, q), enumerators.signature(item), pixel)
    return held


def conclusion_limits(rows, quota_fields):
    """Rule 3: {family: (field, per-value limit, Counter of candidates per value)} for the registered families present.

    quota_fields maps a family to its spec field, or to dict(field=..., values=[...]): with declared values a value
    without candidates counts as zero (so the family gets nothing) and a candidate with any other value is turned away.
    The limit starts at the number of candidates of the scarcest value; select() lowers it until the picks are equal.
    """
    out = {}
    for family, how in (quota_fields or {}).items():
        field, declared = (how['field'], how.get('values')) if isinstance(how, dict) else (how, None)
        values = Counter(r[4].get(field) for r in rows if r[1] == family)
        if not values:
            continue
        if declared:
            values = Counter({v: values[v] for v in declared})
        out[family] = (field, min(values.values()), values)
    return out


def select(fresh, held, caps, limit=0, priority=lambda source: 0, quota_fields=None, trace=None):
    """Greedy pick under all caps. fresh: [(cell, family, source, signature, spec[, pixel])]. Mutates held.

    pixel is the candidate's predicted meaningful pixel or None. caps may carry pixel_floor (rule 1) and
    empty_small_cell_fill (rule 2); 0 or missing turns that rule off. quota_fields {family: spec field} is rule 3.
    Picks carry _cell, _pixel and, where rule 1 or 2 let them pass the cell target or the family-in-cell cap,
    _exception = {kind: 'small' | 'pixel', key: small cell or pixel, waived: [caps passed]}.
    trace (a dict, optional) receives per-pixel and per-id turn-away reasons and the conclusion quotas.

    Returns (chosen specs, Counter of reasons a candidate was turned away).
    """
    rows = [tuple(r) + (None,) * (6 - len(r)) for r in fresh]
    limits = conclusion_limits(rows, quota_fields)
    # Rule 3 needs equal picks per value after every other cap; a cap can stop the scarcest value short of its
    # candidate count, so rerun on a copy with the limit lowered to what that value got until all values agree.
    while True:
        trial = copy.deepcopy(held)
        chosen, blocked, info = _greedy(rows, trial, caps, limit, priority, limits)
        lower = {f: min(info['quota'][f][v] for v in limits[f][2]) for f in limits}
        if all(lower[f] == limits[f][1] for f in limits):
            break
        limits = {f: (field, lower[f], values) for f, (field, _, values) in limits.items()}
    held.__dict__.update(trial.__dict__)
    if trace is not None:
        trace['pixel_blocked'] = info['pixel_blocked']
        trace['blocked_by_id'] = info['by_id']
        trace['quota'] = OrderedDict((f, OrderedDict(
            field=field, limit=k, candidates=OrderedDict(sorted(values.items(), key=lambda kv: str(kv[0]))),
            chosen=OrderedDict(sorted(info['quota'][f].items(), key=lambda kv: str(kv[0])))))
            for f, (field, k, values) in sorted(limits.items()))
    return chosen, blocked


def _greedy(rows, held, caps, limit, priority, limits):
    target = caps['cell_target']
    floor, fill = caps.get('pixel_floor', 0), caps.get('empty_small_cell_fill', 0)
    start, start_pixel, start_small = Counter(held.cell), Counter(held.pixel), Counter(held.small)

    def small(r):
        return (r[5], ability_of(r[0])) if r[5] is not None and r[0] is not None else None

    def empty_cell_open(r):        # rule 2: a small cell that held nothing, not yet filled to `fill`
        s = small(r)
        return bool(fill) and s is not None and start_small[s] == 0 and held.small[s] < fill

    def thin_open(r):              # rule 1: a pixel that held fewer than `floor`, not yet at it
        return bool(floor) and r[5] is not None and start_pixel[r[5]] < floor and held.pixel[r[5]] < floor

    def tier(r):
        return 0 if empty_cell_open(r) else 1 if thin_open(r) else 2

    def normal(r):
        return (held.source[r[2]], held.pair[(r[1], r[2])], priority(r[2]), held.family[(r[0], r[1])],
                kit.digest('select-2026-11-11', r[3]))

    bucket = lambda r: (r[0] is None, round(start[r[0]] / target, 1))
    # Keys are fixed before any pick, as in rule v0.2: held counts at the start of the batch.
    keys = {id(r): normal(r) for r in rows}
    first = {id(r): (tier(r), start_pixel[r[5]] if r[5] is not None else 0) for r in rows}
    groups = defaultdict(list)
    for r in rows:
        groups[bucket(r)].append(r)

    chosen, blocked = [], Counter()
    pixel_blocked, by_id = defaultdict(Counter), {}
    quota = defaultdict(Counter)

    def turn_away(r, why):
        blocked[why] += 1
        by_id[r[4].get('id')] = why
        if r[5] is not None:
            pixel_blocked[r[5]][why] += 1

    def attempt(r):
        cell, family, source, signature, spec, pixel = r
        if cell is None:
            return turn_away(r, '归不进格子')
        # Rules 1 and 2 (user 11-16): an empty small cell, else a thin pixel, may pass the cell target and the
        # family-in-cell cap until it reaches its fill; family x source, source and NDIM always bind.
        kind = 'small' if empty_cell_open(r) else 'pixel' if thin_open(r) else None
        over_cell = held.cell[cell] >= target
        over_family = held.family[(cell, family)] >= caps['max_per_family_in_cell']
        if over_cell and not kind:
            return turn_away(r, '格子已满 %d' % target)
        if family == 'network_dimensionality' and held.pair[(family, source)] >= 1:
            return turn_away(r, 'NDIM 每晶体最多一道')
        if held.pair[(family, source)] >= caps['max_per_family_source']:
            return turn_away(r, '族×来源上限 %d' % caps['max_per_family_source'])
        if held.source[source] >= caps['max_per_source']:
            return turn_away(r, '来源上限 %d' % caps['max_per_source'])
        if over_family and not kind:
            return turn_away(r, '格内单族上限 %d' % caps['max_per_family_in_cell'])
        if signature in held.signatures:
            return turn_away(r, '与已选重复')
        if family in limits:
            field, k, values = limits[family]
            if spec.get(field) not in values:
                return turn_away(r, '结论不在登记值内 %s' % family)
            if quota[family][spec.get(field)] >= k:
                return turn_away(r, '结论配额 %s' % family)
            quota[family][spec.get(field)] += 1
        held.add(cell, family, source, signature, pixel)
        pick = dict(spec, _cell=cell, _pixel=pixel)
        waived = [c for c, over in (('格子 %d' % target, over_cell),
                                    ('格内单族 %d' % caps['max_per_family_in_cell'], over_family)) if over]
        if waived:
            pick['_exception'] = OrderedDict(kind=kind, key='%s %s' % small(r) if kind == 'small' else pixel,
                                             waived=waived)
        chosen.append(pick)

    for b in sorted(groups):
        group = groups[b]
        # Rules 1 and 2 first inside the cell order: empty small cells, then thin pixels (thinnest first). A candidate
        # whose small cell or pixel has meanwhile reached its fill waits for the normal order with the rest.
        special = sorted((r for r in group if first[id(r)][0] < 2), key=lambda r: (first[id(r)], keys[id(r)]))
        later = [r for r in group if first[id(r)][0] == 2]
        for r in special:
            if limit and len(chosen) >= limit:
                break
            if tier(r) < 2:
                attempt(r)
            else:
                later.append(r)
        for r in sorted(later, key=lambda r: keys[id(r)]):
            if limit and len(chosen) >= limit:
                break
            attempt(r)
    return chosen, blocked, dict(pixel_blocked=pixel_blocked, by_id=by_id, quota=quota)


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
    parser.add_argument('--restore-pruned', default='',
                        help='试放回这些剪除实例（逗号分隔，只限 --dry-run）；正式放回要登记在规则文件 restore_pruned 里')
    args = parser.parse_args()
    datetime.date.fromisoformat(args.date)
    record = ROOT / ('templates/batch-selection-%s%s.json' %
                     (args.date, '-' + args.batch if args.batch else ''))
    if args.write and record.exists():
        parser.error('批次记录已存在；用 --batch 保留新一轮的独立记录')
    if not args.write and not args.dry_run:
        parser.error('要么 --dry-run，要么 --write')

    rule = read(RULE)
    registered = restore_ids_of(rule)
    trial = [i for i in args.restore_pruned.split(',') if i]
    if args.write and set(trial) - registered:
        parser.error('--write 只放回规则文件 restore_pruned 里登记的剪除实例（交接检查只认那里）：%s'
                     % ', '.join(sorted(set(trial) - registered)))
    restore = registered | set(trial)
    caps = caps_of(rule)
    quota_fields = quota_fields_of(rule)
    tree = subdomain_map.Tree(subdomain_map.read(subdomain_map.TAXONOMY))
    pixels = PixelIndex(tree, read(CAPACITY)['rows'], read(REGISTRY)['templates'])
    manifest = read(MANIFEST)
    held = held_from_manifest(manifest['items'], tree, read(CATALOG)['questions'], pixels)
    taken_ids = {item['id'] for item in manifest['items']}
    # Pruning is persistent: a rejected proposal must not re-enter on the next top-up -- unless the rule's
    # restore_pruned list (a user decision) gives it back; it then competes like any other candidate.
    pruned = pruned_index(read(PRUNED)) if PRUNED.exists() else {}
    taken_ids.update(i for i in pruned if i not in restore)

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
            structure = enumerators.structure_of(spec) or source
            cell = cell_of_structure(tree, family, structure)
            fresh.append((cell, family, source, signature, spec, pixels.pixel(family, structure)))
    print('去掉清单里已有的之后，候选 %d 道（%d 个族）' % (len(fresh), len({r[1] for r in fresh})))

    before = Counter(held.cell)
    before_pixel, before_small = Counter(held.pixel), Counter(held.small)
    trace = {}
    chosen, blocked = select(fresh, held, caps, args.limit, quota_fields=quota_fields, trace=trace)

    print('\n选中 %d 道' % len(chosen))
    print('\n按格子（现有 → 选后 / 目标 %d）：' % caps['cell_target'])
    for domain in rule['cell_axes']['domains']:
        for ability in rule['cell_axes']['abilities']:
            cell = cell_key(domain, ability)
            over = sum(1 for spec in chosen if spec['_cell'] == cell and spec.get('_exception')
                       and spec['_exception']['waived'][0].startswith('格子'))
            print('  %-22s %3d → %3d%s' % (cell, before[cell], held.cell[cell],
                                         '  （其中 %d 道是突破 %d 的例外）' % (over, caps['cell_target']) if over else ''))
    by_family = Counter((spec['_cell'], spec['family']) for spec in chosen)
    print('\n按族：')
    for (cell, family), count in sorted(by_family.items(), key=lambda x: (x[0][0], -x[1])):
        print('  %-22s %-30s +%-4d (格内将有 %d)' % (cell, family, count, held.family[(cell, family)]))
    print('\n被上限挡下的：')
    for why, count in blocked.most_common():
        print('  %-20s %d' % (why, count))
    sources = Counter(canonical_source(spec) for spec in chosen)
    print('\n涉及 %d 个来源，单个来源最多 +%d 道' % (len(sources), max(sources.values()) if sources else 0))

    report = pixel_report(pixels, caps, before_pixel, held.pixel, before_small, held.small, fresh, chosen, trace)
    print('\n' + '\n'.join(report['lines']))
    restored = restore_report(restore, registered, pruned, {item['id'] for item in manifest['items']}, fresh, chosen,
                              trace)
    print('\n' + '\n'.join(restored['lines']))

    if args.write and chosen:
        manifest['items'].extend(OrderedDict((k, v) for k, v in spec.items() if not k.startswith('_')) for spec in chosen)
        MANIFEST.write_bytes((json.dumps(manifest, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
        record.write_bytes((json.dumps(OrderedDict(
            kind='batch_selection', date=args.date, rule='templates/batch-selection-rule.json',
            rule_version=rule['version'], caps=OrderedDict(caps),
            note='tools/select_batch.py 选出的批次：离目标最远的格子先选；格内先补空的「像素 × 能力」小格（可突破格子目标，'
                 '每小格补到 %d 道），再补不到 %d 道的像素（最薄的先），然后同格内没题的结构先上，确定性顺序；'
                 '登记了结论配额的族按结论等量选；network_dimensionality 每晶体最多一道新题；像素按容量探针预测，'
                 '成题后以 reasoning_nm 为准；选中只是进清单，是否成题由 family_engine 判定，入库另走 admit。'
                 % (caps['empty_small_cell_fill'], caps['pixel_floor']),
            candidates=len(fresh), chosen=len(chosen), blocked=OrderedDict(blocked.most_common()),
            by_cell=OrderedDict(sorted(Counter(spec['_cell'] for spec in chosen).items())),
            by_family=OrderedDict(sorted(Counter(spec['family'] for spec in chosen).items())),
            by_pixel=report['by_pixel'], pixels_below_floor=report['below_floor'],
            exceptions=report['exceptions'], restored_pruned=restored['rows'],
            conclusion_quota=trace.get('quota', {}),
            ids=[spec['id'] for spec in chosen]), ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
        print('\n已写入 %s（清单现在 %d 条）和 %s' % (MANIFEST.relative_to(ROOT).as_posix(), len(manifest['items']),
                                             record.relative_to(ROOT).as_posix()))


def pruned_index(record):
    """{instance id: (prune batch, reason)} over templates/pruned-instances.json."""
    out = {}
    for name, batch in record.get('batches', {}).items():
        ids = batch.get('ids', {})
        for i in ids:
            out[i] = (name, ids[i] if isinstance(ids, dict) else '')
    return out


def restore_ids_of(rule):
    """Pruned instances the rule gives back (restore_pruned, user decision 2026-11-16)."""
    return set(rule.get('restore_pruned', {}).get('ids', {}))


def restore_report(restore, registered, pruned, manifest_ids, fresh, chosen, trace):
    """Log section 「放回的剪除实例」: where each restored id was pruned and what happened to it in this batch."""
    proposed = {r[4]['id']: r for r in fresh}
    picked = {spec['id']: spec for spec in chosen}
    rows, lines = [], ['放回的剪除实例（规则文件 restore_pruned 登记 %d 条，本次另试 %d 条）：' % (
        len(registered), len(restore - registered))]
    for i in sorted(restore):
        batch, reason = pruned.get(i, ('', ''))
        if i in manifest_ids:
            outcome = '已在实例清单里'
        elif i not in pruned:
            outcome = '不在剪除记录里（不用放回）'
        elif i not in proposed:
            outcome = '本次枚举没有这个提案（族没枚举，或签名与清单里已有的重复）'
        elif i in picked:
            outcome = '选中' + ('（%s例外）' % dict(small='空小格', pixel='薄像素')[picked[i]['_exception']['kind']]
                              if picked[i].get('_exception') else '')
        else:
            outcome = '挡下：%s' % trace.get('blocked_by_id', {}).get(i, '未轮到（--limit）')
        row = OrderedDict(id=i, registered=i in registered, pruned_in=batch, pruned_reason=reason,
                          cell=proposed[i][0] if i in proposed else None,
                          pixel=proposed[i][5] if i in proposed else None, outcome=outcome)
        rows.append(row)
        lines.append('    %-18s %s  原剪除：%s（%s）  %s / %s  → %s' % (
            i, '登记' if row['registered'] else '试放', batch or '—', reason or '—', row['cell'] or '—',
            row['pixel'] or '—', outcome))
    if not restore:
        lines.append('    无')
    return dict(lines=lines, rows=rows)


def below_floor(pixels, counts, floor):
    """Regression check (rule 1): meaningful pixels with enumeration capacity that hold fewer than `floor`."""
    return [p for p in pixels.all_pixels() if round(pixels.capacity[p]) > 0 and counts[p] < floor]


def pixel_report(pixels, caps, before, after, before_small, after_small, fresh, chosen, trace):
    """The log sections of rule v0.3: by pixel, the regression check, the rule-2 exceptions and the conclusion quotas.

    Returns dict(lines=[...], by_pixel, below_floor, exceptions); the last three go into the batch record.
    """
    floor = caps.get('pixel_floor') or 10
    all_px = pixels.all_pixels()
    name = lambda p: pixels.tree.level1[p.split(' ')[0]]['name']
    split = lambda small, p: '/'.join(str(small[(p, a)]) for a in ABILITIES)
    candidates = Counter(r[5] for r in fresh if r[5] is not None)
    added = Counter(spec['_pixel'] for spec in chosen if spec['_pixel'] is not None)
    unknown = sum(1 for spec in chosen if spec['_pixel'] is None)
    band = lambda counts: (sum(counts[p] >= floor for p in all_px), sum(0 < counts[p] < floor for p in all_px),
                           sum(counts[p] == 0 for p in all_px))
    full3 = lambda small: sum(all(small[(p, a)] for a in ABILITIES) for p in all_px)
    filled = lambda small: sum(1 for p in all_px for a in ABILITIES if small[(p, a)])
    b, a = band(before), band(after)
    lines = ['按像素（有意义 %d 个；下限 %d；新题按容量探针预测像素，成题后以 reasoning_nm 为准）：' % (len(all_px), floor),
             '  ≥%d 道 %d → %d；1–%d 道 %d → %d；0 道 %d → %d' % (floor, b[0], a[0], floor - 1, b[1], a[1], b[2], a[2]),
             '  像素 × 能力小格有题 %d → %d / %d；三类能力都有题的像素 %d → %d / %d'
             % (filled(before_small), filled(after_small), 3 * len(all_px), full3(before_small), full3(after_small),
                len(all_px)),
             '  选中题里预测不出有意义像素的 %d 道' % unknown,
             '  本批加题的像素（选前 → 选后；感/推/设）：']
    by_pixel = OrderedDict()
    for p in sorted(added, key=lambda p: (before[p], p)):
        by_pixel[p] = [before[p], after[p]]
        lines.append('    %-12s %-16s %4d → %4d  (+%d)  %s → %s' % (p, name(p), before[p], after[p], added[p],
                                                                 split(before_small, p), split(after_small, p)))

    def why(p):
        reasons = trace.get('pixel_blocked', {}).get(p, Counter())
        top = '、'.join('%s %d' % kv for kv in reasons.most_common(2))
        return '容量估计 %d，本批候选 %d%s' % (round(pixels.capacity[p]), candidates[p], '，挡下：' + top if top else '')

    for label, test in (('仍为 0 道', lambda n: n == 0), ('仍 1–%d 道' % (floor - 1), lambda n: 0 < n < floor)):
        rest = [p for p in all_px if test(after[p])]
        lines.append('  %s的像素 %d 个：' % (label, len(rest)))
        for p in sorted(rest, key=lambda p: (after[p], p)):
            lines.append('    %-12s %-16s %3d  %s' % (p, name(p), after[p], why(p)))

    thin = below_floor(pixels, after, floor)
    lines.append('\n防回归检查：有枚举容量却不到 %d 道的像素 %d 个（选前 %d 个；不阻断，写进 PROJECT_STATUS 并说明原因）%s'
                 % (floor, len(thin), len(below_floor(pixels, before, floor)), '：' if thin else ''))
    for p in thin:
        lines.append('    %-12s %-16s %3d  %s' % (p, name(p), after[p], why(p)))

    exceptions = [OrderedDict(id=spec['id'], family=spec['family'], cell=spec['_cell'], source=canonical_source(spec),
                              **spec['_exception']) for spec in chosen if spec.get('_exception')]
    over = Counter(e['cell'] for e in exceptions if any(w.startswith('格子') for w in e['waived']))
    lines.append('\n例外清单（规则 1、2 突破格子 %d 或格内单族 %d；族 × 来源、来源、NDIM 照旧）：%d 道，其中超出格子 %d 的 %d 道%s'
                 % (caps['cell_target'], caps['max_per_family_in_cell'], len(exceptions), caps['cell_target'],
                    sum(over.values()), '（%s）' % '，'.join('%s %d' % kv for kv in sorted(over.items())) if over else ''))
    small_count = lambda k: (before_small[tuple(k.rsplit(' ', 1))], after_small[tuple(k.rsplit(' ', 1))])
    for kind, title, count in (
            ('small', '空小格例外（选前为 0 的「像素 × 能力」小格，每小格补到 %d 道）' % caps.get('empty_small_cell_fill', 0),
             small_count),
            ('pixel', '薄像素例外（选前不到 %d 道的像素，补到 %d 道）' % (floor, floor), lambda k: (before[k], after[k]))):
        mine = [e for e in exceptions if e['kind'] == kind]
        lines.append('  %s：%d 道' % (title, len(mine)))
        groups = OrderedDict()
        for e in mine:
            groups.setdefault(e['key'], []).append(e)
        for key, group in sorted(groups.items()):
            srcs = Counter((e['family'], e['source']) for e in group)
            waived = Counter(w for e in group for w in e['waived'])
            lines.append('    %-22s %d → %d  突破：%s' % ((key,) + count(key) + (
                '、'.join('%s ×%d' % kv for kv in sorted(waived.items())),)))
            lines.append('      %s' % '，'.join('%s %s×%d' % (f, src, n) for (f, src), n in sorted(srcs.items())))
            lines.append('      %s' % ' '.join(e['id'] for e in group))
    empty_open = sorted({(r[5], ability_of(r[0])) for r in fresh if r[5] is not None and r[0] is not None
                         and before_small[(r[5], ability_of(r[0]))] == 0})
    still = [s for s in empty_open if after_small[s] == 0]
    lines.append('  选前为空、本批有候选的小格 %d 个，选后仍空 %d 个%s'
                 % (len(empty_open), len(still), '：' + '、'.join('%s %s' % s for s in still) if still else ''))

    quota = trace.get('quota', {})
    lines.append('\n结论配额（按正确结论等量选，以最少的一类为准）：%s' % ('' if quota else '本批没有登记族的候选'))
    for family, q in quota.items():
        lines.append('    %s（字段 %s）：候选 %s；每类上限 %d；选中 %s' % (
            family, q['field'], ' / '.join('%s %d' % kv for kv in q['candidates'].items()), q['limit'],
            ' / '.join('%s %d' % kv for kv in q['chosen'].items()) or '0'))
    return dict(lines=lines, by_pixel=by_pixel,
                below_floor=OrderedDict((p, after[p]) for p in thin), exceptions=exceptions)


if __name__ == '__main__':
    main()
