"""Independent checker for the cleavage_plane family (spec templates/family-specs/cleavage_plane.md).

Method differs from a sort-and-midpoint sweep: every bond contributes its u-interval; the crossing count of
every inter-layer gap is the sum over bonds of the integers m inside (lo - t, hi - t), counted explicitly per
gap. Distances use the metric tensor; the image range is derived from reach = R * sqrt((G^-1)_ii); the cut area
is V / d_hkl with V = sqrt(det G) and d from G^-1.
"""
import itertools
import math
import re

import numpy as np

from .common import need, verify_hashes, LABELS
from . import cells

TEMPLATE = re.compile(
    r'The table lists every atom of one conventional cell \(cell parameters in the first line of the table\)'
    r' of (?P<name>.+)\. Treat the crystal as infinite and periodic\. Use the broken-bond model of cleavage\.'
    r' The shortest distance of an atom is its distance to the nearest other atom; the first-shell elements of an atom'
    r' are the elements whose nearest atom lies within 0\.001 Å of its shortest distance\.'
    r' Two atoms are bonded if, for at least one of them, the other atom\'s element is one of its first-shell elements'
    r' and their distance is at most 1\.2 times its shortest distance\. For a family of planes \(h k l\),'
    r' with Miller indices of this conventional cell, a cut is one plane of the family that passes through no atom;'
    r' its cost is the number of bonds it crosses per unit area, and the family\'s cost is the cost of its cheapest cut\.'
    r' Which plane family in the options is predicted to cleave most easily, that is, has the lowest cost\?')
TABLE_HEAD = re.compile(r'(?P<name>.+); cell a = \d+\.\d{5} b = \d+\.\d{5} c = \d+\.\d{5} angstrom,'
                        r' alpha = \d+\.\d{3} beta = \d+\.\d{3} gamma = \d+\.\d{3} degree;'
                        r' (?P<n>\d+) atoms; element x y z \(fractional\)')
OPTION = re.compile(r'\((-?\d+) (-?\d+) (-?\d+)\)')
SELF, SHELL_TOL, FACTOR, LAYER_TOL, MARGIN, MAX_ATOMS = 1e-6, 0.001, 1.2, 1e-6, 0.85, 80


def _images(Ginv, base, radius):
    """Integer t whose base + t can lie within the G-ball of this radius (range from the ball's extent)."""
    reach = [radius * math.sqrt(Ginv[i, i]) + 1e-9 for i in range(3)]
    ranges = [range(math.floor(-reach[i] - base[i]), math.ceil(reach[i] - base[i]) + 1) for i in range(3)]
    return itertools.product(*ranges)


def _neighbours(G, Ginv, rows, i, radius):
    """[(j, t, distance)] for every atom j and lattice image with SELF < distance <= radius, seen from atom i."""
    out = []
    for j, (_, fj) in enumerate(rows):
        base = np.array(fj) - np.array(rows[i][1])
        for t in _images(Ginv, base, radius):
            u = base + np.array(t)
            d = math.sqrt(float(u @ G @ u))
            if SELF < d <= radius:
                out.append((j, t, d))
    return out


def _shortest(G, Ginv, rows, i):
    """Shortest distance of atom i; the search radius is an upper bound from actual image distances."""
    bound = math.inf
    for j, (_, fj) in enumerate(rows):
        base = np.array(fj) - np.array(rows[i][1])
        if j == i:
            cands = [math.sqrt(G[k, k]) for k in range(3)]       # one lattice translation
        else:
            u = base - np.round(base)
            cands = [math.sqrt(float(u @ G @ u))]
        bound = min([bound] + [c for c in cands if c > SELF])
    near = _neighbours(G, Ginv, rows, i, bound + 1e-9)
    need(near, 'No neighbour found')
    return min(d for _, _, d in near), near


def _bonds(G, Ginv, rows):
    shorts, firsts = [], []
    for i in range(len(rows)):
        s, near = _shortest(G, Ginv, rows, i)
        shorts.append(s)
        firsts.append({rows[j][0] for j, _, d in near if d <= s + SHELL_TOL})
    rmax = FACTOR * max(shorts) + 1e-9
    seen, bonds = set(), []
    for i in range(len(rows)):
        for j, t, d in _neighbours(G, Ginv, rows, i, rmax):
            ok = ((rows[j][0] in firsts[i] and d <= FACTOR * shorts[i])
                  or (rows[i][0] in firsts[j] and d <= FACTOR * shorts[j]))
            if not ok:
                continue
            if (j, i, tuple(-x for x in t)) in seen:      # the same periodic bond seen from the other end
                continue
            seen.add((i, j, t))
            bonds.append((i, j, t))
    return bonds, shorts


def _cost(Ginv, rows, bonds, hkl, vol):
    h = np.array(hkl, dtype=float)
    u = [float(h @ np.array(f)) for _, f in rows]
    layers = sorted(x % 1.0 for x in u)
    merged = [layers[0]]
    for x in layers[1:]:
        if x - merged[-1] > LAYER_TOL:
            merged.append(x)
    if len(merged) > 1 and merged[0] + 1.0 - merged[-1] <= LAYER_TOL:   # first and last are one layer mod 1
        merged.pop()
    gaps = [(merged[k], merged[k + 1]) for k in range(len(merged) - 1)] + [(merged[-1], merged[0] + 1.0)]
    spans = []
    for i, j, t in bonds:
        a, b = u[i], u[j] + float(h @ np.array(t))
        spans.append((min(a, b), max(a, b)))
    best = math.inf
    for lo_g, hi_g in gaps:
        tcut = 0.5 * (lo_g + hi_g)
        n = sum(max(0, math.ceil(hi - tcut) - math.floor(lo - tcut) - 1) for lo, hi in spans)
        best = min(best, n)
    d = 1 / math.sqrt(float(h @ Ginv @ h))
    return best / (vol / d), best


POLAR_SHELL, POLAR_COORD, PLANE_RANGE = 1.15, 4, 2


def _plane_families():
    """Spec section 7/8 plane set: |h|,|k|,|l| <= PLANE_RANGE, gcd 1, one of each +/- pair."""
    rng = range(-PLANE_RANGE, PLANE_RANGE + 1)
    return sorted({_canon(h) for h in itertools.product(rng, rng, rng)
                   if any(h) and math.gcd(math.gcd(abs(h[0]), abs(h[1])), abs(h[2])) == 1})


def _excluded_class(G, Ginv, rows, bonds, vol):
    """Name of the excluded crystal class (spec section 8) or None."""
    elements = {e for e, _ in rows}
    near = []
    for i in range(len(rows)):
        s, nb = _shortest(G, Ginv, rows, i)
        near.append([rows[j][0] for j, _, d in nb if d <= POLAR_SHELL * s])
        if len(elements) == 1 and sum(1 for j, _, d in nb if abs(d - s) <= 1e-6 + 1e-4 * s) != 8:
            return None
    if len(elements) == 1:
        return 'bcc metal (one element, exactly eight atoms at the shortest distance)'
    if len(elements) != 2 or any(len(n) != POLAR_COORD or any(e == rows[i][0] for e in n) for i, n in enumerate(near)):
        return None
    for hkl in _plane_families():
        if _cost(Ginv, rows, bonds, hkl, vol)[1] == 0:
            return None                                   # a bond-free cut exists: layered, not a 3D network
    return 'zinc-blende / wurtzite-type polar tetrahedral crystal (four unlike nearest neighbours, 3D network)'


def _canon(hkl):
    for x in hkl:
        if x:
            return tuple(hkl) if x > 0 else tuple(-v for v in hkl)
    return tuple(hkl)


def cleavage_plane(packet, key):
    q = packet['question'].strip()
    m = TEMPLATE.fullmatch(q)
    need(m is not None, 'Question does not match the cleavage_plane template (spec section 2)')
    name = m.group('name')
    tables = [i for i in packet['inputs'] if i['format'] == 'fractional-cell-table']
    need(len(packet['inputs']) == 1 and len(tables) == 1, 'Need exactly one fractional-cell-table input')
    text = tables[0]['text']
    head = TABLE_HEAD.fullmatch(text.splitlines()[0].strip())
    need(head is not None, 'Table header does not follow the six-parameter format (spec section 3)')
    need(head.group('name') == name, 'Structure name differs between question and table')
    params, rows = cells.parse_table(text)
    need(params is not None, 'Table lacks the six-parameter cell header')
    need(len(rows) == int(head.group('n')), 'Header atom count differs from the table rows')
    need(all(len(f) == 3 and all(0 <= x < 1 for x in f) for _, f in rows), 'Fractional coordinates outside [0,1)')
    need(len(rows) <= MAX_ATOMS, 'More than %d atoms' % MAX_ATOMS)
    need(all(e != 'H' for e, _ in rows), 'Hydrogen in the table')
    paths = verify_hashes(key)
    need(len(paths) == 1, 'Answer key must name exactly one source CIF')
    [path] = paths.values()
    need(path.suffix == '.cif', 'Source asset is not a CIF')
    cif_atoms = cells.same_cell(params, rows, path)

    need([o['label'] for o in packet['options']] == LABELS, 'Options must be A, B, C, D')
    opts = []
    for o in packet['options']:
        mo = OPTION.fullmatch(o['value'])
        need(mo is not None, 'Option %s is not "(h k l)"' % o['label'])
        hkl = tuple(int(x) for x in mo.groups())
        need(any(hkl) and all(abs(x) <= 2 for x in hkl) and math.gcd(math.gcd(abs(hkl[0]), abs(hkl[1])), abs(hkl[2])) == 1,
             'Option %s violates |index| <= 2 / gcd 1' % o['value'])
        opts.append(hkl)
    need(len({_canon(h) for h in opts}) == 4, 'Options are not distinct as +-(h k l)')

    G = cells.metric(params)
    Ginv = np.linalg.inv(G)
    vol = math.sqrt(float(np.linalg.det(G)))
    bonds, shorts = _bonds(G, Ginv, rows)
    need(bonds, 'No bonds found')
    cls = _excluded_class(G, Ginv, rows, bonds, vol)
    need(cls is None, 'Excluded crystal class (spec section 8): ' + str(cls))
    costs, counts = {}, {}
    for o, hkl in zip(packet['options'], opts):
        costs[o['value']], counts[o['value']] = _cost(Ginv, rows, bonds, hkl, vol)
    label = min(packet['options'], key=lambda o: costs[o['value']])['label']
    value = next(o['value'] for o in packet['options'] if o['label'] == label)
    ans = costs[value]
    others = [costs[o['value']] for o in packet['options'] if o['label'] != label]
    need(all(ans < c and ans <= MARGIN * c + 1e-12 for c in others),
         'Margin violated: answer cost %.6f must be <= 0.85 x every other cost %s' % (ans, ['%.6f' % c for c in others]))
    need(key['correct_label'] == label, 'Key label %s != recomputed label %s' % (key['correct_label'], label))
    need(key.get('numeric_answer') is None, 'Numeric key must be None for a choice question')
    return dict(label=label, recomputed=value,
                parameters=dict(costs={k: round(v, 6) for k, v in costs.items()}, crossings_per_cell=counts,
                                bonds_per_cell=len(bonds), cell=params, cif_atoms=cif_atoms,
                                shortest_A=sorted(set(round(s, 4) for s in shorts))),
                method='metric-tensor distances; own image-range neighbour search; per-gap explicit crossing counts of '
                       'bond u-intervals; area = V/d_hkl; own CIF expansion')


CHECKERS = {'cleavage_plane': cleavage_plane}
