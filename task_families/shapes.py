"""Coordination-polyhedron shape (spec: templates/family-specs/polyhedron_type.md, F5).

polyhedron_type (perception): the first-shell polyhedron of polyhedron_angle (task_families/polyhedra.py, same
definition and same preconditions), classified as the ideal shape with the same number of vertices that has the smallest
continuous shape measure (Pinsky & Avnir 1998; reference shapes as in the SHAPE program, Alvarez et al. 2005).

The measure is computed with an SVD (Kabsch) rotation over every vertex assignment; the independent checker
(checkers/shapes.py, written from the spec alone) uses Horn's quaternion method instead.
"""
import itertools
import math

import numpy as np

from . import kit
from .polyhedra import BAND, FACTOR, MAX_CN, MIN_CN, SHELL_TOL, environment, first_distance, load, neighbours

VERSION = '0.1.0'
S3 = math.sqrt(3)
R3 = 1 / S3
SHAPES = {
    4: (('regular tetrahedron (4 vertices)', [(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]),
        ('square (4 vertices, planar)', [(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0)]),
        ('seesaw (4 vertices, cis-divacant octahedron)', [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1)])),
    5: (('trigonal bipyramid (5 vertices)', [(0, 0, 1), (0, 0, -1), (1, 0, 0), (-0.5, S3 / 2, 0), (-0.5, -S3 / 2, 0)]),
        ('square pyramid (5 vertices, vacant octahedron)', [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)]),
        ('pentagon (5 vertices, planar)', [(math.cos(math.radians(72 * k)), math.sin(math.radians(72 * k)), 0) for k in range(5)])),
    6: (('regular octahedron (6 vertices)', [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]),
        ('trigonal prism (6 vertices, all edges equal)',
         [(R3 * math.cos(math.radians(120 * k)), R3 * math.sin(math.radians(120 * k)), z) for z in (0.5, -0.5) for k in range(3)]),
        ('hexagon (6 vertices, planar)', [(math.cos(math.radians(60 * k)), math.sin(math.radians(60 * k)), 0) for k in range(6)])),
}
DEFAULT = {4: 'regular tetrahedron (4 vertices)', 5: 'trigonal bipyramid (5 vertices)', 6: 'regular octahedron (6 vertices)'}
MAX_BEST, MIN_GAP = 5.0, 3.0           # spec 5: answer unambiguous
SHAPE_CN = (4, 5, 6)
QUESTION = ('The table lists every atom of one conventional cell (cell parameters in the first line of the table) of %s. '
            'Treat the crystal as infinite and periodic. Take the %s atom at fractional (%.4f, %.4f, %.4f) as the centre. '
            'Its coordination polyhedron consists of every %s atom, periodic images included, whose distance from the '
            'centre is at most 1.2 times the shortest %s–%s distance. Which ideal shape best describes this coordination '
            'polyhedron? Judge by the continuous shape measure of Pinsky and Avnir against the ideal shapes listed in the '
            'options that have the same number of vertices; the shape with the smallest measure is the answer.')
LIMITS = ('九个参考形状（每个 CN 三个），不含 SHAPE 的更细变体；多面体按 F1 的几何阈值划定；理想晶胞坐标，不含热振动与无序。')


def measure(points, reference):
    """Continuous shape measure S (0-100) of `points` against `reference` (same count), spec section 4.3."""
    Q = np.array(points, dtype=float)
    Q = Q - Q.mean(axis=0)
    P0 = np.array(reference, dtype=float)
    P0 = P0 - P0.mean(axis=0)
    qq, pp = float((Q * Q).sum()), float((P0 * P0).sum())
    best = 0.0
    for perm in itertools.permutations(range(len(Q))):
        P = P0[list(perm)]
        H = P.T @ Q                                   # maximise sum q . R p over proper rotations R
        U, sv, Vt = np.linalg.svd(H)
        d = np.sign(np.linalg.det(Vt.T @ U.T)) or 1.0
        m = float(sv[0] + sv[1] + d * sv[2])
        best = max(best, m)
    return 100 * (1 - best * best / (qq * pp))


def classify(points):
    """[(S, name)] for the three shapes with this vertex count, ascending."""
    return sorted((measure(points, ref), name) for name, ref in SHAPES[len(points)])


def best_shape(points):
    if len(points) not in SHAPES:
        return None
    return classify(points)[0][1]


def build(spec, root, seed):
    cell, rows, text, digest = load(spec, root)
    centre = spec['centre_row'] - 1
    C, P = spec['centre'], spec['partner']
    if not (0 <= centre < len(rows)) or rows[centre][0] != C:
        raise ValueError('centre_row does not hold a %s atom' % C)
    env = environment(cell, rows, centre, P)
    d1, vertices = env['d1'], env['vertices']
    nearest = min(first_distance(cell, rows, centre, e) for e in sorted({e for e, _ in rows} - {'H'}))
    if d1 - nearest > SHELL_TOL:
        raise ValueError('%s is not the first coordination shell of %s' % (P, C))
    if env['in_band']:
        raise ValueError('A %s atom lies between %.2f and %.2f x d1: the polyhedron boundary is ambiguous' % (P, *BAND))
    cn = len(vertices)
    if cn not in SHAPE_CN:
        raise ValueError('Coordination number %d outside 4-6' % cn)
    points = [p for _, p, _ in vertices]
    ranked = classify(points)
    (s1, answer), (s2, second), (s3, third) = ranked
    if s1 > MAX_BEST:
        raise ValueError('Best shape measure %.2f exceeds %.1f: no ideal shape describes it' % (s1, MAX_BEST))
    if s2 - s1 < MIN_GAP:
        raise ValueError('Second shape within %.1f of the best (%.2f vs %.2f)' % (MIN_GAP, s1, s2))

    cands = []
    if DEFAULT[cn] != answer:
        cands.append(('default_shape_for_cn', DEFAULT[cn], '按配位数 %d 套最常见的形状，没看几何。' % cn, 3))
    shortest = [p for d, p, _ in vertices if d - d1 <= SHELL_TOL]
    if len(shortest) in SHAPE_CN and len(shortest) != cn:
        cands.append(('shortest_bonds_only', best_shape(shortest),
                      '只取最短的 %d 根 %s–%s 键（%.3f Å）组多面体。' % (len(shortest), C, P, d1), 3))
    inside = neighbours(cell, rows, centre, P, float('inf'), images=False)
    if inside:
        own = [p for d, p, _ in inside if d <= FACTOR * inside[0][0]]
        if len(own) in SHAPE_CN and len(own) != cn:
            cands.append(('no_periodic_images', best_shape(own),
                          '只用表里这个晶胞内的 %d 个 %s，漏了周期像。' % (len(own), P), 2))
    # Miscounting by one vertex (probe 2026-11-11: an octahedral or tetrahedral answer otherwise had only the two other
    # same-CN shapes, and 89 proposals were rejected for want of a third option).
    if cn - 1 in SHAPE_CN:
        imaged = [k for k, (_, _, g) in enumerate(vertices) if any(abs(a - b) > 0.5 for a, b in zip(g, rows[centre][1]))]
        if imaged:
            trials = [(classify([q for i, q in enumerate(points) if i != k])[0], k) for k in imaged]
            (s_m, name_m), k = min(trials, key=lambda x: (x[0][0], x[1]))
            cands.append(('missed_one_image_vertex', name_m,
                          '漏数了一个周期像顶点（%d 个顶点时最像它，形状度量 %.2f）。' % (cn - 1, s_m), 2))
    beyond = [(d, p) for d, p, _ in env['around'] if d > FACTOR * d1]
    if cn + 1 in SHAPE_CN and beyond and (len(beyond) == 1 or beyond[1][0] - beyond[0][0] > SHELL_TOL):
        extra = points + [beyond[0][1]]
        cands.append(('one_extra_vertex', best_shape(extra),
                      '把多面体外最近的一个 %s（%.3f Å）也算成顶点。' % (P, beyond[0][0]), 2))
    cands.append(('second_best_shape', second, '形状度量第二小（%.2f，答案 %.2f）。' % (s2, s1), 2))
    cands.append(('other_same_cn', third, '形状度量 %.2f，同顶点数里最不像。' % s3, 1))
    pool, rejected, names = [], [], {answer}
    for rule, name, reason, plaus in cands:
        if name in names:
            rejected.append(dict(rule=rule, value=name, reason='与答案或已有选项重复'))
            continue
        names.add(name)
        pool.append((rule, name, reason, plaus))
    if len(pool) < 3:
        raise ValueError('Fewer than three distinct distractors')
    pool.sort(key=lambda p: (-p[3], kit.digest(seed, spec['id'], p[0])))
    chosen = pool[:3]
    rejected += [dict(rule=p[0], value=p[1], reason='有效但未选（可信度排序）') for p in pool[3:]]
    order = kit.place(('correct', answer, '%d 个顶点，形状度量最小（%.2f；次小 %.2f）。' % (cn, s1, s2), 3), chosen,
                      spec.get('target_position'), seed, spec['id'], key=lambda p: p[0])
    options = [dict(label=l, value=p[1]) for l, p in zip(kit.LABELS, order)]
    key = kit.validate_verdicts(options, [p[0] == 'correct' for p in order])
    audit = [dict(label=l, value=p[1], rule=p[0], reason=p[2], is_correct=p[0] == 'correct') for l, p in zip(kit.LABELS, order)]
    x, y, z = rows[centre][1]
    c = cell.cart(rows[centre][1])
    return dict(
        question=QUESTION % (spec['name'], C, x, y, z, P, C, P), scope=spec['scope'],
        inputs=[dict(name=spec['id'] + '-cell.txt', format='fractional-cell-table', unit='fractional; a, b, c in angstrom',
                     text=text)],
        numeric=None, options=options, correct_label=key, option_audit=audit, excluded_candidates=rejected, rank=None,
        checks=dict(centre_row=centre + 1, coordination_number=cn, d1_A=round(d1, 6),
                    vertex_distances_A=[round(d, 6) for d, _, _ in vertices],
                    measures={name: round(s, 4) for s, name in ranked}, cell=cell.params, limits=LIMITS),
        scales=dict(input_nm=cell.longest / 10, reasoning_nm=kit.dmax([c] + points) / 10,
                    reasoning_definition='中心原子与多面体全部顶点的最大间距'),
        input_hashes={spec['asset']: digest})
