"""Cleavage plane by the broken-bond count (spec: templates/family-specs/cleavage_plane.md, F6).

cleavage_plane (inference): among four crystal planes (hkl) of one crystal, the one predicted to cleave most easily
under the broken-bond model -- the plane position cutting the fewest bonds per unit area. Bonds are a geometric rule
(atom i bonded to j when j's element is in i's first coordination shell and their distance is at most 1.2 x i's shortest
distance to any atom, or the same with i and j exchanged), stated in the question. The model is the textbook first approximation (Gilman 1960; the broken-bond rule for surface energies,
Galanakis et al. 2002); it reproduces halite {100}, fluorite {111}, diamond / silicon {111} and the basal plane of
layered crystals, and it ignores polarity, which is why zinc-blende crystals (which cleave on {110}) come out {111}.
"""
import itertools
import math
import re
from functools import reduce

import numpy as np

from . import kit
from .polyhedra import image_range, load

VERSION = '0.1.0'
BOND_FACTOR = 1.2
SHELL_TOL = 1e-3             # angstrom (as polyhedron_angle)
MAX_ATOMS = 80
INDEX = 2                    # |h|, |k|, |l| <= INDEX
MARGIN = 0.85                # best density at most 0.85 x the next option's
MIN_MISREAD = 1               # wrong options that some registered misreading picks (2 left 25 questions; see spec 6)
GAP_TOL = 1e-6               # fractional u: atoms closer than this along the normal sit on one level
LIMITS = ('断键模型：只数几何上的键（≤ 1.2 × 两端原子各自最近距离之一），不计键强、极性与表面重构；'
          '闪锌矿、纤锌矿类极性晶体与 bcc 金属整类排除（excluded_class）。理想晶胞坐标。')


def planes():
    """Every (h k l) with |h|, |k|, |l| <= INDEX, gcd 1, one of each +/- pair (first non-zero index positive)."""
    out = []
    for hkl in itertools.product(range(-INDEX, INDEX + 1), repeat=3):
        if hkl == (0, 0, 0) or reduce(math.gcd, (abs(x) for x in hkl)) != 1:
            continue
        if next(x for x in hkl if x) > 0:
            out.append(hkl)
    return sorted(out, key=lambda h: (sum(abs(x) for x in h), [-x for x in h]))


def bonds(cell, rows):
    """[(i, j, fractional position of j's image)] for every bond from atom i of the cell (both directions listed)."""
    frac = np.array([f for _, f in rows], dtype=float)
    lattice = np.array(cell.vectors)
    span = max(np.linalg.norm(v) for v in cell.vectors)
    shifts = np.array(list(itertools.product(*image_range(cell, span))), dtype=float)
    images = (frac[None, :, :] + shifts[:, None, :]).reshape(-1, 3)          # every atom in every nearby cell
    owner = np.tile(np.arange(len(rows)), len(shifts))
    cart = images @ lattice
    shortest = np.zeros(len(rows))
    dists = []
    for i, f in enumerate(frac):
        d = np.linalg.norm(cart - f @ lattice, axis=1)
        d[d < 1e-6] = np.inf
        shortest[i] = d.min()
        dists.append(d)
    # First-shell species of each atom: the elements whose nearest atom lies within SHELL_TOL of the atom's shortest
    # distance (polyhedron_angle's first-coordination-shell rule). Without it fluorite's F-F contacts (2.73 A, within
    # 1.2 x the 2.37 A Ca-F) counted as bonds and the model gave {110} instead of {111}.
    elements = np.array([e for e, _ in rows])
    image_el = elements[owner]
    shell = []
    for i in range(len(rows)):
        d = dists[i]
        shell.append({e for e in set(elements) if d[image_el == e].min() - shortest[i] <= SHELL_TOL})
    out = []
    for i in range(len(rows)):
        d = dists[i]
        mine = np.array([e in shell[i] for e in image_el]) & (d <= BOND_FACTOR * shortest[i] + 1e-9)
        theirs = np.array([elements[i] in shell[o] for o in owner]) & (d <= BOND_FACTOR * shortest[owner] + 1e-9)
        keep = (mine | theirs) & np.isfinite(d)
        for k in np.nonzero(keep)[0]:
            out.append((i, int(owner[k]), images[k]))
    return out, shortest


def density(cell, rows, bond_list, hkl, periodic=True):
    """(bonds cut per square angstrom at the best plane position, position u, cut count, area per cell)."""
    h = np.array(hkl, dtype=float)
    u = np.array([f for _, f in rows], dtype=float) @ h
    pairs = []
    for i, j, g in bond_list:
        if not periodic and np.any(np.abs(g - np.array(rows[j][1])) > 1e-9):
            continue                                                       # the no_periodic_images misreading
        a, b = u[i], float(g @ h)
        if b > a:
            pairs.append((a, b))
    levels = np.sort(np.unique(np.round(u % 1.0, 9)))
    levels = np.append(levels, levels[0] + 1)
    best = None
    for lo, hi in zip(levels[:-1], levels[1:]):
        if hi - lo < GAP_TOL:
            continue
        t = (lo + hi) / 2
        cut = sum(math.floor(b - t) - math.floor(a - t) for a, b in pairs)
        if best is None or cut < best[1]:
            best = (t % 1.0, cut)
    area = abs(np.linalg.det(np.array(cell.vectors))) / cell.d(hkl)
    return best[1] / area, best[0], best[1], area


QUESTION = ('The table lists every atom of one conventional cell (cell parameters in the first line of the table) of %s. '
            'Treat the crystal as infinite and periodic. Use the broken-bond model of cleavage. The shortest distance of an '
            'atom is its distance to the nearest other atom; the first-shell elements of an atom are the elements whose '
            'nearest atom lies within 0.001 Å of its shortest distance. Two atoms are bonded if, for at least one of '
            'them, the other atom\'s element is one of its first-shell elements and their distance is at most 1.2 times its '
            'shortest distance. For a family of planes (h k l), with Miller indices of this conventional cell, a cut is one '
            'plane of the family that passes through no atom; its cost is the number of bonds it crosses per unit area, and '
            'the family\'s cost is the cost of its cheapest cut. Which plane family in the options is predicted to cleave '
            'most easily, that is, has the lowest cost?')
MISREADINGS = (  # (rule, plausibility, note, score key, the misreading picks the maximum)
    ('largest_d_spacing', 3, '取面间距 d 最大的那组面', 'd', True),
    ('count_not_per_area', 3, '只比每个晶胞切断的键数、没除以面积', 'count', False),
    ('no_periodic_images', 2, '只数两端都在表内晶胞的键', 'no_images', False),
    ('densest_atomic_layer', 2, '取单层原子面密度最大的那组面', 'layer', True),
)


def show(hkl):
    return '(%d %d %d)' % tuple(hkl)


def has_hydrogen(path, atoms):
    """H in the atom sites or in _chemical_formula_sum (many organic CIFs omit the H positions)."""
    if any(e == 'H' for e, _ in atoms):
        return True
    m = re.search(r'^_chemical_formula_sum\s+(.+)$', path.read_text(encoding='utf-8'), re.M)
    return bool(m and re.search(r"(^|[\s'\"])H\d*([\s'\"]|$)", m.group(1)))


def excluded_class(cell, rows):
    """Crystal classes whose real cleavage the broken-bond model gets wrong, excluded whole (user, 2026-11-12):
    'tetrahedral_binary' -- a two-element compound in which every atom's first shell is four atoms of the other element
    (zinc blende, wurtzite: ZnS, GaN, InP, ZnO, CdSe, c-BN; polar, real cleavage {110} / m-plane);
    'bcc_metal' -- a one-element crystal whose first shell is eight atoms (body-centred cubic; real cleavage {100}).
    Returns the class name or None. Diamond and silicon (one element, four neighbours) are not polar and stay."""
    from .polyhedra import first_distance, neighbours
    elements = sorted({e for e, _ in rows})
    if len(elements) == 1:
        # Count the nearest shell itself: bcc's second shell sits at 1.155 x d1, inside polyhedron_angle's ambiguous band.
        d1 = first_distance(cell, rows, 0, elements[0])
        nearest = [d for d, _, _ in neighbours(cell, rows, 0, elements[0], d1 + SHELL_TOL)]
        return 'bcc_metal' if len(nearest) == 8 else None
    if len(elements) == 2:
        for i, (e, _) in enumerate(rows):
            other = elements[1] if e == elements[0] else elements[0]
            d1 = first_distance(cell, rows, i, other)
            if min(first_distance(cell, rows, i, x) for x in elements) < d1 - SHELL_TOL:
                return None
            if len(neighbours(cell, rows, i, other, d1 * 1.15)) != 4:
                return None
        # A layered tetrahedral binary (anti-PbO FeSe) cleaves at its van der Waals gap as the model says; only the
        # three-dimensional networks (zinc blende, wurtzite) are polar.
        bond_list, _ = bonds(cell, rows)
        if any(density(cell, rows, bond_list, h)[2] == 0 for h in planes()):
            return None
        return 'tetrahedral_binary'
    return None


def plane_scores(cell, rows, bond_list, hkl):
    cost, t, count, area = density(cell, rows, bond_list, hkl)
    u = np.round(np.array([f for _, f in rows], dtype=float) @ np.array(hkl, dtype=float) % 1.0, 9)
    _, per_level = np.unique(u, return_counts=True)
    return dict(hkl=tuple(hkl), cost=cost, cut=t, count=count, area=area, d=cell.d(hkl),
                no_images=density(cell, rows, bond_list, hkl, periodic=False)[0], layer=float(per_level.max()) / area)


def misreading_winners(scores):
    """{index: (rule, note, plausibility, value)} for the unique winner of each misreading among `scores`."""
    out = {}
    for rule, plaus, note, key, high in MISREADINGS:
        vals = [s[key] for s in scores]
        best = max(vals) if high else min(vals)
        hits = [i for i, v in enumerate(vals) if abs(v - best) <= 1e-9 * max(1.0, abs(best))]
        if len(hits) == 1 and hits[0] not in out:
            out[hits[0]] = (rule, note, plaus, best)
    return out


def option_sets(cell, rows, variants=3):
    """Up to `variants` option sets (four (h k l) each) with the v-th cheapest cost level as the answer."""
    bond_list, _ = bonds(cell, rows)
    scores = [plane_scores(cell, rows, bond_list, h) for h in planes()]
    levels = {}
    for s in scores:
        key = (round(s['cost'], 9), round(s['d'], 6))
        if key not in levels or sum(map(abs, s['hkl'])) < sum(map(abs, levels[key]['hkl'])):
            levels[key] = s
    ranked = sorted(levels.values(), key=lambda s: (s['cost'], sum(map(abs, s['hkl'])), s['hkl']))
    out = []
    for v, answer in enumerate(ranked[:variants]):
        pool = [s for s in ranked if s is not answer and s['cost'] * MARGIN >= answer['cost'] + 1e-12]
        if len(pool) < 3:
            continue
        chosen = [answer]
        for rule, plaus, note, key, high in MISREADINGS:
            # A plane this misreading prefers to the answer (scan 2026-11-11: picking the misreading's overall winner
            # mostly returned the answer itself, since low-index planes also have the largest d and fewest cuts per cell).
            better = [s for s in pool if s not in chosen and (s[key] > answer[key] + 1e-9 if high else s[key] < answer[key] - 1e-9)]
            if better and len(chosen) < 4:
                chosen.append(max(better, key=lambda s: (s[key], -sum(map(abs, s['hkl'])))) if high
                              else min(better, key=lambda s: (s[key], sum(map(abs, s['hkl'])))))
        for s in pool:
            if len(chosen) == 4:
                break
            if s not in chosen:
                chosen.append(s)
        out.append((v, [list(s['hkl']) for s in chosen]))
    return out


def build(spec, root, seed):
    cell, rows, text, digest = load(spec, root)
    if len(rows) > MAX_ATOMS:
        raise ValueError('Cell holds more than %d atoms' % MAX_ATOMS)
    kind = excluded_class(cell, rows)
    if kind:
        raise ValueError('Excluded crystal class %s: the broken-bond model misses its real cleavage' % kind)
    opts = [tuple(h) for h in spec['candidates']]
    if len(opts) != 4 or len(set(opts)) != 4:
        raise ValueError('Exactly four distinct planes required')
    bond_list, _ = bonds(cell, rows)
    scores = [plane_scores(cell, rows, bond_list, h) for h in opts]
    order_cost = sorted(range(4), key=lambda i: scores[i]['cost'])
    best, runner = order_cost[0], order_cost[1]
    if scores[best]['cost'] > MARGIN * scores[runner]['cost'] + 1e-12:
        raise ValueError('Answer does not lead the next option by %d%%' % round(100 * (1 - MARGIN)))
    wins = misreading_winners(scores)
    if sum(1 for i in wins if i != best) < MIN_MISREAD:
        raise ValueError('Fewer than %d wrong options are picked by a registered misreading' % MIN_MISREAD)
    others = []
    for i in range(4):
        if i == best:
            continue
        if i in wins:
            rule, note, plaus, val = wins[i]
            others.append((rule, show(opts[i]), '%s时它排第一（%.4g）。' % (note, val), plaus))
        else:
            others.append(('runner_up' if i == runner else 'higher_cost', show(opts[i]),
                           '代价 %.4f 键/Å²，比答案高。' % scores[i]['cost'], 2 if i == runner else 1))
    order = kit.place(('correct', show(opts[best]), '最省的切口每 Å² 切断 %.4f 根键（每晶胞 %d 根 / %.3f Å²），最低。'
                       % (scores[best]['cost'], scores[best]['count'], scores[best]['area']), 3),
                      others, spec.get('target_position'), seed, spec['id'], key=lambda p: p[0])
    options = [dict(label=l, value=p[1]) for l, p in zip(kit.LABELS, order)]
    key = kit.validate_verdicts(options, [p[0] == 'correct' for p in order])
    audit = [dict(label=l, value=p[1], rule=p[0], reason=p[2], is_correct=p[0] == 'correct') for l, p in zip(kit.LABELS, order)]
    return dict(
        question=QUESTION % spec['name'], scope=spec['scope'],
        inputs=[dict(name=spec['id'] + '-cell.txt', format='fractional-cell-table', unit='fractional; a, b, c in angstrom',
                     text=text)],
        numeric=None, options=options, correct_label=key, option_audit=audit, excluded_candidates=[], rank=None,
        checks=dict(bonds_per_cell=len(bond_list) // 2,
                    options=[dict(plane=show(s['hkl']), cost=round(s['cost'], 6), cut_u=round(s['cut'], 6), cut_bonds=s['count'],
                                  area_A2=round(s['area'], 4), d_A=round(s['d'], 5), no_images=round(s['no_images'], 6),
                                  layer_density=round(s['layer'], 6)) for s in scores],
                    cell=cell.params, limits=LIMITS),
        scales=dict(input_nm=cell.longest / 10, reasoning_nm=scores[best]['d'] / 10, reasoning_definition='答案晶面的面间距 d'),
        input_hashes={spec['asset']: digest})
