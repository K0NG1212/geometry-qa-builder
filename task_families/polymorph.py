"""Polymorph comparison (spec: templates/family-specs/polymorph_comparison.md).

polymorph_comparison (inference): two crystal structures of one composition (two phases: different space groups),
shown without phase names. Two asks:
  density_ratio        rho1/rho2 = (N1/V1)/(N2/V2) to three decimals (same composition: the masses cancel);
  coordination_change  the mean first-shell coordination number of a cation (or of the element, for an element)
                       from crystal 1 to crystal 2, e.g. '4 -> 6' for quartz -> stishovite.
Both crystals must be extended solids (bond network at least 2-D under cleavage_plane's first-shell bond rule), so
fullerene crystals are not carbon polymorphs here. Every number follows from the tables as printed.

The independent checker (checkers/polymorph.py) was written from the spec alone.
"""
import collections
import itertools
import math
import re
from fractions import Fraction

import numpy as np

from . import kit
from .cell import GeneralCell, general_table, read_cif
from .cleavage import bonds
from .epitaxy import composition, has_hydrogen
from .extinction import parse_table
from .polyhedra import BAND, FACTOR, SHELL_TOL, environment, first_distance, neighbours, shown_cell

VERSION = '0.1.0'
MAX_ATOMS = 600
MIN_DENSITY_CONTRAST = 0.01          # spec 5.5
ANIONS = ('N', 'O', 'F', 'S', 'Cl', 'Se', 'Br', 'Te', 'I')
EXCLUDED = ('9006318',)              # spec 7: 'maghemite' listed fully occupied, i.e. Fe3O4, not gamma-Fe2O3
PHASE_USES, PAIRS_PER_COMPOSITION = 3, 8   # spec 7, per ask (and centre element)
HEAD = ('Tables 1 and 2 list every atom of one conventional cell of two crystal structures of the same composition '
        '{FORMULA} (cell parameters in the first line of each table). Treat both crystals as infinite and periodic.')
ASK_TEXT = {
    'density_ratio': (' What is the ratio ρ₁/ρ₂ of the mass density of crystal 1 to that of crystal 2? '
                      'Give it to three decimals.'),
    'coordination_change': (' For each {X} atom, its coordination number is the number of {P} atoms (periodic images '
                            'included) within 1.2 times that atom\'s shortest {X}–{P} distance; in both crystals '
                            '{P} is the element nearest to every {X} atom. How does the coordination number of {X}, '
                            'averaged over all {X} atoms of the cell, change from crystal 1 to crystal 2?'),
}
LIMITS = ('理想晶胞坐标、完全占位，不含热振动与无序；密度比只依赖单位体积原子数（同成分时质量约掉）；配位数按几何的第一配位层规则'
          '（1.2 · d₁）划定，不按键价；「谁是高压相」只能由密度与配位数推断，本族不直接问。')
CN_MISREADINGS = (   # (rule, plausibility, note); spec 6.2, in this order
    ('no_periodic_images', 3, '两张表都只用晶胞内的原子数配位，漏了周期像'),
    ('reversed_tables', 2, '把表 1、表 2 读反'),
    ('no_change_assumed', 2, '以为同质多晶配位不变（按表 1）'),
    ('shortest_bonds_only', 2, '只数最短那几根键（与 d₁ 相差 ≤ 0.001 Å）'),
    ('overextended_polyhedron', 2, '把断层后面那一组也算进配位层'),
    ('no_change_to_second', 1, '以为同质多晶配位不变（按表 2）'),
)


def formula(comp):
    return ' '.join(e if n == 1 else '%s%d' % (e, n) for e, n in sorted(comp))


def space_group(path):
    text = path.read_text(encoding='utf-8', errors='replace')
    for tag in ('_space_group_IT_number', '_symmetry_Int_Tables_number'):
        m = re.search(r'^%s\s+(\d+)' % tag, text, re.M)
        if m:
            return int(m.group(1))
    return None


def rank(vectors):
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


def network_dimension(cell, rows):
    """Largest dimensionality of the bonded components (spec 5.4; bonds as cleavage_plane)."""
    bond_list, _ = bonds(cell, rows)
    adj = collections.defaultdict(list)
    for i, j, g in bond_list:
        t = tuple(int(round(x)) for x in np.array(g) - np.array(rows[j][1]))
        adj[i].append((j, t))
        adj[j].append((i, tuple(-x for x in t)))
    seen, best = {}, 0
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
        best = max(best, rank(vecs))
    return best


class Phase:
    """One table as the student reads it (header: formula and table number, no phase name)."""

    def __init__(self, root, c, k=1):
        path = root / 'docs' / c['asset']
        params, atoms = read_cif(path)
        if len(atoms) > MAX_ATOMS:
            raise ValueError('More than %d atoms' % MAX_ATOMS)
        self.hydrogen = has_hydrogen(path, atoms)
        self.comp = composition([(e, None) for e, _ in atoms])
        self.formula = formula(self.comp)
        self.text = general_table(GeneralCell(**params), atoms, '%s, crystal %d' % (self.formula, k))
        self.rows = parse_table(self.text)
        self.cell = shown_cell(params)
        self.digest = kit.sha256(path.read_bytes())
        self.sg = space_group(path)
        self.c = c
        self.n = len(self.rows)
        self.volume = abs(float(np.linalg.det(np.array(self.cell.vectors))))
        self._cn = {}

    @property
    def shortest(self):
        """Shortest interatomic distance in the crystal (periodic images included)."""
        if not hasattr(self, '_shortest'):
            self._shortest = float(bonds(self.cell, self.rows)[1].min())
        return self._shortest

    @property
    def number_density(self):
        return self.n / self.volume

    def coordination(self, X):
        """(partner, [per-atom (cn, shortest_only, overextended, in_cell, span)]) or a ValueError (spec 5.6); span is
        the largest distance in angstrom between the atom and its polyhedron vertices (the reasoning scale)."""
        if X in self._cn:
            if isinstance(self._cn[X], ValueError):
                raise self._cn[X]
            return self._cn[X]
        try:
            els = sorted({e for e, _ in self.rows})
            partner, per = None, []
            for i, (e, _) in enumerate(self.rows):
                if e != X:
                    continue
                d = {p: first_distance(self.cell, self.rows, i, p) for p in els}
                near = min(d.values())
                shell = [p for p in els if d[p] - near <= SHELL_TOL]
                if len(shell) != 1:
                    raise ValueError('%s atom %d has %d first-shell elements' % (X, i + 1, len(shell)))
                if partner not in (None, shell[0]):
                    raise ValueError('First-shell element of %s differs between sites' % X)
                partner = shell[0]
                env = environment(self.cell, self.rows, i, partner)
                if env['in_band']:
                    raise ValueError('%s atom %d: a %s atom lies between %.2f and %.2f d1' % (X, i + 1, partner, *BAND))
                d1 = env['d1']
                shortest = sum(1 for x in env['vertices'] if x[0] - d1 <= SHELL_TOL)
                wide = (sum(1 for x in env['around'] if x[0] <= env['next'] + SHELL_TOL)
                        if env['next'] is not None else None)
                inside = neighbours(self.cell, self.rows, i, partner, float('inf'), images=False)
                own = sum(1 for x in inside if x[0] <= FACTOR * inside[0][0]) if inside else 0
                span = kit.dmax([self.cell.cart(self.rows[i][1])] + [x[1] for x in env['vertices']])
                per.append((len(env['vertices']), shortest, wide, own, span))
            self._cn[X] = (partner, per)
        except ValueError as err:
            self._cn[X] = err
            raise
        return self._cn[X]


def centres(phase):
    els = sorted({e for e, _ in phase.rows})
    return els if len(els) == 1 else [e for e in els if e not in ANIONS]


def show_cn(m):
    return ('%.2f' % m).rstrip('0').rstrip('.')


def mean(values):
    return sum(values) / len(values)


def density(p1, p2):
    """Correct ratio and the spec 6.1 misreadings."""
    r = p1.number_density / p2.number_density
    out = [dict(rule='inverted_ratio', value=1 / r, plausibility=3, reason='比值倒置，报了 ρ₂/ρ₁。'),
           dict(rule='cell_volume_only', value=p2.volume / p1.volume, plausibility=3,
                reason='只比晶胞体积 V₂/V₁（%.3f / %.3f Å³），没看晶胞里的原子数（%d、%d）。' % (p2.volume, p1.volume, p2.n, p1.n)),
           dict(rule='atom_count_only', value=p1.n / p2.n, plausibility=2,
                reason='只比每晶胞原子数 N₁/N₂ = %d/%d。' % (p1.n, p2.n)),
           dict(rule='cell_volume_inverted', value=p1.volume / p2.volume, plausibility=2,
                reason='只比晶胞体积，而且比反了：V₁/V₂。'),
           dict(rule='nearest_distance_cubed', value=(p2.shortest / p1.shortest) ** 3, plausibility=1,
                reason='用最近原子间距的立方估体积：(d₂/d₁)³ = (%.3f/%.3f)³。' % (p2.shortest, p1.shortest))]
    ortho = lambda p: p.cell.params['a'] * p.cell.params['b'] * p.cell.params['c']
    skew = lambda p: any(abs(p.cell.params[k] - 90) > 1e-9 for k in ('alpha', 'beta', 'gamma'))
    if skew(p1) or skew(p2):
        out.append(dict(rule='orthogonal_volume', value=(p1.n / ortho(p1)) / (p2.n / ortho(p2)), plausibility=2,
                        reason='把非正交晶胞的体积当 abc，忽略了晶胞角。'))
    out.append(dict(rule='cube_of_a', value=(p1.n / p1.cell.params['a'] ** 3) / (p2.n / p2.cell.params['a'] ** 3),
                    plausibility=1, reason='用 a³ 当晶胞体积。'))
    return r, out


def check_pair(p1, p2):
    """Spec 5.1-5.4 for a pair; raises ValueError."""
    if p1.hydrogen or p2.hydrogen:
        raise ValueError('A table contains H')
    if p1.comp != p2.comp:
        raise ValueError('Different compositions')
    if p1.sg is None or p2.sg is None or p1.sg == p2.sg:
        raise ValueError('Space groups must be known and different (%s, %s)' % (p1.sg, p2.sg))
    for p in (p1, p2):
        if network_dimension(p.cell, p.rows) < 2:
            raise ValueError('Crystal %s is not an extended solid (bond network below 2-D)' % p.c['cod'])


def check_density(p1, p2):
    r, _ = density(p1, p2)
    if abs(r - 1) < MIN_DENSITY_CONTRAST:
        raise ValueError('Density ratio %.4f within 1%% of 1' % r)
    if abs(r * 1000 - math.floor(r * 1000) - 0.5) < 1e-6:
        raise ValueError('Density ratio on a rounding edge')
    return r


def check_cn(p1, p2, X):
    if X not in centres(p1):
        raise ValueError('%s is not a centre element' % X)
    P1, c1 = p1.coordination(X)
    P2, c2 = p2.coordination(X)
    if P1 != P2:
        raise ValueError('First-shell element of %s differs between the crystals' % X)
    a, b = mean([x[0] for x in c1]), mean([x[0] for x in c2])
    for m in (a, b):
        if abs(m * 100 - math.floor(m * 100) - 0.5) < 1e-9:
            raise ValueError('Mean coordination number on a rounding edge')
    if show_cn(a) == show_cn(b):
        raise ValueError('Mean coordination number of %s unchanged' % X)
    return P1, c1, c2, a, b


def build(spec, root, seed):
    p1 = Phase(root, dict(cod=spec['cod'], asset=spec['asset'], name=spec['name']), 1)
    other = spec['other']
    p2 = Phase(root, other, 2)
    if int(p1.c['cod']) >= int(p2.c['cod']):
        raise ValueError('Table 1 must be the lower COD number')
    check_pair(p1, p2)
    ask = spec['ask']
    head = HEAD.replace('{FORMULA}', p1.formula)
    inputs = [dict(name='%s-crystal-%d.txt' % (spec['id'], k), format='fractional-cell-table',
                   unit='fractional; a, b, c in angstrom', text=p.text) for k, p in ((1, p1), (2, p2))]
    hashes = {p1.c['asset']: p1.digest, p2.c['asset']: p2.digest}
    phases = dict(crystal_1=dict(cod=p1.c['cod'], name=p1.c['name'], space_group=p1.sg, atoms=p1.n, volume_A3=round(p1.volume, 6)),
                  crystal_2=dict(cod=p2.c['cod'], name=p2.c['name'], space_group=p2.sg, atoms=p2.n, volume_A3=round(p2.volume, 6)))
    if ask == 'density_ratio':
        r = check_density(p1, p2)
        _, cands = density(p1, p2)
        decimals, tol, sep = 3, '0.0005', '0.010'
        chosen, rejected, goal, achieved = kit.choose_numeric(r, cands, decimals=decimals, tolerance=tol, min_separation=sep,
                                                              seed=seed, context=spec['id'], lower=0,
                                                              target=spec.get('target_position'), distractor_separation='0.005')
        kit.require_rank(spec, goal, achieved)
        options, audit = kit.label_numeric(r, chosen, decimals=decimals, unit='dimensionless', seed=seed, context=spec['id'],
                                           correct_reason='N₁/V₁ = %d/%.3f，N₂/V₂ = %d/%.3f Å⁻³，比值 %.5f。'
                                           % (p1.n, p1.volume, p2.n, p2.volume, r))
        key = kit.validate_numeric(options, r, decimals=decimals, tolerance=tol, min_separation=sep, unit='dimensionless',
                                   distractor_separation='0.005')
        return dict(question=head + ASK_TEXT[ask], scope=spec['scope'], inputs=inputs,
                    numeric=dict(value=kit.display(r, decimals), unit='dimensionless', decimals=decimals, tolerance=tol),
                    options=options, correct_label=key, option_audit=audit, excluded_candidates=rejected,
                    rank=dict(target=goal, achieved=achieved),
                    checks=dict(ask=ask, density_ratio=round(r, 8), **phases, limits=LIMITS),
                    scales=dict(input_nm=max(p1.cell.longest, p2.cell.longest) / 10,
                                reasoning_nm=max(p1.cell.longest, p2.cell.longest) / 10,
                                reasoning_definition='两张晶胞中较长的边（数原子、算体积的尺度）'),
                    input_hashes=hashes)
    if ask != 'coordination_change':
        raise ValueError('Unknown ask %r' % ask)
    X = spec['centre']
    P, c1, c2, a, b = check_cn(p1, p2, X)
    right = '%s → %s' % (show_cn(a), show_cn(b))
    alt = {}
    if all(x[3] for x in c1) and all(x[3] for x in c2):
        alt['no_periodic_images'] = (mean([x[3] for x in c1]), mean([x[3] for x in c2]))
    alt['reversed_tables'] = (b, a)
    alt['no_change_assumed'] = (a, a)
    alt['shortest_bonds_only'] = (mean([x[1] for x in c1]), mean([x[1] for x in c2]))
    if all(x[2] is not None for x in c1 + c2):
        alt['overextended_polyhedron'] = (mean([x[2] for x in c1]), mean([x[2] for x in c2]))
    alt['no_change_to_second'] = (b, b)
    others, used = [], {right}
    for rule, plaus, note in CN_MISREADINGS:
        if rule not in alt or len(others) == 3:
            continue
        text = '%s → %s' % (show_cn(alt[rule][0]), show_cn(alt[rule][1]))
        if text in used:
            continue
        used.add(text)
        others.append((rule, text, '%s，得 %s。' % (note, text), plaus))
    if len(others) < 3:
        raise ValueError('Fewer than three distinct wrong options')
    order = kit.place(('correct', right, '表 1 各 %s 原子的 %s 配位数 %s，表 2 %s；平均 %s。'
                       % (X, P, [x[0] for x in c1], [x[0] for x in c2], right), 3),
                      others, spec.get('target_position'), seed, spec['id'], key=lambda p: p[1])
    options = [dict(label=l, value=p[1]) for l, p in zip(kit.LABELS, order)]
    key = kit.validate_verdicts(options, [p[0] == 'correct' for p in order])
    audit = [dict(label=l, value=p[1], rule=p[0], reason=p[2], is_correct=p[0] == 'correct')
             for l, p in zip(kit.LABELS, order)]
    question = head + ASK_TEXT[ask].replace('{X}', X).replace('{P}', P)
    return dict(question=question, scope=spec['scope'], inputs=inputs, numeric=None, options=options, correct_label=key,
                option_audit=audit, excluded_candidates=[], rank=None,
                checks=dict(ask=ask, centre=X, partner=P, cn_1=[x[0] for x in c1], cn_2=[x[0] for x in c2],
                            mean_1=round(a, 6), mean_2=round(b, 6), **phases, limits=LIMITS),
                scales=dict(input_nm=max(p1.cell.longest, p2.cell.longest) / 10,
                            reasoning_nm=max(x[4] for x in c1 + c2) / 10,
                            reasoning_definition='两相全部 %s 原子与其第一配位层顶点的最大间距' % X),
                input_hashes=hashes)


# ------------------------------------------------------------------ enumeration support
_PLAN = {}


def plan(root, crystals):
    """{cod1: [(other crystal, ask, centre or None)]} per spec 7: one representative per (composition, space group),
    pairs passing spec 5, at most PHASE_USES appearances per phase and PAIRS_PER_COMPOSITION pairs per composition and
    ask, pairs taken in (cod1, cod2) order. Cached per root."""
    if root in _PLAN:
        return _PLAN[root]
    reps = collections.OrderedDict()
    for c in sorted(crystals, key=lambda c: int(c['cod'])):
        if c.get('source_kind') == 'xyz_cell' or c['cod'] in EXCLUDED:
            continue
        if len(read_cif(root / 'docs' / c['asset'])[1]) > MAX_ATOMS:
            continue
        p = Phase(root, c)
        if p.hydrogen:
            continue
        reps.setdefault((p.comp, p.sg), (c, p))
    by_comp = collections.defaultdict(list)
    for (comp, sg), cp in reps.items():
        by_comp[comp].append(cp)
    extended = {}
    out = collections.defaultdict(list)
    for comp, members in by_comp.items():
        if len(members) < 2:
            continue
        uses = collections.Counter()
        count = collections.Counter()
        for (c1, a), (c2, b) in itertools.combinations(members, 2):      # members are in COD order
            for c, p in ((c1, a), (c2, b)):
                if c['cod'] not in extended:
                    extended[c['cod']] = network_dimension(p.cell, p.rows) >= 2
            if not (extended[c1['cod']] and extended[c2['cod']]) or a.sg is None or b.sg is None:
                continue
            asks = []
            try:
                check_density(a, b)
                asks.append(('density_ratio', None))
            except ValueError:
                pass
            for X in centres(a):
                try:
                    check_cn(a, b, X)
                    asks.append(('coordination_change', X))
                except ValueError:
                    pass
            for ask, X in asks:
                k = (ask, X)
                if count[k] >= PAIRS_PER_COMPOSITION or uses[(k, c1['cod'])] >= PHASE_USES \
                        or uses[(k, c2['cod'])] >= PHASE_USES:
                    continue
                count[k] += 1
                uses[(k, c1['cod'])] += 1
                uses[(k, c2['cod'])] += 1
                out[c1['cod']].append((dict(cod=c2['cod'], asset=c2['asset'], name=c2['name']), ask, X))
    _PLAN[root] = dict(out)
    return _PLAN[root]
