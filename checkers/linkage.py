"""Independent checker for `polyhedral_linkage` (spec: templates/family-specs/polyhedral_linkage.md).
No generation code is imported; every parameter is read from the question text and the table.

Method: metric-tensor distances on fractional difference vectors (vectorised with numpy). Every X polyhedron is
a set of vertices identified by (P atom row, integer translation) in the frame of the table cell. The polyhedron
of atom j shifted by the integer vector s has vertices (p, t + s); the linkage of the central atom c with (j, s) is
the number of common vertices, obtained by counting, for every pair of equal-P vertices (p, t) of c and (p, t') of
j, the shift s = t - t' (so no explicit search over neighbour images is needed).
"""
import math
import re
from collections import Counter
from itertools import product

import numpy as np

from .common import need, verify_hashes, LABELS
from . import cells

ANIONS = {'N', 'O', 'F', 'P', 'S', 'Cl', 'As', 'Se', 'Br', 'Te', 'I'}
CUTOFF, BAND, MARGIN, MAX_ATOMS = 1.2, (1.15, 1.30), 0.001, 120

_TEXT = ("The table lists every atom of one conventional cell of {NAME} (cell parameters in the first line of the "
         "table). Treat the crystal as infinite and periodic. For every {X} atom, its coordination polyhedron has as "
         "vertices all {P} atoms (periodic images included) within 1.2 times that atom's shortest {X}–{P} "
         "distance. Consider the {X} atom in row {ROW} of the table. Two {X} polyhedra are linked when they share at "
         "least one vertex (the same {P} atom, same periodic image): through a corner if they share exactly one "
         "vertex, an edge if exactly two, a face if three or more. Count the other {X} polyhedra (periodic images of "
         "the same {X} atom included) linked to the polyhedron of this atom through a corner, through an edge and "
         "through a face. Which counts are right?")


def _template():
    pattern = re.escape(_TEXT)
    for field, rx in (('NAME', r'(?P<name>.+)'), ('ROW', r'(?P<row>[1-9]\d*)')):
        pattern = pattern.replace(re.escape('{%s}' % field), rx)
    for field, group in (('X', 'x'), ('P', 'p')):
        parts = pattern.split(re.escape('{%s}' % field))
        pattern = parts[0] + r'(?P<%s>[A-Z][a-z]?)' % group + (r'(?P=%s)' % group).join(parts[1:])
    return re.compile(pattern)


TEMPLATE = _template()
TABLE_HEAD = re.compile(r'(?P<name>.+); cell a = \d+\.\d{5} b = \d+\.\d{5} c = \d+\.\d{5} angstrom,'
                        r' alpha = \d+\.\d{3} beta = \d+\.\d{3} gamma = \d+\.\d{3} degree;'
                        r' (?P<n>\d+) atoms; element x y z \(fractional\)')
OPTION = re.compile(r'(?P<c>\d+) through a corner, (?P<e>\d+) through an edge, (?P<f>\d+) through a face')


def _images(G, Ginv, frac, centre, radius):
    """All (row, integer translation, distance) with |frac_row + t - centre| <= radius; frac is (m,3)."""
    reach = [int(math.ceil(radius * math.sqrt(Ginv[i, i]))) + 1 for i in range(3)]
    T = np.array(list(product(*(range(-r, r + 1) for r in reach))), dtype=float)          # (K,3)
    base = frac - centre                                                                     # (m,3)
    u = base[:, None, :] + T[None, :, :]                                                     # (m,K,3)
    d = np.sqrt(np.maximum(np.einsum('mki,ij,mkj->mk', u, G, u), 0.0))
    idx = np.argwhere(d <= radius)
    return [(int(m), tuple(int(v) for v in T[k]), float(d[m, k])) for m, k in idx]


def polyhedral_linkage(packet, key):
    q = packet['question'].strip()
    m = TEMPLATE.fullmatch(q)
    need(m is not None, 'Question does not match the polyhedral_linkage template (spec section 2)')
    name, X, P, row = m.group('name'), m.group('x'), m.group('p'), int(m.group('row'))
    need(X != P, 'X and P must differ')
    need(P in ANIONS and X not in ANIONS, 'P must be an anion-set element and X must not be (%s, %s)' % (X, P))

    tables = [i for i in packet['inputs'] if i['format'] == 'fractional-cell-table']
    need(len(packet['inputs']) == 1 and len(tables) == 1, 'Need exactly one fractional-cell-table input')
    text = tables[0]['text']
    head = TABLE_HEAD.fullmatch(text.splitlines()[0].strip())
    need(head is not None, 'Table header does not follow the six-parameter format (spec section 3)')
    need(head.group('name') == name, 'Structure name differs between question and table')
    params, rows = cells.parse_table(text)
    need(params is not None, 'Table lacks the six-parameter cell header')
    n = len(rows)
    need(n == int(head.group('n')), 'Header atom count differs from the table rows')
    need(all(len(f) == 3 and all(0 <= x < 1 for x in f) for _, f in rows), 'Fractional coordinates outside [0,1)')
    need(n <= MAX_ATOMS, 'More than %d atoms (%d)' % (MAX_ATOMS, n))
    need(all(e != 'H' for e, _ in rows), 'Table contains H')

    paths = verify_hashes(key)
    need(len(paths) == 1, 'Answer key must name exactly one source CIF')
    [path] = paths.values()
    need(path.suffix == '.cif', 'Source asset is not a CIF')
    cif_atoms = cells.same_cell(params, rows, path)

    need(1 <= row <= n, 'Row %d outside the table (1..%d)' % (row, n))
    need(rows[row - 1][0] == X, 'Row %d is %s, not %s' % (row, rows[row - 1][0], X))

    G = cells.metric(params)
    Ginv = np.linalg.inv(G)
    frac = np.array([f for _, f in rows], dtype=float)
    elems = [e for e, _ in rows]
    p_rows = [i for i, e in enumerate(elems) if e == P]
    x_rows = [i for i, e in enumerate(elems) if e == X]
    need(p_rows and x_rows, 'Table lacks %s or %s atoms' % (X, P))
    shortest_cell = min(params[k] for k in 'abc')

    vertices, d1s = {}, {}
    for i in x_rows:
        # An actual P distance (rounded image, or one lattice translation if coincident) bounds d1 from above.
        cands = []
        for p in p_rows:
            u = frac[p] - frac[i]
            u = u - np.round(u)
            dd = math.sqrt(float(u @ G @ u))
            cands.append(dd if dd > 1e-6 else shortest_cell)
        radius = BAND[1] * min(cands) + 1e-6
        imgs = _images(G, Ginv, frac, frac[i], radius)
        others = [(r, t, d) for r, t, d in imgs if not (r == i and not any(t) and d < 1e-6)]
        need(all(d > 1e-6 for r, t, d in others), 'Coincident atoms near row %d' % (i + 1))
        pd = sorted(d for r, t, d in others if elems[r] == P)
        need(pd, 'No %s neighbour of row %d' % (P, i + 1))
        d1 = pd[0]
        nearest_other = [d for r, t, d in others if elems[r] != P]
        need(not nearest_other or min(nearest_other) >= d1 + MARGIN,
             'Row %d: %s is not the first shell (nearest non-%s %.4f A vs d1 %.4f A)'
             % (i + 1, P, P, min(nearest_other) if nearest_other else 0, d1))
        need(not any(BAND[0] * d1 < d < BAND[1] * d1 for d in pd),
             'Row %d: %s distance inside (1.15, 1.30) x d1' % (i + 1, P))
        vs = sorted((r, t) for r, t, d in others if elems[r] == P and d <= CUTOFF * d1)
        need(len(vs) >= 3, 'Row %d: fewer than 3 vertices' % (i + 1))
        vertices[i], d1s[i] = vs, d1

    c = row - 1
    byp = {}
    for j in x_rows:
        byp[j] = {}
        for p, t in vertices[j]:
            byp[j].setdefault(p, []).append(t)
    shared = Counter()
    for j in x_rows:
        for p, tc in vertices[c]:
            for tj in byp[j].get(p, ()):
                s = (tc[0] - tj[0], tc[1] - tj[1], tc[2] - tj[2])
                if j == c and s == (0, 0, 0):
                    continue
                shared[(j, s)] += 1
    corner = sum(1 for v in shared.values() if v == 1)
    edge = sum(1 for v in shared.values() if v == 2)
    face = sum(1 for v in shared.values() if v >= 3)
    need(corner + edge + face >= 1, 'Central polyhedron has no linked neighbour')
    counts = (corner, edge, face)

    parsed = []
    for o in packet['options']:
        mo = OPTION.fullmatch(o['value'].strip())
        need(mo is not None, 'Option %s does not follow the spec format' % o['label'])
        tup = tuple(int(mo.group(g)) for g in 'cef')
        need(o['value'].strip() == '%d through a corner, %d through an edge, %d through a face' % tup,
             'Option %s has non-canonical integers' % o['label'])
        parsed.append(tup)
    need([o['label'] for o in packet['options']] == LABELS, 'Options must be exactly A, B, C, D')
    need(len(set(parsed)) == 4, 'Options are not distinct')
    hits = [LABELS[k] for k, t in enumerate(parsed) if t == counts]
    need(len(hits) == 1, 'Recomputed counts %s match %d options (need exactly 1)' % (counts, len(hits)))
    need(key['correct_label'] == hits[0], 'Key label %s != recomputed label %s' % (key['correct_label'], hits[0]))
    need(key.get('numeric_answer') is None, 'numeric_answer must be None')

    return dict(label=hits[0],
                recomputed='%d through a corner, %d through an edge, %d through a face' % counts,
                parameters=dict(counts=counts, centre_row=row, centre=X, partner=P,
                                coordination_number=len(vertices[c]), d1_A=round(d1s[c], 6),
                                x_atoms=len(x_rows), linked_polyhedra=len(shared), cell=params,
                                cif_atoms=cif_atoms),
                method='metric-tensor distances with numpy-vectorised image search; vertices identified by '
                       '(P row, integer translation); linkage = common-vertex count per (X row, shift)')


CHECKERS = {'polyhedral_linkage': polyhedral_linkage}
