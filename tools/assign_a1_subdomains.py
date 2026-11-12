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
    # S2 生物（2026-11-11）：单链酶/调控/载体、成孔毒素、衣壳、核小体
    'B1 0.1-1': 'B1a', 'B2 0.1-1': 'B2a', 'B3 0.1-1': 'B3a',
    'B5 1-10': 'B5a', 'B6 10-100': 'B6a', 'B6 100-1000': 'B6a', 'B7 1-10': 'B7c',
    # S3 化学（2026-11-11）：有机小分子、分子配合物、肽/蛋白-配体
    'C1 0.1-1': 'C1a', 'C3 0.1-1': 'C3b', 'C7 0.1-1': 'C7b',
    # S9 生物（2026-11-12）：单链蛋白补 design 格；默认叶按对象，具体归叶见 EXCEPTIONS
    'B4 0.1-1': 'B4b', 'B6 0.1-1': 'B6a', 'B9 0.1-1': 'B9a',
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
    # S2 生物批（2026-11-11，叶子超出像素默认叶时按对象归类）。
    '1US0': 'B1b', '3W5H': 'B1b', '1IQC': 'B1b',          # 氧化还原酶
    '1ZIN': 'B1c', '3ADK': 'B1c',                          # 转移酶（腺苷酸激酶）
    '1EXR': 'B2b',                                          # 钙调蛋白：信号与调控
    '2OV0': 'B3b', '7FEZ': 'B3b', '6S2M': 'B3b', '1TFD': 'B3b',
    '9X0K': 'B3b', '1NF4': 'B3b',                           # 铁蛋白/ bacterioferritin：金属储存
    '9FML': 'B5a',                                          # 成孔毒素七聚体
    '6TMH': 'B8c', '2HLD': 'B8c',                          # ATP 合酶：能量转换
    '6CGV': 'B6a',                                          # 人腺病毒：二十面体衣壳（计划里误放在 B8 像素，审查改）
    '4V88': 'B8b',                                          # 80S 核糖体：翻译
    '9B9Q': 'B8d', '7K5W': 'B8d',                          # encapsulin 纳米区室
    '1EQZ': 'B7c', '2PYO': 'B7c', '1AOI': 'B7c',           # 核小体：染色质
    # S3 化学批（2026-11-12）：套索肽是天然产物肽，不按像素默认叶 C7b；
    # 茂金属走 C3c 叶子（像素 C3 0.1-1 的默认叶是 C3b）。
    '5OQZ': 'C1d', '7033936': 'C3c',
    # S5 物理晶体 + S6 材料晶体（2026-11-12，Kimi 收集、Claude 审查）：像素默认叶放不下的 23 个按对象归类。
    # 其余 28 个沿用像素默认叶（P2a 磁结构、P3a 单层晶格、P1b、M2c、M3a、M5a、M1b）。
    '9013970': 'P2b', '1524803': 'P2b',    # P2b：拓扑磁结构（B20 磁畴） MnSi、FeGe
    '1528948': 'P2c', '1522909': 'P2c', '4100395': 'P2c',    # P2c：阻挫晶格（kagome） Co3Sn2S2、Mn3Sn、Herbertsmithite
    '9011577': 'P3c', '1200018': 'P3c', '9008997': 'P3c',    # P3c：范德华堆垛多型 2H-graphite、3R-graphite、h-BN
    '7206075': 'M2a', '1010912': 'M2a', '2300612': 'M2a', '9009051': 'M2a',    # M2a：简单氧化物（TiO2、ZrO2 三相） Anatase、m-ZrO2、t-ZrO2、c-ZrO2
    '9005809': 'M2b', '1000022': 'M2b', '1507756': 'M2b', '1508503': 'M2b',    # M2b：复杂氧化物（尖晶石、钙钛矿） Spinel、Perovskite、BaTiO3、LaAlO3
    '7108304': 'M4c', '1540676': 'M4c', '4112882': 'M4c',    # M4c：沸石 ITQ-29、Silicalite-1、ITQ-12
    '4004108': 'M1a', '9008463': 'M1a', '9006486': 'M1a', '9008517': 'M1a',    # M1a：纯金属 aluminium、gold、tungsten、α-titanium
    # S9 生物批（2026-11-12，叶子超出像素默认叶时按对象归类；逐条由 RCSB 元数据确认）。
    '3FMU': 'B1b', '3WGE': 'B1b', '1IX9': 'B1b', '1ZK4': 'B1b', '3L8W': 'B1b',   # 氧化还原酶
    '8PB5': 'B1c', '5P9V': 'B1c', '1O7Q': 'B1c',                                  # 转移酶
    '9IAY': 'B2b', '3X1X': 'B2b', '6HXU': 'B2b', '2PPN': 'B2b',                   # 信号与调控
    '1FJR': 'B4c', '4UXU': 'B4c', '3P2T': 'B4c', '6K0L': 'B4c', '5L74': 'B4c',    # 受体胞外结构域
    '7Y07': 'B5c', '7SNE': 'B5c', '1XTC': 'B5c', '1DTP': 'B5c',                   # 酶类毒素
    '7Z8O': 'B6c', '5X4R': 'B6c', '4H14': 'B6c', '6CHX': 'B6c',                   # 病毒刺突/融合蛋白单结构域
    '1K5N': 'B9b', '5NQ0': 'B9b', '6EH5': 'B9b', '1LK2': 'B9b', '3P73': 'B9b',    # MHC 与 TCR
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
    # 两个默认计划（11-07 批）里通过验证的条目是 76 个：当时登记了 75 个，另有 1SX4（计划里 21 链，
    # 11-07 没做）由 2026-11-11 的 S2 批登记为组装体。追加计划只把「默认计划里没有的」条目计入期望值，
    # 所以单独跑默认计划与加 --plan 都对得上；否则 S2 计划里的 1SX4 会被数两遍。
    expected = 76
    counted = set()
    for path in PLANS:
        for target in json.loads(path.read_text(encoding='utf-8'))['targets']:
            if target['database'] in assigned:
                counted |= {(target['database'], e['id'].upper()) for e in target['entries']}
    for path in extra_plans:
        plan = json.loads(path.read_text(encoding='utf-8'))
        for target in plan['targets']:
            if target['database'] in assigned:
                for e in target['entries']:
                    key = (target['database'], e['id'].upper())
                    if e['id'].upper() in valid[target['database']] and key not in counted:
                        counted.add(key)
                        expected += 1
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
    # Windows 的 write_text 会把 '\n' 转 CRLF，整文件行尾被改；用字节写死 LF。
    TAXONOMY.write_bytes((json.dumps(taxonomy, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    print('Assigned %d COD and %d PDB source IDs' % (len(assigned['cod']), len(assigned['pdb'])))


if __name__ == '__main__':
    main()
