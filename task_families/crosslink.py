"""Crosslinker site design (spec: templates/family-specs/crosslink_design.md).

crosslink_design (design): the ATOM records of eight lysines of one protein chain, an amine-reactive crosslinker with
its spacer arm; choose the one lysine pair (of four) whose NZ-NZ distance is within the spacer arm plus two amide C-N
bonds and shorter than its CA-CA distance (side chains pointing toward each other). Wrong options are the pairs a real
misreading would pick: CA-CA only, NZ-NZ without the orientation check, NZ and CA mixed up, sequence spacing.
Residues follow the fix-protein-residues rules (numbers >= 1, no alternate locations, no insertion codes).

The independent checker (checkers/crosslink.py) was written from the spec alone.
"""
import itertools
import math

from . import kit
from .protein_design import excerpt, finish, name

VERSION = '0.1.0'
AMIDE = 1.35
MARGIN = 0.5
SEQUENCE_NEAR = 6            # sequence_spacing: 'close in sequence' means |i - j| <= 6 (spec 6)
CROSSLINKERS = {'DSG': '7.7', 'DSS': '11.4', 'BS(PEG)5': '21.7'}     # spacer arms, angstrom (as printed)
TAG = {'DSG': 'DSG', 'DSS': 'DSS', 'BS(PEG)5': 'PEG5'}
QUESTION = ('The excerpt contains the ATOM records of the 8 lysine residues involved, from chain {CHAIN} of PDB entry '
            '{PDB} ({CONTEXT}), copied unchanged (angstrom). You will crosslink one of the four candidate lysine pairs '
            'with {XL} (spacer arm {L} \xc5), which joins the two side-chain NZ atoms. Treat a pair as crosslinkable when '
            'its NZ–NZ distance is at most {LIM} \xc5 (the spacer arm plus one 1.35 \xc5 amide C–N bond at each '
            'end) and is shorter than its CA–CA distance (both side chains point toward each other). Exactly one of '
            'the four candidate pairs is crosslinkable. Which pair should you crosslink?')
LIMITS = ('刚性几何判据：不计侧链柔性、溶剂可及性、交联剂构象分布与赖氨酸反应活性；朝向只用 NZ–NZ < CA–CA 近似；'
          '真实 XL-MS 的结构相容性检验常用更宽的 Cα–Cα 上限。')
KINDS = (('calpha_only', 3), ('side_chains_away', 3), ('nz_ca_mixed', 2), ('sequence_spacing', 2))


def limit(xl):
    return round(float(CROSSLINKERS[xl]) + 2 * AMIDE, 1)


def lysine(res, n):
    return res[n]['name'].strip() == 'LYS' and {'CA', 'NZ'} <= set(res[n]['atoms'])


def measure(res, i, j):
    A, B = res[i]['atoms'], res[j]['atoms']
    return dict(dN=math.dist(A['NZ'], B['NZ']), dC=math.dist(A['CA'], B['CA']),
                mixed=min(math.dist(A['NZ'], B['CA']), math.dist(A['CA'], B['NZ'])), gap=abs(i - j))


def crosslinkable(m, lim):
    return m['dN'] <= lim and m['dN'] < m['dC']


def clear_answer(m, lim):
    return m['dN'] <= lim - MARGIN and m['dN'] <= m['dC'] - MARGIN


def clear_failure(m, lim):
    """Spec 5.3: fails by at least MARGIN on one criterion, and neither criterion within MARGIN of its edge."""
    return (m['dN'] >= lim + MARGIN or m['dN'] >= m['dC'] + MARGIN) and abs(m['dN'] - lim) >= MARGIN \
        and abs(m['dN'] - m['dC']) >= MARGIN


def classify(m, lim, answer_gap):
    if m['dC'] <= lim and m['dN'] >= lim + MARGIN:
        return 'calpha_only'
    if m['dN'] <= lim - MARGIN and m['dN'] >= m['dC'] + MARGIN:
        return 'side_chains_away'
    if m['mixed'] <= lim:
        return 'nz_ca_mixed'
    if m['gap'] <= SEQUENCE_NEAR and m['gap'] < answer_gap:
        return 'sequence_spacing'
    return 'not_crosslinkable'


REASON = {
    'calpha_only': 'CA–CA %.2f Å 在 %.1f Å 以内，但 NZ–NZ %.2f Å 超出（只看 Cα、不考虑侧链会误选）。',
    'side_chains_away': 'NZ–NZ %.2f Å 在 %.1f Å 以内，但比 CA–CA %.2f Å 长，侧链背向（只看 NZ–NZ、不管朝向会误选）。',
    'nz_ca_mixed': 'NZ 到另一边 CA 最短 %.2f Å 在 %.1f Å 以内，真实 NZ–NZ %.2f Å、CA–CA %.2f Å 不满足（把 Nζ 和 Cα 搞混会误选）。',
    'sequence_spacing': '序列间隔只有 %d（答案 %d），但 NZ–NZ %.2f Å、CA–CA %.2f Å 不满足（只看序列间隔会误选）。',
    'not_crosslinkable': 'NZ–NZ %.2f Å、CA–CA %.2f Å，不满足判据。',
}


def reason(k, m, lim, answer_gap):
    if k == 'calpha_only':
        return REASON[k] % (m['dC'], lim, m['dN'])
    if k == 'side_chains_away':
        return REASON[k] % (m['dN'], lim, m['dC'])
    if k == 'nz_ca_mixed':
        return REASON[k] % (m['mixed'], lim, m['dN'], m['dC'])
    if k == 'sequence_spacing':
        return REASON[k] % (m['gap'], answer_gap, m['dN'], m['dC'])
    return REASON[k] % (m['dN'], m['dC'])


def build(spec, root, seed):
    xl = spec['crosslinker']
    if xl not in CROSSLINKERS:
        raise ValueError('Unknown crosslinker %r' % xl)
    lim = limit(xl)
    pairs = [tuple(sorted(p)) for p in spec['pairs']]
    numbers = [n for p in pairs for n in p]
    if len(pairs) != 4 or len(set(numbers)) != 8 or min(numbers) < 1:
        raise ValueError('Four pairs of eight distinct lysines numbered >= 1 required')
    res, text, digest = excerpt(spec, root, numbers)
    if not all(lysine(res, n) for n in numbers):
        raise ValueError('Every residue must be a lysine with CA and NZ')
    rows = [dict(pair=p, label='%s–%s' % (name(res, p[0]), name(res, p[1])), m=measure(res, *p)) for p in pairs]
    ok = [r for r in rows if crosslinkable(r['m'], lim)]
    if len(ok) != 1 or not clear_answer(ok[0]['m'], lim):
        raise ValueError('Exactly one pair must be clearly crosslinkable')
    w = ok[0]
    if not all(clear_failure(r['m'], lim) for r in rows if r is not w):
        raise ValueError('A wrong pair sits within %.1f A of a criterion' % MARGIN)
    plaus = dict(KINDS)
    others = []
    for r in rows:
        if r is w:
            continue
        k = classify(r['m'], lim, w['m']['gap'])
        others.append((k, r['label'], reason(k, r['m'], lim, w['m']['gap']), plaus.get(k, 1)))
    if sum(o[0] != 'not_crosslinkable' for o in others) < 2:
        raise ValueError('Fewer than two wrong options come from a registered misreading')
    question = (QUESTION.replace('{CHAIN}', spec['chain']).replace('{PDB}', spec['pdb']).replace('{CONTEXT}', spec['context'])
                .replace('{XL}', xl).replace('{L}', CROSSLINKERS[xl]).replace('{LIM}', '%.1f' % lim))
    return finish(spec, seed, w['label'], others,
                  'NZ–NZ %.2f Å ≤ %.1f Å，且短于 CA–CA %.2f Å。' % (w['m']['dN'], lim, w['m']['dC']), question, text, digest,
                  dict(crosslinker=xl, spacer_A=float(CROSSLINKERS[xl]), limit_A=lim,
                       pairs=[dict(label=r['label'], NZ_NZ_A=round(r['m']['dN'], 4), CA_CA_A=round(r['m']['dC'], 4),
                                   NZ_CA_min_A=round(r['m']['mixed'], 4), sequence_gap=r['m']['gap']) for r in rows],
                       limits=LIMITS),
                  max(r['m']['dC'] for r in rows) / 10, '候选赖氨酸对中最大的 CA–CA 距离', spec['pdb'])


# ------------------------------------------------------------------ enumeration support
def candidate_sets(res, numbers, pdb, xl):
    """[(answer pair, [four pairs])]: every clearly crosslinkable pair with three clear failures of distinct lysines,
    one per misreading class in spec 6 order, then fillers (kit.digest order)."""
    lim = limit(xl)
    lys = [n for n in numbers if lysine(res, n)]
    rows = {p: measure(res, *p) for p in itertools.combinations(sorted(lys), 2)}
    out = []
    for good, m in sorted(rows.items()):
        if not clear_answer(m, lim):
            continue
        pool = [(p, x) for p, x in rows.items() if not set(p) & set(good) and clear_failure(x, lim)]
        pool.sort(key=lambda t: kit.digest('crosslink_design', pdb, xl, str(good), str(t[0])))
        chosen, used = [], set(good)
        for k in [k for k, _ in KINDS] + ['not_crosslinkable']:
            for p, x in pool:
                if len(chosen) == 3:
                    break
                if set(p) & used or classify(x, lim, m['gap']) != k:
                    continue
                chosen.append(p)
                used |= set(p)
                if k != 'not_crosslinkable':
                    break
        if len(chosen) == 3 and sum(classify(rows[p], lim, m['gap']) != 'not_crosslinkable' for p in chosen) >= 2:
            out.append((good, [good] + chosen))
    return out
