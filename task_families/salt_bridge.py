"""Salt-bridge identification (spec: templates/family-specs/salt_bridge.md).

salt_bridge (perception): the ATOM records of eight residues of one protein chain and four candidate acidic-basic
residue pairs; exactly one pair has a side-chain carboxylate oxygen within 4.0 A of a side-chain nitrogen (Barlow &
Thornton 1983). The wrong options are pairs that a common misreading would take for a salt bridge: closer C-alpha
atoms, backbone O/N counted, a 5 A cutoff. Residues follow the fix-protein-residues rules (numbers >= 1, no
alternate locations, no insertion codes), enforced by protein_design.excerpt and enumerators.residues_of.

The independent checker (checkers/salt_bridge.py) was written from the spec alone.
"""
import itertools
import math

from . import kit
from .protein_design import excerpt, finish, name

VERSION = '0.1.0'
CUTOFF = 4.0
ANSWER_MAX, WRONG_MIN, LOOSE = 3.8, 4.3, 5.0     # spec 5.3, 5.4, 6
ACID = {'ASP': ('OD1', 'OD2'), 'GLU': ('OE1', 'OE2')}
BASE = {'LYS': ('NZ',), 'ARG': ('NE', 'NH1', 'NH2')}
QUESTION = ('The excerpt contains the ATOM records of the 8 residues involved, from chain {CHAIN} of PDB entry {PDB} '
            '({CONTEXT}), copied unchanged (angstrom). A salt bridge is a pair of an acidic residue (Asp or Glu) and a '
            'basic residue (Lys or Arg) in which at least one side-chain carboxylate oxygen (Asp OD1 or OD2, Glu OE1 or '
            'OE2) lies within 4.0 \xc5 of at least one side-chain nitrogen (Lys NZ, Arg NE, NH1 or NH2). Exactly one of '
            'the four candidate pairs forms a salt bridge. Which pair is it?')
LIMITS = '几何判据：只看侧链 O–N 距离，不看质子化状态、溶剂暴露与静电能；晶体结构单一构象；His 不算碱性残基。'
KINDS = (('calpha_closer', 3, '只看 Cα 远近：Cα–Cα %.2f Å 比答案的 %.2f Å 还近，但侧链 O–N 最短 %.2f Å'),
         ('backbone_atoms', 2, '把主链原子也算进来：任一 O 到任一 N 最短 %.2f Å ≤ 4.0 Å，但侧链 O–N 最短 %.2f Å'),
         ('loose_cutoff', 2, '截断放宽到 5.0 Å：侧链 O–N 最短 %.2f Å'))


def kind(res, n):
    return res[n]['name'].strip()


def usable(res, n, table):
    k = kind(res, n)
    return k in table and 'CA' in res[n]['atoms'] and all(a in res[n]['atoms'] for a in table[k])


def measure(res, a, b):
    """(side-chain O-N minimum, C-alpha distance, any-O to any-N minimum) for acid a and base b."""
    A, B = res[a]['atoms'], res[b]['atoms']
    sc = min(math.dist(A[x], B[y]) for x in ACID[kind(res, a)] for y in BASE[kind(res, b)])
    ca = math.dist(A['CA'], B['CA'])
    anyon = min(math.dist(A[x], B[y]) for x in A if x.startswith('O') for y in B if y.startswith('N'))
    return sc, ca, anyon


def classify(m, answer_ca):
    """Spec 6: the first misreading class a failing pair belongs to."""
    sc, ca, anyon = m
    if ca < answer_ca:
        return 'calpha_closer'
    if anyon <= CUTOFF:
        return 'backbone_atoms'
    if sc <= LOOSE:
        return 'loose_cutoff'
    return 'no_contact'


def build(spec, root, seed):
    pairs = [tuple(p) for p in spec['pairs']]
    numbers = [n for p in pairs for n in p]
    if len(pairs) != 4 or len(set(numbers)) != 8:
        raise ValueError('Four pairs of eight distinct residues required')
    res, text, digest = excerpt(spec, root, numbers)
    if any(n < 1 for n in numbers):
        raise ValueError('Residue numbers must be >= 1')
    rows = []
    for a, b in pairs:
        if not (usable(res, a, ACID) and usable(res, b, BASE)):
            raise ValueError('Each pair must be Asp/Glu then Lys/Arg with the named atoms present')
        rows.append(dict(pair=(a, b), label='%s–%s' % (name(res, a), name(res, b)), m=measure(res, a, b)))
    bridges = [r for r in rows if r['m'][0] <= CUTOFF]
    if len(bridges) != 1 or bridges[0]['m'][0] > ANSWER_MAX:
        raise ValueError('Exactly one pair must bridge, with O-N <= %.1f A' % ANSWER_MAX)
    w = bridges[0]
    if any(r['m'][0] < WRONG_MIN for r in rows if r is not w):
        raise ValueError('A wrong pair sits within %.1f A' % WRONG_MIN)
    notes = {k: (p, t) for k, p, t in KINDS}
    others, misread = [], 0
    for r in rows:
        if r is w:
            continue
        k = classify(r['m'], w['m'][1])
        sc, ca, anyon = r['m']
        if k == 'calpha_closer':
            reason = notes[k][1] % (ca, w['m'][1], sc)
        elif k == 'backbone_atoms':
            reason = notes[k][1] % (anyon, sc)
        elif k == 'loose_cutoff':
            reason = notes[k][1] % sc
        else:
            reason = '侧链 O–N 最短 %.2f Å，远超 4.0 Å。' % sc
        misread += k != 'no_contact'
        others.append((k, r['label'], reason + ('。' if not reason.endswith('。') else ''),
                       notes[k][0] if k in notes else 1))
    if misread < 2:
        raise ValueError('Fewer than two wrong options come from a registered misreading')
    question = QUESTION.replace('{CHAIN}', spec['chain']).replace('{PDB}', spec['pdb']).replace('{CONTEXT}', spec['context'])
    return finish(spec, seed, w['label'], others, '侧链 O–N 最短 %.2f Å ≤ 4.0 Å（Cα–Cα %.2f Å）。' % (w['m'][0], w['m'][1]),
                  question, text, digest,
                  dict(pairs=[dict(label=r['label'], sidechain_ON_A=round(r['m'][0], 4), calpha_A=round(r['m'][1], 4),
                                   any_ON_A=round(r['m'][2], 4)) for r in rows],
                       cutoff_A=CUTOFF, limits=LIMITS),
                  max(r['m'][1] for r in rows) / 10, '候选残基对中最大的 Cα–Cα 距离', spec['pdb'])


# ------------------------------------------------------------------ enumeration support
def candidate_sets(res, numbers, pdb):
    """[(answer pair, [four pairs])] for one chain: every bridging pair with O-N <= ANSWER_MAX, with three wrong
    pairs of distinct residues chosen per spec 6 (one per misreading class in order, then fillers, kit.digest order)."""
    acids = [n for n in numbers if usable(res, n, ACID)]
    bases = [n for n in numbers if usable(res, n, BASE)]
    rows = {(a, b): measure(res, a, b) for a, b in itertools.product(acids, bases)}
    out = []
    for good, m in sorted(rows.items()):
        if m[0] > ANSWER_MAX:
            continue
        pool = [(p, x) for p, x in rows.items() if x[0] >= WRONG_MIN and not set(p) & set(good)]
        pool.sort(key=lambda t: kit.digest('salt_bridge', pdb, str(good), str(t[0])))
        chosen, used = [], set(good)
        for k, _, _ in KINDS + (('no_contact', 1, ''),):
            for p, x in pool:
                if len(chosen) == 3:
                    break
                if set(p) & used or classify(x, m[1]) != k:
                    continue
                chosen.append(p)
                used |= set(p)
                if k != 'no_contact':
                    break                       # one per misreading class
        if len(chosen) == 3 and sum(classify(rows[p], m[1]) != 'no_contact' for p in chosen) >= 2:
            out.append((good, [good] + chosen))
    return out
