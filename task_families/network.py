"""Bonded-network dimensionality (spec: templates/family-specs/network_dimensionality.md).

network_dimensionality (perception): one conventional cell of a crystal and a bond criterion written into the
question (1.2 x the sum of Cordero covalent radii, periodic images included; metal-metal pairs bonded only in crystals
without non-metals). The answer is the dimensionality (0-3) of the bonded components: the rank of the lattice
translations that carry a component onto its own images. Three variants: every bond; only the bonds among a stated
element set (silicate polymerisation, [BX6] connectivity, FeAs layers); bonds plus hydrogen bonds (H-bonded networks
of molecular crystals). The wrong options are the other three dimensions, each labelled with the misreading that gives
it: restriction ignored, hydrogen bonds counted or forgotten, coordination bonds missed, no periodic images, bonds
crossing the cell faces taken as extension, a looser or tighter cutoff.

Every number follows from the table as printed (cell parameters at the header's precision). The independent checker
(checkers/network.py) was written from the spec alone.
"""
import collections
import itertools
import math
from fractions import Fraction

import numpy as np

from . import kit
from .cell import read_cif
from .epitaxy import composition
from .polyhedra import image_range, load

VERSION = '0.1.0'
FACTOR = 1.2                 # stated in the question
LOOSE, TIGHT = 1.35, 1.05    # loose_cutoff / tight_cutoff misreadings
DELTA = 0.03                 # angstrom: the answer may not change when every cutoff moves by this much (spec 5.3)
HB_MAX, HB_ANGLE = 2.50, 120.0
HB_DELTA_ANGLE = 1.0         # degree, with DELTA on H...A (spec 5.3)
MAX_ATOMS = 600
RADII = {
    'H': 0.31, 'Li': 1.28, 'Be': 0.96, 'B': 0.84, 'C': 0.76, 'N': 0.71, 'O': 0.66, 'F': 0.57, 'Na': 1.66, 'Mg': 1.41,
    'Al': 1.21, 'Si': 1.11, 'P': 1.07, 'S': 1.05, 'Cl': 1.02, 'K': 2.03, 'Ca': 1.76, 'Sc': 1.70, 'Ti': 1.60, 'V': 1.53,
    'Cr': 1.39, 'Mn': 1.61, 'Fe': 1.52, 'Co': 1.50, 'Ni': 1.24, 'Cu': 1.32, 'Zn': 1.22, 'Ga': 1.22, 'Ge': 1.20,
    'As': 1.19, 'Se': 1.20, 'Br': 1.20, 'Rb': 2.20, 'Sr': 1.95, 'Y': 1.90, 'Zr': 1.75, 'Nb': 1.64, 'Mo': 1.54,
    'Ru': 1.46, 'Rh': 1.42, 'Pd': 1.39, 'Ag': 1.45, 'Cd': 1.44, 'In': 1.42, 'Sn': 1.39, 'Sb': 1.39, 'Te': 1.38,
    'I': 1.39, 'Cs': 2.44, 'Ba': 2.15, 'La': 2.07, 'Ce': 2.04, 'Nd': 2.01, 'Sm': 1.98, 'Eu': 1.98, 'Gd': 1.96,
    'Er': 1.89, 'Yb': 1.87, 'Lu': 1.87, 'Hf': 1.75, 'Ta': 1.70, 'W': 1.62, 'Re': 1.51, 'Os': 1.44, 'Ir': 1.41,
    'Pt': 1.36, 'Au': 1.36, 'Hg': 1.32, 'Tl': 1.45, 'Pb': 1.46, 'Bi': 1.48}
NONMETALS = ('H', 'B', 'C', 'N', 'O', 'F', 'Si', 'P', 'S', 'Cl', 'As', 'Se', 'Br', 'Te', 'I')
HB_ATOMS = ('N', 'O', 'F')
OPTIONS = {0: '0 (finite molecules or clusters)', 1: '1 (infinite chains)', 2: '2 (infinite layers)',
           3: '3 (three-dimensional framework)'}
QUESTION = ('The table lists every atom of one conventional cell of the crystal {NAME} (cell parameters in its first '
            'line). Bonds: two atoms are bonded when their distance, periodic images of the cell included, is at most '
            '1.2 \xd7 (r₁ + r₂), with these covalent radii r (\xc5): {RADII}. The criterion applies to '
            'covalent, coordination (metal–ligand) and ionic contacts alike, except that two metal atoms are '
            'bonded only in a crystal without non-metal atoms (non-metals here: H, B, C, N, O, F, Si, P, S, Cl, As, '
            'Se, Br, Te, I).{VARIANT} The bonds join atoms into connected components; atoms with no bond are ignored. '
            'The dimensionality of a component is the number of independent lattice directions along which it extends '
            'without end: 0 for a finite molecule or cluster, 1 for a chain, 2 for a layer, 3 for a framework. All '
            'components of this crystal have the same dimensionality. What is it?')
SUBSET_TEXT = ' Consider only the bonds whose two atoms are both of the elements {LIST}; ignore every other bond.'
HBOND_TEXT = (' Hydrogen bonds also count as bonds: an H atom bonded to an N, O or F atom D forms a hydrogen bond to an '
              'N, O or F atom A (A not bonded to that H) when H\xb7\xb7\xb7A ≤ 2.50 \xc5 and the angle '
              'D–H\xb7\xb7\xb7A ≥ 120\xb0.')
LIMITS = ('键按共价半径 × 1.2 的几何判据判定，不按键价、电子密度或能量；离子接触也算键（NaCl 是 3 维）。理想晶胞坐标，不含热振动与无序；'
          '不计 CIF 未给出的 H 原子。维度是题面判据下的拓扑结论，换判据（如范德华接触）可得出不同维度。')
MISREADINGS = (     # (rule, plausibility, note); spec 6, in this order
    ('restriction_ignored', 3, '忽略「只看指定元素」，用全部键'),
    ('hydrogen_bonds_ignored', 3, '忘了把氢键算进去'),
    ('hydrogen_bonds_as_bonds', 3, '把氢键当成键'),
    ('metal_ligand_bonds_missed', 3, '漏掉配位键（金属与非金属之间的键都不算）'),
    ('single_cell', 3, '不考虑周期像，只连表里同一晶胞内的原子'),
    ('boundary_crossing', 2, '有键穿过哪几个方向的晶胞面就算在哪几个方向延伸'),
    ('loose_cutoff', 2, '判据放宽到 1.35 × (r₁ + r₂)'),
    ('tight_cutoff', 1, '判据收紧到 1.05 × (r₁ + r₂)'),
)


def element_list(S):
    S = sorted(S)
    return S[0] if len(S) == 1 else '%s and %s' % (', '.join(S[:-1]), S[-1])


class Network:
    """One table as the student reads it, with every atom pair close enough to matter for any rule of this family."""

    def __init__(self, root, asset, name):
        self.cell, self.rows, self.text, self.digest = load(dict(asset=asset, name=name), root)
        self.el = [e for e, _ in self.rows]
        missing = sorted({e for e in self.el if e not in RADII})
        if missing:
            raise ValueError('No covalent radius for %s' % ', '.join(missing))
        if len(self.rows) > MAX_ATOMS:
            raise ValueError('More than %d atoms' % MAX_ATOMS)
        self.metal_only = not any(e in NONMETALS for e in self.el)
        self.L = np.array(self.cell.vectors)
        self.F = np.array([f for _, f in self.rows], dtype=float)
        self.pairs = self._pairs()

    def _pairs(self):
        """(i, j, t, d) for every ordered pair, image t of j, with d up to the widest limit any rule here uses."""
        r = np.array([RADII[e] for e in self.el])
        reach = max(LOOSE * 2 * r.max(), FACTOR * 2 * r.max() + DELTA, HB_MAX + DELTA) + 0.01
        shifts = np.array(list(itertools.product(*image_range(self.cell, reach))), dtype=float)
        out = []
        for i in range(len(self.rows)):
            d = np.linalg.norm((self.F[None, :, :] + shifts[:, None, :] - self.F[i]) @ self.L, axis=2)
            lim = np.maximum(np.maximum(LOOSE * (r[i] + r), FACTOR * (r[i] + r) + DELTA), HB_MAX + DELTA)
            s, j = np.nonzero((d > 1e-6) & (d <= lim[None, :]))
            out.extend((i, int(b), tuple(int(x) for x in shifts[a]), float(d[a, b])) for a, b in zip(s, j))
        return out

    def may_bond(self, i, j):
        return self.metal_only or self.el[i] in NONMETALS or self.el[j] in NONMETALS

    def covalent(self, factor=FACTOR, offset=0.0, subset=None, metal_ligand=True):
        el = self.el
        out = []
        for i, j, t, d in self.pairs:
            if d <= factor * (RADII[el[i]] + RADII[el[j]]) + offset and self.may_bond(i, j):
                if subset is not None and not (el[i] in subset and el[j] in subset):
                    continue
                if not metal_ligand and (el[i] in NONMETALS) != (el[j] in NONMETALS):
                    continue
                out.append((i, j, t))
        return out

    def hydrogen(self, bonds, dmax=HB_MAX, amin=HB_ANGLE):
        """Hydrogen bonds h...A (spec 4.2) given the covalent bonds at the same cutoff."""
        el = self.el
        donors = collections.defaultdict(list)
        bonded = set(bonds)
        for i, j, t in bonds:
            if el[i] == 'H' and el[j] in HB_ATOMS:
                donors[i].append((j, t))
        out = []
        for i, j, t, d in self.pairs:
            if i not in donors or el[j] not in HB_ATOMS or d > dmax or (i, j, t) in bonded:
                continue
            h = self.F[i] @ self.L
            a = (self.F[j] + np.array(t)) @ self.L
            for dj, dt in donors[i]:
                u = (self.F[dj] + np.array(dt)) @ self.L - h
                v = a - h
                ang = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(u, v) / np.linalg.norm(u) / np.linalg.norm(v))))))
                if ang >= amin:
                    out.append((i, j, t))
                    break
        return out

    def edges(self, mode, subset=None, offset=0.0, hb=(HB_MAX, HB_ANGLE), factor=FACTOR, metal_ligand=True,
              add_hbonds=False):
        es = self.covalent(factor, offset, subset if mode == 'subset' else None, metal_ligand)
        if mode == 'hbond' or add_hbonds:
            full = self.covalent(factor, offset)            # donors are found with every covalent bond
            hbs = self.hydrogen(full, *hb)
            if mode == 'subset':
                hbs = [(i, j, t) for i, j, t in hbs if self.el[i] in subset and self.el[j] in subset]
            es = es + hbs
        return es


def dimensions(n, edges):
    """Sorted distinct dimensionalities of the components that have at least one bond (spec 4.3)."""
    adj = collections.defaultdict(list)
    for i, j, t in edges:
        adj[i].append((j, t))
        adj[j].append((i, tuple(-x for x in t)))
    seen, found = {}, set()
    for s in sorted(adj):
        if s in seen:
            continue
        seen[s] = (0, 0, 0)
        stack, vecs = [s], set()
        while stack:
            i = stack.pop()
            for j, t in adj[i]:
                p = tuple(a + b for a, b in zip(seen[i], t))
                if j not in seen:
                    seen[j] = p
                    stack.append(j)
                else:
                    v = tuple(a - b for a, b in zip(p, seen[j]))
                    if any(v):
                        vecs.add(v)
        found.add(rank(vecs))
    return sorted(found)


def rank(vectors):
    """Exact rank of integer 3-vectors (fraction-free Gaussian elimination)."""
    rows = [[Fraction(x) for x in v] for v in vectors]
    r = 0
    for col in range(3):
        piv = next((k for k in range(r, len(rows)) if rows[k][col] != 0), None)
        if piv is None:
            continue
        rows[r], rows[piv] = rows[piv], rows[r]
        for k in range(len(rows)):
            if k != r and rows[k][col] != 0:
                f = rows[k][col] / rows[r][col]
                rows[k] = [a - f * b for a, b in zip(rows[k], rows[r])]
        r += 1
    return r


def crossing_rank(edges):
    return rank({t for _, _, t in edges if any(t)})


def solve(net, mode, subset=None, side=0):
    """Distinct component dimensions under the stated rule; side -1 / +1 moves every limit to its strict / loose edge."""
    hb = {0: (HB_MAX, HB_ANGLE), -1: (HB_MAX - DELTA, HB_ANGLE + HB_DELTA_ANGLE),
          1: (HB_MAX + DELTA, HB_ANGLE - HB_DELTA_ANGLE)}[side]
    return dimensions(len(net.rows), net.edges(mode, subset, offset=side * DELTA, hb=hb))


def answer(net, mode, subset=None):
    """The dimensionality, or a ValueError naming the failed precondition (spec 5.2-5.3)."""
    d = solve(net, mode, subset)
    if not d:
        raise ValueError('No bond under the stated rule')
    if len(d) != 1:
        raise ValueError('Components of different dimensionality: %s' % d)
    for side in (-1, 1):
        if solve(net, mode, subset, side) != d:
            raise ValueError('Answer changes when every cutoff moves by %s (side %+d)' % (DELTA, side))
    return d[0]


def misread(net, mode, subset, truth):
    """{rule: dimension} for every misreading of spec 6 that applies (max over components)."""
    n, out = len(net.rows), {}
    top = lambda es: max(dimensions(n, es) or [0])
    if mode == 'subset':
        out['restriction_ignored'] = top(net.edges('all'))
    if mode == 'hbond':
        out['hydrogen_bonds_ignored'] = top(net.edges('all'))
    elif 'H' in net.el:
        plain = net.edges(mode, subset)
        withhb = net.edges(mode, subset, add_hbonds=True)
        if len(withhb) > len(plain):
            out['hydrogen_bonds_as_bonds'] = top(withhb)
    stated = net.edges(mode, subset)
    if any((net.el[i] in NONMETALS) != (net.el[j] in NONMETALS) for i, j, _ in stated):
        out['metal_ligand_bonds_missed'] = top(net.edges(mode, subset, metal_ligand=False))
    out['single_cell'] = 0
    out['boundary_crossing'] = crossing_rank(stated)
    out['loose_cutoff'] = top(net.edges(mode, subset, factor=LOOSE))
    out['tight_cutoff'] = top(net.edges(mode, subset, factor=TIGHT))
    return out


def question_text(net, name, mode, subset):
    radii = ', '.join('%s %.2f' % (e, RADII[e]) for e in sorted(set(net.el)))
    variant = SUBSET_TEXT.replace('{LIST}', element_list(subset)) if mode == 'subset' else         HBOND_TEXT if mode == 'hbond' else ''
    return QUESTION.replace('{NAME}', name).replace('{RADII}', radii).replace('{VARIANT}', variant)


def check_variant(net, mode, subset):
    """Spec 5.4-5.6 for the restricted and hydrogen-bond variants; returns (answer, answer with every bond)."""
    truth = answer(net, mode, subset)
    if mode == 'all':
        return truth, truth
    if mode == 'subset':
        if not subset or not set(subset) <= set(net.el):
            raise ValueError('Element set must be a non-empty subset of the crystal elements')
        if not net.edges('subset', subset):
            raise ValueError('No bond among the stated elements')
    if mode == 'hbond':
        if 'H' not in net.el:
            raise ValueError('No H atom in the table')
        if not net.hydrogen(net.covalent()):
            raise ValueError('No hydrogen bond')
    base = answer(net, 'all')
    if base == truth:
        raise ValueError('The variant does not change the answer of the every-bond question')
    return truth, base


def build(spec, root, seed):
    net = Network(root, spec['asset'], spec['name'])
    mode = spec.get('mode', 'all')
    if mode not in ('all', 'subset', 'hbond'):
        raise ValueError('Unknown variant %r' % mode)
    subset = sorted(spec['subset']) if mode == 'subset' else None
    truth, base = check_variant(net, mode, subset)
    wrong = misread(net, mode, subset, truth)
    why = {}
    for rule, plaus, note in MISREADINGS:
        if rule in wrong and wrong[rule] != truth and wrong[rule] not in why:
            why[wrong[rule]] = (rule, '%s，得 %d 维。' % (note, wrong[rule]), plaus)
    if not any(p >= 2 for _, _, p in why.values()):
        raise ValueError('No wrong option comes from a misreading of plausibility >= 2')
    others = []
    for d in range(4):
        if d != truth:
            rule, reason, plaus = why.get(d, ('other_dimension', '补位：不是任何登记误读的结果。', 1))
            others.append((rule, OPTIONS[d], reason, plaus))
    comps = len(set(i for i, _, _ in net.edges(mode, subset)))
    order = kit.place(('correct', OPTIONS[truth], '按题面判据（含周期像）求连通分量，平移闭合矢量的秩为 %d。' % truth, 3),
                      others, spec.get('target_position'), seed, spec['id'], key=lambda p: p[1])
    options = [dict(label=l, value=p[1]) for l, p in zip(kit.LABELS, order)]
    key = kit.validate_verdicts(options, [p[0] == 'correct' for p in order])
    audit = [dict(label=l, value=p[1], rule=p[0], reason=p[2], is_correct=p[0] == 'correct')
             for l, p in zip(kit.LABELS, order)]
    checks = dict(variant=mode, subset=subset, dimensionality=truth, every_bond_dimensionality=base,
                  bonded_atoms=comps, robust_to_cutoff_shift=DELTA, misreadings=wrong,
                  hydrogen_bonds=len(net.hydrogen(net.covalent())) if 'H' in net.el else 0, limits=LIMITS)
    longest = net.cell.longest
    return dict(question=question_text(net, spec['name'], mode, subset), scope=spec['scope'],
                inputs=[dict(name=spec['id'] + '-cell.txt', format='fractional-cell-table',
                             unit='fractional; a, b, c in angstrom', text=net.text)],
                numeric=None, options=options, correct_label=key, option_audit=audit, excluded_candidates=[], rank=None,
                checks=checks,
                scales=dict(input_nm=longest / 10, reasoning_nm=longest / 10,
                            reasoning_definition='晶胞最长边：判断分量是否连回自己周期像所需的尺度'),
                input_hashes={spec['asset']: net.digest})


# ------------------------------------------------------------------ enumeration support
def variants(net):
    """(mode, subset) proposals of spec 7 for one crystal."""
    metals = sorted({e for e in net.el if e not in NONMETALS})
    nonm = sorted({e for e in net.el if e in NONMETALS})
    out = [('all', None)]
    if metals and nonm:
        out.append(('subset', nonm))
        if len(metals) >= 2:
            out += [('subset', sorted([m] + nonm)) for m in metals]
    if 'H' in net.el:
        out.append(('hbond', None))
    return out


def isotype(net):
    """Stoichiometry pattern and cell shape: isotypic crystals (rock salt NaCl, MgO, NiO; the five Al20XV2) give the same
    every-bond question with other element symbols, so only one of them is kept (spec 7)."""
    counts = sorted(n for _, n in composition(net.rows))
    p = net.cell.params
    return (tuple(counts), round(p['b'] / p['a'], 2), round(p['c'] / p['a'], 2),
            round(p['alpha']), round(p['beta']), round(p['gamma']))


_PLAN = {}


def plan(root, crystals):
    """{cod: [(mode, subset), ...]} that pass spec 5, deduplicated (spec 7) keeping the lowest COD number: every-bond
    questions by (isotype, atoms, answer), the variants by (composition, atoms, variant, answer). Cached per root."""
    if root in _PLAN:
        return _PLAN[root]
    found = []
    for c in sorted(crystals, key=lambda c: int(c['cod'])):
        if c.get('source_kind') == 'xyz_cell':
            continue
        if len(read_cif(root / 'docs' / c['asset'])[1]) > MAX_ATOMS:
            continue
        try:
            net = Network(root, c['asset'], c['name'])
        except ValueError:
            continue
        comp = composition(net.rows)
        for mode, subset in variants(net):
            try:
                truth, _ = check_variant(net, mode, subset)
            except ValueError:
                continue
            same = (isotype(net) if mode == 'all' else comp, len(net.rows), mode, tuple(subset or ()), truth)
            found.append((c['cod'], mode, subset, same))
    seen, out = set(), {}
    for cod, mode, subset, k in found:
        if k in seen:
            continue
        seen.add(k)
        out.setdefault(cod, []).append((mode, subset))
    _PLAN[root] = out
    return out
