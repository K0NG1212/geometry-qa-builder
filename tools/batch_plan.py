"""How far each reporting cell is from templates/batch-selection-rule.json, and how far today's data can take it.

  python tools/batch_plan.py            # -> docs/data/batch-plan.json

Rule v0.2 (2026-11-11; v0.3 of 2026-11-16 adds selection rules for tools/select_batch.py and the pixel regression
list below, and leaves the cells alone): the reporting cells are the four domains of the subdomain tree x the three abilities, 200
questions each (2400 in all), floor 100. A question's domain is the domain of the subdomain leaf it is assigned to
(tools/subdomain_map.Tree, the same assignment the sunburst page uses); its ability is the one its family declares.

For every cell this pools (a) the active questions and (b) the enumeration capacity estimate
(docs/data/enumeration-capacity.json), keyed by family and source structure. The caps act together, not multiplied:
a family x source pair at most max_per_family_source, a source at most max_per_source, a family at most
max_family_share of the cell's target. The most a cell can reach is a maximum flow
cell -> family -> source -> sink under those caps. Caps only bind new questions: a family or source that already
holds more than its cap keeps what it has (its ceiling is raised to what it holds) and gets nothing more.

Two totals are reported: each cell on its own (the number to plan a cell with) and all twelve at once, where cells
compete for the same structures under the per-source cap. Enumeration figures are estimates (sample acceptance
scaled to all proposals) and overlap with questions already admitted; nothing here admits a question.
"""
import json
import re
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
import review_system as rs  # noqa: E402
from review_system.datasources import bucket_of  # noqa: E402
from task_families import FAMILIES  # noqa: E402
import subdomain_map  # noqa: E402

ABILITY_ZH = {'perception': '感知', 'inference': '推断', 'design': '设计'}
DOMAIN_ZH = {'physics': '物理', 'chemistry': '化学', 'materials': '材料', 'biology': '生物'}


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding='utf-8'))


def source_of(spec):
    """The structure a manifest spec asks about; the same key tools/select_batch.py counts."""
    return (spec.get('assembly') or spec.get('pdb') or spec.get('cod') or spec.get('molecule')
            or spec.get('asset') or spec.get('id'))


def normalise_structure(name):
    """One key per structure, whichever way a spec or an enumeration row spells it.

    The transformed copy (-T) is the same structure; an assembly's point files and a QM7-X conformer file are
    named after the PDB entry or the molecule they were cut from.
    """
    name = str(name)
    name = name[:-2] if name.endswith('-T') else name
    m = re.search(r'QM7X-(\d{4})|^assets/qa/[A-Z]{3}\d{3}-(7\d{3})-opt', name, re.I)
    if m:
        return 'QM7X-' + (m.group(1) or m.group(2))
    m = re.match(r'assets/(?:families/assemblies|qa/[A-Z]{3}\d{3})/?-?([0-9][A-Za-z0-9]{3})-', name)
    if m:
        return m.group(1).upper()
    m = re.match(r'assets/materials/(\d+)\.cif$', name)
    if m:
        return m.group(1)
    m = re.match(r'assets/(?:qa|families/hostguest)/(BCD|DMBCD|WP6)\b', name)
    if m:
        return 'SAMPL9-' + m.group(1)
    return name


def canonical_source(spec, question=None):
    """The key the per-source cap counts: the paper for a paper question, otherwise the structure."""
    if question is not None and bucket_of(question) == 'papers':
        return question['paper']
    return normalise_structure(source_of(spec) or (question or {}).get('id'))


def cell_key(domain, ability):
    return '%s %s' % (domain, ability)


def pools(tree):
    """Held questions and the selectable pool per cell.

    held[cell]                Counter of active questions per (family, source) -- what the bank already has
    pool[cell][(family, src)] held plus the enumeration estimate, the most that pair could ever give
    """
    manifest = {s['id']: s for s in read('templates/family-manifest.json')['items']}
    held, pool = defaultdict(Counter), defaultdict(lambda: defaultdict(float))
    paper, total = 0, 0
    for q in read('docs/data/catalog.json')['questions']:
        if q.get('lifecycle') != 'active':
            continue
        f = rs.review_form(q)
        family = f['unit']
        spec = manifest.get(f['instance'], {})
        src = canonical_source(spec, q)
        cell = cell_key(tree.leaf[tree.question(q)]['domain'], q['ability'])
        held[cell][(family, src)] += 1
        pool[cell][(family, src)] += 1
        total += 1
        paper += bucket_of(q) == 'papers'
    enumerated = Counter()
    for r in read('docs/data/enumeration-capacity.json')['rows']:
        if not r['estimated_admissible']:
            continue
        cell = cell_key(tree.leaf[tree.capacity(r)]['domain'], FAMILIES[r['family']]['ability'])
        pool[cell][(r['family'], normalise_structure(r['structure']))] += r['estimated_admissible']
        enumerated[cell] += r['estimated_admissible']
    return held, pool, enumerated, dict(questions=total, paper=paper)


def max_flow(cells, caps, held_source=None):
    """Largest bank over one or more cells. Returns (total, per cell, per (cell, family), per source).

    cells   {cell: dict(target=..., family_cap=..., pairs={(family, source): available}, held={(family, source): n})}
    caps    dict(max_per_family_source=..., max_per_source=...)
    held_source  questions each source already holds across the whole bank
    What is held is fixed: it is counted first and only the room left under each cap is offered to new questions,
    so a family or source already over a cap keeps what it has and takes nothing more. The totals include the held.
    """
    held_source = held_source or Counter()
    graph = defaultdict(dict)
    total = 0
    cell_flow, fam_flow, src_flow = Counter(), Counter(), Counter()

    def edge(u, v, c):
        graph[u][v] = graph[u].get(v, 0) + c
        graph[v].setdefault(u, 0)

    for cell, c in cells.items():
        held = c.get('held', {})
        fam_held = Counter()
        for (fam, src), n in held.items():
            fam_held[fam] += n
            fam_flow[(cell, fam)] += n
            src_flow[src] += n
            cell_flow[cell] += n
            total += n
        edge('S', ('c', cell), max(0, c['target'] - sum(held.values())))
        for (fam, src), avail in c['pairs'].items():
            have = held.get((fam, src), 0)
            pair_cap = min(caps['max_per_family_source'], 1) if fam == 'network_dimensionality' else caps['max_per_family_source']
            n = int(min(avail - have, pair_cap - have))
            if n <= 0:
                continue
            if ('f', cell, fam) not in graph[('c', cell)]:
                edge(('c', cell), ('f', cell, fam), max(0, c['family_cap'] - fam_held[fam]))
            if 'T' not in graph[('s', src)]:
                edge(('s', src), 'T', max(0, caps['max_per_source'] - held_source[src]))
            edge(('f', cell, fam), ('s', src), n)
    while True:                                   # Edmonds-Karp; a few thousand nodes at most
        parent = {'S': None}
        queue = deque(['S'])
        while queue and 'T' not in parent:
            u = queue.popleft()
            for v, cap in graph[u].items():
                if cap > 0 and v not in parent:
                    parent[v] = u
                    queue.append(v)
        if 'T' not in parent:
            break
        path, v = [], 'T'
        while parent[v] is not None:
            path.append((parent[v], v))
            v = parent[v]
        push = min(graph[u][v] for u, v in path)
        for u, v in path:
            graph[u][v] -= push
            graph[v][u] += push
        total += push
    for k in list(graph):
        if isinstance(k, tuple) and k[0] == 'c':
            cell_flow[k[1]] += graph[k].get('S', 0)
        elif isinstance(k, tuple) and k[0] == 'f':
            fam_flow[(k[1], k[2])] += graph[k].get(('c', k[1]), 0)
    for k, n in graph['T'].items():
        if isinstance(k, tuple):
            src_flow[k[1]] += n
    return total, dict(cell_flow), dict(fam_flow), dict(src_flow)


def pixel_coverage(floor):
    """Pixel counts against the floor, and the regression check of rule v0.3 (2026-11-15): meaningful pixels that
    have enumeration capacity but hold fewer than the floor. tools/select_batch.py fills these first; any left after a
    batch are listed in its log and in PROJECT_STATUS with the reason (not a failure)."""
    pixels = [p for p in read('docs/data/subdomain-map.json')['pixels'] if p['meaningful']]
    return dict(meaningful=len(pixels), at_floor=sum(p['questions'] >= floor for p in pixels),
                below_floor=sum(0 < p['questions'] < floor for p in pixels),
                empty=sum(p['questions'] == 0 for p in pixels),
                below_floor_with_capacity=['%s %s' % (p['l1'], p['scale']) for p in pixels
                                           if p['enumerated_estimate'] > 0 and p['questions'] < floor])


def plan(rule=None):
    rule = rule or read('templates/batch-selection-rule.json')
    rc, rg = rule['cell'], rule['global']
    tree = subdomain_map.Tree(read(subdomain_map.TAXONOMY))
    held, pool, enumerated, bank = pools(tree)
    caps = dict(max_per_family_source=rg['max_per_family_source'], max_per_source=rg['max_per_source'])
    family_cap = int(rc['target'] * rc['max_family_share'])
    substantial = int(rc['target'] * rc['substantial_family_share'])
    held_source = Counter()
    for counter in held.values():
        for (_, src), n in counter.items():
            held_source[src] += n
    graphs = {}
    for domain in rule['cell_axes']['domains']:
        for ability in rule['cell_axes']['abilities']:
            cell = cell_key(domain, ability)
            graphs[cell] = dict(target=rc['target'], family_cap=family_cap, held=dict(held.get(cell, {})),
                                pairs={k: v for k, v in pool.get(cell, {}).items() if v >= 1})
    joint, joint_cells, _, _ = max_flow(graphs, caps, held_source)
    cells = []
    for cell, g in graphs.items():
        domain, ability = cell.split(' ')
        now = sum(g['held'].values())
        fam_now = Counter()
        for (fam, _), n in g['held'].items():
            fam_now[fam] += n
        reach, _, fam_flow, _ = max_flow({cell: g}, caps, held_source)
        fam_reach = {fam: n for (_, fam), n in fam_flow.items()}
        families = sorted({f for f, _ in g['pairs']})
        gaps = []
        if now < rc['floor']:
            gaps.append('现有 %d 道，低于单格报告下限 %d' % (now, rc['floor']))
        if reach < rc['target']:
            gaps.append('现有结构与枚举器最多到 %d / %d，差 %d' % (reach, rc['target'], rc['target'] - reach))
        n_sub = sum(1 for n in fam_reach.values() if n >= substantial)
        if n_sub < rc['min_substantial_families']:
            gaps.append('做满后有分量的族（≥ %d 道）%d 个，需 ≥ %d' % (substantial, n_sub, rc['min_substantial_families']))
        over = sorted(f for f, n in fam_now.items() if n > family_cap)
        cells.append(dict(
            cell=cell, domain=domain, ability=ability, target=rc['target'], floor=rc['floor'],
            held=now, held_families=len(fam_now), held_substantial_families=sum(1 for n in fam_now.values() if n >= substantial),
            reachable=reach, reachable_joint=joint_cells.get(cell, 0), gap_to_target=max(0, rc['target'] - now),
            unreachable=max(0, rc['target'] - reach), families_in_pool=len(families),
            sources_in_pool=len({s for _, s in g['pairs']}), pool=dict(held=now, enumerated=round(enumerated[cell])),
            family_flow={k: v for k, v in sorted(fam_reach.items(), key=lambda kv: (-kv[1], kv[0]))},
            over_family_cap={f: fam_now[f] for f in over},
            status='full' if now >= rc['target'] else 'reachable' if reach >= rc['target'] else 'short',
            gaps=gaps))
    summary = dict(
        target=rule['target_total'], held=bank['questions'],
        reachable_each_cell=sum(c['reachable'] for c in cells), reachable_joint=joint,
        cells_full=sum(c['status'] == 'full' for c in cells),
        cells_reachable=sum(c['status'] == 'reachable' for c in cells),
        cells_short=sum(c['status'] == 'short' for c in cells),
        cells_below_floor=sum(c['held'] < rc['floor'] for c in cells),
        gap_to_target=sum(c['gap_to_target'] for c in cells),
        unreachable=sum(c['unreachable'] for c in cells),
        paper_questions=bank['paper'], paper_share=round(bank['paper'] / bank['questions'], 3),
        paper_share_target=rg['paper_share_target'],
        paper_questions_at_target=round(rule['target_total'] * rg['paper_share_target']),
        pixels=pixel_coverage(rg['pixel_floor']))
    return dict(kind='batch_plan', rule_version=rule['version'], status=rule['status'], status_note=rule['status_note'],
                enumeration_run=read('docs/data/enumeration-capacity.json')['run'], summary=summary, cells=cells,
                rule={k: rule[k] for k in ('target_total', 'cell_axes', 'cell', 'global', 'pixel_priority',
                                           'empty_small_cell_exception', 'conclusion_quota', 'admission', 'rationale',
                                           'pending_advisor') if k in rule},
                note='Pools combine active questions and enumeration estimates (which overlap); caps only bind new '
                     'questions. New network_dimensionality questions have a family-source cap of one per crystal. '
                     'reachable is each cell on its own; reachable_joint shares structures across cells.')


def main():
    out = plan()
    (ROOT / 'docs/data/batch-plan.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n',
                                                    encoding='utf-8', newline='\n')
    s = out['summary']
    print('目标 %d；现有 %d；各格单独最多 %d，十二格一起最多 %d；满 %d 格、可补满 %d 格、补不满 %d 格；论文题 %d（%.1f%%）'
          % (s['target'], s['held'], s['reachable_each_cell'], s['reachable_joint'], s['cells_full'],
             s['cells_reachable'], s['cells_short'], s['paper_questions'], 100 * s['paper_share']))
    for c in out['cells']:
        print('%-4s%-4s 现有 %3d  单独最多 %3d  一起 %3d  族 %2d  来源 %3d  %s' % (
            DOMAIN_ZH[c['domain']], ABILITY_ZH[c['ability']], c['held'], c['reachable'], c['reachable_joint'],
            c['families_in_pool'], c['sources_in_pool'], '; '.join(c['gaps']) or 'OK'))


if __name__ == '__main__':
    main()
