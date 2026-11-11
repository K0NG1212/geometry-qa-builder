"""Assign validated 2026-11-07 A1 source IDs to the draft taxonomy's scientific leaves.

python tools/assign_a1_subdomains.py                     # 2026-11-07 批（行为不变，仍要求 75 个）
python tools/assign_a1_subdomains.py --plan templates/a1-download-plan-s4-2026-11-11.json
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAXONOMY = ROOT / 'templates/subdomain-draft.json'
PLANS = (ROOT / 'templates/a1-download-plan.json',
         ROOT / 'templates/a1-download-plan-assembly-2026-11-07.json')

PIXEL_LEAF = {
    'B8 1-10': 'B8a', 'B8 10-100': 'B8e', 'M1 1-10': 'M1b',
    'P1 1-10': 'P1b', 'P2 0.1-1': 'P2a', 'M7 0.1-1': 'M7a',
    'B5 0.1-1': 'B5b', 'B7 0.1-1': 'B7a', 'C5 1-10': 'C5a',
    'C6 1-10': 'C6a', 'C3 1-10': 'C3b', 'P3 1-10': 'P3a',
    'M2 1-10': 'M2c', 'M3 1-10': 'M3a', 'M5 1-10': 'M5a',
    'M8 1-10': 'M8a', 'P5 1-10': 'P5c', 'C7 1-10': 'C7a',
    'B4 1-10': 'B4b', 'M6 10-100': 'M6a', 'P4 10-100': 'P4a',
}
EXCEPTIONS = {
    # Ion channels and aquaporins rather than carrier transporters.
    '3HD6': 'B4a', '5I32': 'B4a', '2W2E': 'B4a', '3B9Y': 'B4a',
    '6QZI': 'B4a', '3C02': 'B4a',
    # Halide perovskite instead of a binary semiconductor.
    '4127358': 'M3b',
    # RUVB 两个条目在 11-07 批之后经人工并区改归 B8f（fd658d5 合入 Codex 工作区），
    # 沿用 EXCEPTIONS 机制让工具与现行 taxonomy 一致，重跑保持幂等。
    '1IN7': 'B8f', '1IN6': 'B8f',
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plan', action='append', default=[],
                        help='追加的本轮 A1 计划文件（可多次），只登记其中仍通过验证（在注册表里）的条目')
    args = parser.parse_args()
    extra_plans = []
    for p in args.plan:
        path = Path(p)
        path = path if path.is_absolute() else ROOT / path
        extra_plans.append(path.resolve())
    taxonomy = json.loads(TAXONOMY.read_text(encoding='utf-8'))
    registry = json.loads((ROOT / 'templates/structures.json').read_text(encoding='utf-8'))
    valid = {
        'cod': {str(p['cod']).upper() for p in registry['crystals']},
        'pdb': {p['pdb'].upper() for section in ('structures', 'assemblies') for p in registry[section]},
    }
    leaves = {leaf['id'] for domain in taxonomy['domains'] for one in domain['l1'] for leaf in one['leaves']}
    assigned = {'cod': {}, 'pdb': {}}
    # 11-07 批仍要求恰好 75 个（两个默认计划）；追加计划按其中通过验证的条目数上调期望值。
    expected = 75
    for path in extra_plans:
        plan = json.loads(path.read_text(encoding='utf-8'))
        for target in plan['targets']:
            if target['database'] in assigned:
                expected += sum(1 for e in target['entries'] if e['id'].upper() in valid[target['database']])
    for path in list(PLANS) + extra_plans:
        plan = json.loads(path.read_text(encoding='utf-8'))
        for target in plan['targets']:
            kind = target['database']
            if kind not in assigned:
                continue
            leaf = PIXEL_LEAF[target['pixel']]
            for entry in target['entries']:
                ident = entry['id'].upper()
                if ident not in valid[kind]:
                    continue
                chosen = EXCEPTIONS.get(ident, leaf)
                if chosen not in leaves:
                    raise ValueError('Unknown taxonomy leaf: ' + chosen)
                previous = assigned[kind].setdefault(ident, chosen)
                if previous != chosen:
                    raise ValueError('Conflicting A1 assignments for ' + ident)
    if sum(map(len, assigned.values())) != expected:
        raise ValueError('Expected %d validated source IDs; got %d' %
                         (expected, sum(map(len, assigned.values()))))
    for kind, rows in assigned.items():
        for ident, leaf in rows.items():
            old = taxonomy['assignment'][kind].get(ident)
            if old and old != leaf:
                raise ValueError('Existing assignment conflicts for %s: %s / %s' % (ident, old, leaf))
            taxonomy['assignment'][kind][ident] = leaf
    TAXONOMY.write_text(json.dumps(taxonomy, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('Assigned %d COD and %d PDB source IDs' % (len(assigned['cod']), len(assigned['pdb'])))


if __name__ == '__main__':
    main()
