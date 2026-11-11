"""Independent checker for `polyhedron_type` (spec: templates/family-specs/polyhedron_type.md).
No generation code is imported. Polyhedron building reuses the F1 checker's parsing helpers;
the shape measure is computed here with Horn's quaternion method (largest eigenvalue of a 4x4
symmetric matrix) over all vertex permutations, not with SVD/Kabsch.
"""
import itertools
import math
import re

import numpy as np

from .common import need, verify_hashes, LABELS
from . import cells
from .polyhedra import TABLE_HEAD, CUTOFF, BAND, _images_within

TEMPLATE = re.compile(
    r'The table lists every atom of one conventional cell \(cell parameters in the first line of the table\)'
    r' of (?P<name>.+)\. Treat the crystal as infinite and periodic\.'
    r' Take the (?P<c>[A-Z][a-z]?) atom at fractional \((?P<x>\d+\.\d{4}), (?P<y>\d+\.\d{4}), (?P<z>\d+\.\d{4})\)'
    r' as the centre\. Its coordination polyhedron consists of every (?P<p>[A-Z][a-z]?) atom, periodic images'
    r' included, whose distance from the centre is at most 1\.2 times the shortest (?P=c)–(?P=p) distance\.'
    r' Which ideal shape best describes this coordination polyhedron\?'
    r' Judge by the continuous shape measure of Pinsky and Avnir against the ideal shapes listed in the'
    r' options that have the same number of vertices; the shape with the smallest measure is the answer\.')

_s3 = math.sqrt(3) / 2
_r = 1 / math.sqrt(3)
SHAPES = {   # name -> (CN, vertices)
    'regular tetrahedron (4 vertices)': [(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)],
    'square (4 vertices, planar)': [(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0)],
    'seesaw (4 vertices, cis-divacant octahedron)': [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1)],
    'trigonal bipyramid (5 vertices)': [(0, 0, 1), (0, 0, -1), (1, 0, 0), (-.5, _s3, 0), (-.5, -_s3, 0)],
    'square pyramid (5 vertices, vacant octahedron)': [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)],
    'pentagon (5 vertices, planar)': [(math.cos(math.radians(72 * k)), math.sin(math.radians(72 * k)), 0) for k in range(5)],
    'regular octahedron (6 vertices)': [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)],
    'trigonal prism (6 vertices, all edges equal)': [(_r * math.cos(math.radians(120 * k)), _r * math.sin(math.radians(120 * k)), z)
                                                     for z in (.5, -.5) for k in range(3)],
    'hexagon (6 vertices, planar)': [(math.cos(math.radians(60 * k)), math.sin(math.radians(60 * k)), 0) for k in range(6)],
}
SHAPES = {k: np.array(v, dtype=float) for k, v in SHAPES.items()}
BY_CN = {n: [k for k, v in SHAPES.items() if len(v) == n] for n in (4, 5, 6)}
MAX_BEST, MIN_GAP = 5.0, 3.0


def _horn_matrices(Hs):
    """Stack of 4x4 Horn matrices for cross-covariances H = sum p_i q_i^T (shape (m,3,3))."""
    Sxx, Sxy, Sxz = Hs[:, 0, 0], Hs[:, 0, 1], Hs[:, 0, 2]
    Syx, Syy, Syz = Hs[:, 1, 0], Hs[:, 1, 1], Hs[:, 1, 2]
    Szx, Szy, Szz = Hs[:, 2, 0], Hs[:, 2, 1], Hs[:, 2, 2]
    N = np.zeros((len(Hs), 4, 4))
    N[:, 0, 0] = Sxx + Syy + Szz
    N[:, 0, 1] = N[:, 1, 0] = Syz - Szy
    N[:, 0, 2] = N[:, 2, 0] = Szx - Sxz
    N[:, 0, 3] = N[:, 3, 0] = Sxy - Syx
    N[:, 1, 1] = Sxx - Syy - Szz
    N[:, 1, 2] = N[:, 2, 1] = Sxy + Syx
    N[:, 1, 3] = N[:, 3, 1] = Szx + Sxz
    N[:, 2, 2] = -Sxx + Syy - Szz
    N[:, 2, 3] = N[:, 3, 2] = Syz + Szy
    N[:, 3, 3] = -Sxx - Syy + Szz
    return N


def shape_measure(Q, P):
    """S(Q,P) = 100 * min over permutations, proper rotations, scale of sum|q - sRp|^2 / sum|q|^2."""
    Q = np.asarray(Q, float) - np.mean(Q, axis=0)
    P = np.asarray(P, float) - np.mean(P, axis=0)
    n = len(Q)
    perms = np.array(list(itertools.permutations(range(n))))          # (n!, n)
    Hs = np.einsum('mik,il->mkl', P[perms], Q)                        # sum_i p_perm(i) q_i^T
    lam = np.linalg.eigvalsh(_horn_matrices(Hs))[:, -1]               # max_R sum q.(R p) (>= 0 as trace N = 0)
    best = lam.max()
    return 100.0 * (1.0 - best ** 2 / (float((Q ** 2).sum()) * float((P ** 2).sum())))


def polyhedron_type(packet, key):
    q = packet['question'].strip()
    m = TEMPLATE.fullmatch(q)
    need(m is not None, 'Question does not match the polyhedron_type template (spec section 2)')
    name, centre_el, partner_el = m.group('name'), m.group('c'), m.group('p')
    printed = [m.group(k) for k in 'xyz']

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

    paths = verify_hashes(key)
    need(len(paths) == 1, 'Answer key must name exactly one source CIF')
    [path] = paths.values()
    need(path.suffix == '.cif', 'Source asset is not a CIF')
    cif_atoms = cells.same_cell(params, rows, path)

    at = [f for e, f in rows if e == centre_el and all(abs(x - float(p)) <= 1e-4 for x, p in zip(f, printed))]
    need(len(at) == 1, '%d %s atoms at the stated centre (need exactly 1)' % (len(at), centre_el))
    centre = at[0]
    need(['%.4f' % x for x in centre] == printed, 'Printed centre is not the %.4f form of the tabulated atom')
    partners = [f for e, f in rows if e == partner_el]
    need(partners, 'No %s atom in the table' % partner_el)

    G = cells.metric(params)
    Ginv = np.linalg.inv(G)
    cands = [math.sqrt(float(u @ G @ u)) for u in
             (np.array([x - c - round(x - c) for x, c in zip(f, centre)]) for f in partners)]
    cands = [d for d in cands if d > 1e-6]
    if any(all(abs(x - c) < 1e-9 for x, c in zip(f, centre)) for f in partners):
        cands.append(min(params[k] for k in 'abc'))
    radius = BAND[1] * min(cands) + 1e-6
    found = sorted(((d, u) for f in partners for d, u in _images_within(G, Ginv, centre, f, radius) if d > 1e-6),
                   key=lambda r: r[0])
    need(found, 'No %s neighbour found' % partner_el)
    d1 = found[0][0]
    nearest = min(d for e, f in rows if e != 'H' for d, _ in _images_within(G, Ginv, centre, f, radius) if d > 1e-6)
    need(d1 - nearest <= 1e-3, '%s is not the first shell of %s: d1 %.4f A, nearest non-H atom %.4f A'
         % (partner_el, centre_el, d1, nearest))
    band = [d for d, _ in found if BAND[0] * d1 < d < BAND[1] * d1]
    need(not band, 
 'Boundary not clear: %d %s distances in (1.15, 1.30) x d1' % (len(band), partner_el))
    vertices = [u for d, u in found if d <= CUTOFF * d1]
    cn = len(vertices)
    need(4 <= cn <= 6, 'Coordination number %d outside 4..6' % cn)

    L = np.linalg.cholesky(G)                    # G = L L^T; cartesian = L^T u preserves u'Gu
    cart = np.array([L.T @ u for u in vertices])
    measures = {nm: shape_measure(cart, SHAPES[nm]) for nm in BY_CN[cn]}
    order = sorted(measures, key=measures.get)
    need(measures[order[0]] <= MAX_BEST, 'Best shape measure %.3f exceeds %.1f' % (measures[order[0]], MAX_BEST))
    need(measures[order[1]] - measures[order[0]] >= MIN_GAP,
         'Second-best measure %.3f is not %.1f above the best %.3f' % (measures[order[1]], MIN_GAP, measures[order[0]]))
    answer = order[0]

    values = [o['value'] for o in packet['options']]
    need([o['label'] for o in packet['options']] == LABELS and len(set(values)) == 4, 'Options must be four distinct A-D')
    need(all(v in SHAPES for v in values), 'An option is not a shape name from the spec table')
    need(values.count(answer) == 1, 'Recomputed shape %r is not exactly one option' % answer)
    label = LABELS[values.index(answer)]
    need(key.get('numeric_answer') is None, 'numeric_answer must be None for a shape question')
    need(key['correct_label'] == label, 'Key label %s != recomputed label %s' % (key['correct_label'], label))
    return dict(label=label, recomputed=answer,
                parameters=dict(cn=cn, measures={k: round(float(v), 4) for k, v in measures.items()}, d1_A=round(d1, 6),
                                centre=centre_el, partner=partner_el, cif_atoms=cif_atoms),
                method='Horn quaternion (largest eigenvalue of 4x4) over all vertex permutations; Cholesky Cartesian '
                       'vertices from the metric tensor; own CIF expansion')


CHECKERS = {'polyhedron_type': polyhedron_type}
