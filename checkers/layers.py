"""Independent checker for the layer_gap family (spec templates/family-specs/layer_gap.md).

The bond rule is the F6 rule; the bond search is reused from the F6 checker (checker side). Everything else is
recomputed here: layer positions u = h.f from the table, bond-free gaps by explicit integer-crossing counts of the
bond u-intervals, d_hkl from the inverse metric tensor, and the section 5 guarantees (stacking family unique and
largest-d among the bond-free families, equal gaps, equal layers, rounding-edge margin, option separations).
"""
import itertools
import math
import re
from decimal import Decimal

import numpy as np

from .common import need, verify_hashes, judge_numeric, LABELS
from . import cells
from .cleavage import _bonds, TABLE_HEAD

ASKS = {
    'gap': 'What is the width of the van der Waals gap, that is, the distance between the outermost atomic planes of two adjacent layers?',
    'layer_thickness': 'What is the thickness of one layer, that is, the distance between its two outermost atomic planes?',
    'interlayer_spacing': 'What is the interlayer spacing, that is, the repeat distance from one layer to the next?',
}
TEMPLATE = re.compile(
    r'The table lists every atom of one conventional cell \(cell parameters in the first line of the table\)'
    r' of (?P<name>.+)\. Treat the crystal as infinite and periodic\.'
    r' The shortest distance of an atom is its distance to the nearest other atom; the first-shell elements of an atom'
    r' are the elements whose nearest atom lies within 0\.001 Å of its shortest distance\.'
    r' Two atoms are bonded if, for at least one of them, the other atom\'s element is one of its first-shell elements'
    r' and their distance is at most 1\.2 times its shortest distance\.'
    r' The crystal is layered along the \((?P<h>-?\d+) (?P<k>-?\d+) (?P<l>-?\d+)\) planes'
    r' \(Miller indices of this conventional cell\): a plane of this family can lie between two layers without crossing any'
    r' bond, and a layer is the slab of atoms between two such bond-free gaps\. Measure along the normal to these planes\.'
    r' (?P<ask>' + '|'.join(re.escape(s) for s in ASKS.values()) + r') Distances are rounded to 0\.01 Å\.')
LAYER_TOL, MAX_ATOMS, RANGE = 1e-6, 120, 2
D_TIE, WIDTH_TOL, EDGE = 1e-4, 0.01, 1e-6
FAR, APART = 0.10, 0.05
MIN_THICKNESS = 0.5


def _canon(hkl):
    for x in hkl:
        if x:
            return tuple(hkl) if x > 0 else tuple(-v for v in hkl)
    return tuple(hkl)


def _structure(Ginv, rows, bonds, hkl):
    """Layer positions, the bond-free gaps and the layers of the family (n = 0 if no bond-free gap)."""
    h = np.array(hkl, dtype=float)
    u = [float(h @ np.array(f)) for _, f in rows]
    pos = sorted(x % 1.0 for x in u)
    merged = [pos[0]]
    for x in pos[1:]:
        if x - merged[-1] > LAYER_TOL:
            merged.append(x)
    if len(merged) > 1 and merged[0] + 1.0 - merged[-1] <= LAYER_TOL:
        merged.pop()
    m = len(merged)
    spans = []
    for i, j, t in bonds:
        a, b = u[i], u[j] + float(h @ np.array(t))
        spans.append((min(a, b), max(a, b)))
    free = []                                   # indices k: gap between merged[k] and merged[(k+1) % m]
    for k in range(m):
        lo = merged[k]
        hi = merged[k + 1] if k + 1 < m else merged[0] + 1.0
        tcut = 0.5 * (lo + hi)
        crossed = sum(max(0, math.ceil(b - tcut) - math.floor(a - tcut) - 1) for a, b in spans)
        if crossed == 0:
            free.append(k)
    d = 1 / math.sqrt(float(h @ Ginv @ h))
    if not free:
        return dict(d=d, free=[], n=0)
    gaps = [((merged[k + 1] if k + 1 < m else merged[0] + 1.0) - merged[k]) * d for k in free]
    layers = []
    for a, b in zip(free, free[1:] + [free[0]]):
        start, end = (a + 1) % m, b
        if start == end:
            layers.append(0.0)
        else:
            layers.append(((merged[end] - merged[start]) % 1.0) * d)
    return dict(d=d, free=free, n=len(free), gaps=gaps, layers=layers, positions=m)


def _extended_network(G, Ginv, rows):
    """Spec section 5: walk the section 4.1 bonds from the first atom, tracking the periodic image n; True if some
    reached image has max|n_i| >= 2. Own bond search on the table (independent of cleavage._bonds)."""
    N = len(rows)
    F = np.array([f for _, f in rows], dtype=float)
    reach = [int(math.ceil(1.0 * math.sqrt(Ginv[i, i]) * 8)) + 1 for i in range(3)]   # generous: 8 A radius
    shifts = np.array(list(itertools.product(*[range(-r, r + 1) for r in reach])), dtype=float)
    near = []                                    # per atom: (j, t, d) with d > 1e-6
    for i in range(N):
        out = []
        for j in range(N):
            v = (F[j] - F[i])[None, :] + shifts
            d = np.sqrt(np.einsum('ni,ij,nj->n', v, G, v))
            for k in np.nonzero((d > 1e-6) & (d < 8.0))[0]:
                out.append((j, tuple(int(x) for x in shifts[k]), float(d[k])))
        near.append(out)
    short = [min(d for _, _, d in near[i]) for i in range(N)]
    first = [{rows[j][0] for j, _, d in near[i] if d <= short[i] + 0.001} for i in range(N)]
    adj = [[] for _ in range(N)]                 # adj[i]: (j, t) meaning bond from atom i (cell 0) to atom j in cell t
    for i in range(N):
        for j, t, d in near[i]:
            if ((rows[j][0] in first[i] and d <= 1.2 * short[i]) or (rows[i][0] in first[j] and d <= 1.2 * short[j])):
                adj[i].append((j, t))
    seen, stack = {(0, (0, 0, 0))}, [(0, (0, 0, 0))]
    while stack:
        i, n = stack.pop()
        for j, t in adj[i]:
            m = (j, (n[0] + t[0], n[1] + t[1], n[2] + t[2]))
            if max(abs(x) for x in m[1]) >= 2:
                return True
            if m not in seen:
                seen.add(m)
                stack.append(m)
    return False


def layer_gap(packet, key):
    q = packet['question'].strip()
    m = TEMPLATE.fullmatch(q)
    need(m is not None, 'Question does not match the layer_gap template (spec section 2)')
    name, hkl = m.group('name'), tuple(int(m.group(x)) for x in 'hkl')
    [ask] = [a for a, s in ASKS.items() if s == m.group('ask')]
    need(any(hkl) and all(abs(x) <= RANGE for x in hkl)
         and math.gcd(math.gcd(abs(hkl[0]), abs(hkl[1])), abs(hkl[2])) == 1,
         'Stacking family (%d %d %d) violates |index| <= 2 / gcd 1' % hkl)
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

    G = cells.metric(params)
    Ginv = np.linalg.inv(G)
    bonds, shorts = _bonds(G, Ginv, rows)
    need(bonds, 'No bonds found')
    need(_extended_network(G, Ginv, rows), 'Extended-network precondition violated (spec section 5): the bond network '
         'from the first atom never reaches a periodic image with max|n_i| >= 2, so the crystal is made of discrete '
         'molecules (molecular crystal) and no layer question may be asked')

    given = _structure(Ginv, rows, bonds, hkl)
    need(given['n'] >= 1, 'The given family (%d %d %d) has no bond-free gap' % hkl)
    if ask == 'layer_thickness':                # section 5: only asked when the single-layer thickness is >= 0.5 A
        need(min(given['layers']) >= MIN_THICKNESS, 'layer_thickness precondition violated (spec section 5): '
             'single-layer thickness %.4f A is below %.1f A' % (min(given['layers']), MIN_THICKNESS))
    # section 5: the given family is the unique largest-d bond-free family
    rng = range(-RANGE, RANGE + 1)
    bond_free = {}
    for c in itertools.product(rng, repeat=3):
        if any(c) and math.gcd(math.gcd(abs(c[0]), abs(c[1])), abs(c[2])) == 1 and _canon(c) == c:
            s = _structure(Ginv, rows, bonds, c)
            if s['n'] >= 1:
                bond_free[c] = s['d']
    own = _canon(hkl)
    need(own in bond_free, 'Given family missing from the bond-free families')
    d0 = bond_free[own]
    others = {c: d for c, d in bond_free.items() if c != own}
    need(all(d < d0 for d in others.values()), 'Given family does not have the largest d among bond-free families: %s'
         % {c: round(d, 4) for c, d in others.items() if d >= d0})
    close = [c for c, d in others.items() if d0 - d < D_TIE]
    need(not close, 'Stacking family not unique: d within 1e-4 A for %s' % close)
    need(max(given['gaps']) - min(given['gaps']) < WIDTH_TOL, 'Gap widths differ by >= 0.01 A: %s' % given['gaps'])
    need(max(given['layers']) - min(given['layers']) < WIDTH_TOL,
         'Layer thicknesses differ by >= 0.01 A: %s' % given['layers'])

    n = given['n']
    value = {'gap': given['gaps'][0], 'layer_thickness': given['layers'][0], 'interlayer_spacing': d0 / n}[ask]
    edge = abs(value * 100 - (math.floor(value * 100) + 0.5)) / 100
    need(edge >= EDGE, 'Exact value %.9f lies within 1e-6 A of a rounding boundary' % value)

    need([o['label'] for o in packet['options']] == LABELS, 'Options must be A, B, C, D')
    need(key.get('numeric_answer', {}).get('unit') == 'angstrom', 'Answer unit must be angstrom')
    vals = [float(Decimal(o['value'])) for o in packet['options']]
    result = judge_numeric(packet, key, value)
    right = LABELS.index(result['label'])
    for i, v in enumerate(vals):
        if i != right:
            need(abs(v - value) > FAR, 'Option %s is within %.2f A of the exact answer' % (LABELS[i], FAR))
    need(all(abs(a - b) > APART for a, b in itertools.combinations(vals, 2)),
         'Two options are within %.2f A of each other' % APART)
    return dict(result, parameters=dict(
        hkl=list(hkl), ask=ask, layers_per_cell=n, gap_A=round(given['gaps'][0], 6),
        layer_thickness_A=round(given['layers'][0], 6), interlayer_spacing_A=round(d0 / n, 6), d_hkl_A=round(d0, 6),
        layer_positions=given['positions'], bond_free_families=len(bond_free), bonds_per_cell=len(bonds),
        cif_atoms=cif_atoms, cell=params),
        method='metric-tensor d_hkl; layer positions u=h.f; bond-free gaps by explicit integer-crossing counts of bond '
               'u-intervals (F6 bond search reused); uniqueness over all |index|<=2 families')


CHECKERS = {'layer_gap': layer_gap}
