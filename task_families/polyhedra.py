"""Coordination-polyhedron families for periodic crystals (spec: templates/family-specs/polyhedron_angle.md).

polyhedron_angle (perception): around a named centre atom of an infinite crystal, the coordination polyhedron of one
    partner species (every partner atom, periodic images included, within 1.2 x the shortest centre-partner
    distance); the question asks for the smallest partner-centre-partner angle between two of its vertices.

The cell is read with task_families/cell.py (every symmetry operation of the CIF) and always shown with the
six-parameter header, cubic cells included. Geometry uses Cartesian lattice vectors; the independent checker
(checkers/polyhedra.py, written from the spec alone) uses the metric tensor instead.
"""
import itertools
import math

import numpy as np

from . import kit
from .cell import GeneralCell, general_table, read_cif
from .extinction import parse_table

VERSION = '0.1.0'
FACTOR = 1.2                     # stated in the question
BAND = (1.15, 1.30)              # no partner distance may fall in this open band (x d1): the 1.2 cut is unambiguous
SHELL_TOL = 1e-3                 # angstrom: "the shortest bonds" for the shortest_bonds_only mistake
MIN_CN, MAX_CN = 3, 12
MAX_ATOMS = 600                  # enumerator only: larger cells (two MOFs of 2592 and 4128 atoms) are not proposed
ROUNDING_MARGIN = 1e-6           # degree: no answer that two correct implementations could round differently
MIN_DISTORTION = 1.0             # degree: smallest angle must differ this much from the regular polyhedron's
REFERENCE = {3: 120.0, 4: math.degrees(math.acos(-1 / 3)), 6: 90.0, 8: math.degrees(math.acos(1 / 3)), 12: 60.0}
REFERENCE_NAME = {3: '平面三角形', 4: '正四面体', 6: '正八面体', 8: '立方体', 12: '立方八面体'}
# Angles that symmetry alone can fix (a hexagonal layer gives exactly 60 and 120, an inversion centre 180): an answer
# within MIN_DISTORTION of any of them can be given without reading the structure (probe runs/enum-polyhedron-v04:
# B-B 120.0 in MgB2, Mo-Mo 60.0 in MoS2), so it is not asked, whatever the coordination number.
SPECIAL = (60.0, math.degrees(math.acos(1 / 3)), 90.0, math.degrees(math.acos(-1 / 3)), 120.0, 180.0)
LIMITS = '理想晶胞坐标；只读完全占位的 CIF；多面体按「1.2 × 最短距离」的几何规则划定，不按键价或成键判据；不含热振动与无序。'


def load(spec, root):
    """(cell, rows as the student reads them, table text, source hash)."""
    path = root / 'docs' / spec['asset']
    params, atoms = read_cif(path)
    text = general_table(GeneralCell(**params), atoms, spec['name'])
    return shown_cell(params), parse_table(text), text, kit.sha256(path.read_bytes())


def shown_cell(params):
    """The cell as the table header prints it (a, b, c to 5 decimals, angles to 3): the answer must follow from what
    the student reads, not from extra CIF digits (aragonite a = 4.961830 is shown as 4.96183)."""
    return GeneralCell(**{k: round(v, 5 if k in 'abc' else 3) for k, v in params.items()})


def image_range(cell, radius):
    """Translations per axis that reach every point within `radius` of a point inside the cell."""
    out = []
    for r in cell.reciprocal:
        n = int(math.ceil(radius * math.sqrt(sum(x * x for x in r)))) + 1
        out.append(range(-n, n + 1))
    return out


def neighbours(cell, rows, centre, partner, radius, images=True):
    """[(distance, cartesian, fractional)] of every `partner` atom (periodic images when `images`) within `radius`,
    sorted by distance then position. Vectorised: the larger cells hold a few hundred atoms."""
    frac = np.array([f for e, f in rows if e == partner], dtype=float).reshape(-1, 3)
    shifts = np.array(list(itertools.product(*image_range(cell, radius))) if images else [(0, 0, 0)], dtype=float)
    points = (frac[:, None, :] + shifts[None, :, :]).reshape(-1, 3)
    lattice = np.array(cell.vectors)
    cart = points @ lattice
    d = np.linalg.norm(cart - np.array(rows[centre][1], dtype=float) @ lattice, axis=1)
    keep = (d > 1e-6) & (d <= radius)
    found = [(float(x), [float(v) for v in p], [float(v) for v in g]) for x, p, g in zip(d[keep], cart[keep], points[keep])]
    found.sort(key=lambda x: (round(x[0], 9), x[2]))
    return found


def first_distance(cell, rows, centre, partner):
    """The shortest centre-partner distance: an upper bound from the 27 nearest cells, then exact within it."""
    lattice = np.array(cell.vectors)
    frac = np.array([f for e, f in rows if e == partner], dtype=float).reshape(-1, 3)
    shifts = np.array(list(itertools.product((-1, 0, 1), repeat=3)), dtype=float)
    d = np.linalg.norm(((frac[:, None, :] + shifts[None, :, :]).reshape(-1, 3) - np.array(rows[centre][1])) @ lattice, axis=1)
    bound = float(d[d > 1e-6].min())
    return neighbours(cell, rows, centre, partner, bound + 1e-9)[0][0]


def smallest_angle(vertex, points):
    """(angle, i, j): the smallest angle at `vertex` between two of `points`."""
    return min((kit.angle_acos(points[i], vertex, points[j]), i, j) for i, j in itertools.combinations(range(len(points)), 2))


def environment(cell, rows, centre, partner):
    """Polyhedron of `partner` around rows[centre] per the spec, with every number the question and audit need."""
    d1 = first_distance(cell, rows, centre, partner)
    around = neighbours(cell, rows, centre, partner, 2.5 * d1)
    vertices = [x for x in around if x[0] <= FACTOR * d1]
    in_band = [x[0] for x in around if BAND[0] * d1 < x[0] < BAND[1] * d1]
    beyond = [x[0] for x in around if x[0] >= BAND[1] * d1]
    return dict(d1=d1, around=around, vertices=vertices, in_band=in_band, next=beyond[0] if beyond else None)


def environments(root, asset):
    """Symmetry-distinct (centre element, partner element, centre row from 1) of one crystal, for the enumerator.

    Two centres of one element are the same environment when their sorted partner distances (first 16, to 1e-3 A)
    agree; the first row of each environment is proposed. Only partners forming the first coordination shell (their
    shortest distance equals, within SHELL_TOL, the shortest distance to any atom) are proposed. Hydrogen is never centre or partner (X-ray H positions are
    the least reliable coordinates in a CIF), and cells over MAX_ATOMS are skipped."""
    params, atoms = read_cif(root / 'docs' / asset)
    if len(atoms) > MAX_ATOMS:
        return []
    cell = shown_cell(params)
    rows = parse_table(general_table(GeneralCell(**params), atoms, ''))
    elements = sorted({e for e, _ in rows} - {'H'})
    out = []
    for centre_el in elements:
        seen = {}
        for i, (e, _) in enumerate(rows):
            if e != centre_el:
                continue
            d1 = {p: first_distance(cell, rows, i, p) for p in elements}
            nearest = min(d1.values())
            for partner in elements:
                if d1[partner] - nearest > SHELL_TOL:          # only the first coordination shell (user, 2026-11-11 L1)
                    continue
                key = tuple(round(d, 3) for d, _, _ in neighbours(cell, rows, i, partner, 1.6 * d1[partner])[:16])
                if key not in seen.setdefault(partner, set()):
                    seen[partner].add(key)
                    out.append((centre_el, partner, i + 1))
    return sorted(out, key=lambda x: (x[0], x[1], x[2]))


def build_angle(spec, root, seed):
    """ask = smallest | largest (spec section 2). Only asking for the smallest angle left the answer almost never the
    largest option (probes runs/enum-polyhedron-v02, v03: D 2 of 160 and 2 of 167): nearly every misreading of a
    distorted polyhedron gives a larger smallest-angle. For the largest angle the misreadings mostly fall below, so the
    two variants together balance the answer positions."""
    ask = spec.get('ask', 'smallest')
    if ask not in ('smallest', 'largest'):
        raise ValueError('ask must be smallest or largest')
    big = ask == 'largest'
    pick = max if big else min
    word = '最大' if big else '最小'

    def extreme(vertex, pts):
        return pick((kit.angle_acos(pts[u], vertex, pts[v]), u, v) for u, v in itertools.combinations(range(len(pts)), 2))

    cell, rows, text, digest = load(spec, root)
    centre = spec['centre_row'] - 1
    C, P = spec['centre'], spec['partner']
    if not (0 <= centre < len(rows)) or rows[centre][0] != C:
        raise ValueError('centre_row does not hold a %s atom' % C)
    if not any(e == P for e, _ in rows):
        raise ValueError('No %s atom in the cell' % P)
    env = environment(cell, rows, centre, P)
    d1, vertices = env['d1'], env['vertices']
    nearest = min(first_distance(cell, rows, centre, e) for e in sorted({e for e, _ in rows} - {'H'}))
    if d1 - nearest > SHELL_TOL:
        raise ValueError('%s is not the first coordination shell of %s (%.3f A, nearest atom %.3f A)' % (P, C, d1, nearest))
    if env['in_band']:
        raise ValueError('A %s atom lies between %.2f and %.2f x d1: the polyhedron boundary is ambiguous' % (P, *BAND))
    cn = len(vertices)
    if not MIN_CN <= cn <= MAX_CN:
        raise ValueError('Coordination number %d outside %d-%d' % (cn, MIN_CN, MAX_CN))
    c = cell.cart(rows[centre][1])
    points = [p for _, p, _ in vertices]
    theta, i, j = extreme(c, points)
    edge = abs(theta * 10 - math.floor(theta * 10) - 0.5) / 10
    if edge < ROUNDING_MARGIN:
        raise ValueError('Angle %.9f is within %g degree of a rounding edge' % (theta, ROUNDING_MARGIN))
    if big:
        ref = REFERENCE[cn] if cn in (3, 4) else 180.0 if cn in (6, 8, 12) else None
    else:
        ref = REFERENCE.get(cn)
    near = [s for s in SPECIAL if abs(theta - s) < MIN_DISTORTION]
    if near:
        raise ValueError('Angle %.2f is within %.1f degree of the symmetry-fixed angle %.2f' % (theta, MIN_DISTORTION, near[0]))

    cands = []
    if ref is not None:
        cands.append(dict(rule='regular_polyhedron_angle', value=ref, plausibility=3,
                          reason='直接报了%s的%s角 %.2f°，没有从坐标读出畸变。' % (REFERENCE_NAME[cn], word, ref)))
    inside = neighbours(cell, rows, centre, P, float('inf'), images=False)
    if inside:
        own = [p for d, p, _ in inside if d <= FACTOR * inside[0][0]]
        if len(own) >= 2:
            cands.append(dict(rule='no_periodic_images', value=extreme(c, own)[0], plausibility=3,
                              reason='只用表里这个晶胞内的 %d 个 %s 组多面体，漏了周期像。' % (len(own), P)))
    frac = [g for _, _, g in vertices]
    cands.append(dict(rule='fractional_as_cartesian', value=extreme(rows[centre][1], frac)[0], plausibility=2,
                      reason='把分数坐标差直接当直角坐标算角，忽略了晶胞边长与夹角。'))
    shortest = [p for d, p, _ in vertices if d - d1 <= SHELL_TOL]
    if 2 <= len(shortest) < cn:
        cands.append(dict(rule='shortest_bonds_only', value=extreme(c, shortest)[0], plausibility=2,
                          reason='只取最短的 %d 根 %s–%s 键（%.3f Å）组多面体。' % (len(shortest), C, P, d1)))
    if env['next'] is not None:
        wide = [p for d, p, _ in env['around'] if d <= env['next'] + SHELL_TOL]
        cands.append(dict(rule='overextended_polyhedron', value=extreme(c, wide)[0], plausibility=2,
                          reason='把断层后面 %.3f Å 那一组也算进多面体（共 %d 个顶点）。' % (env['next'], len(wide))))
    # Ignoring the partner species: the nearest atoms of every element (except H) within 1.2 x their own shortest
    # distance form a different polyhedron.
    mixed = []
    for element in sorted({e for e, _ in rows} - {'H'}):
        mixed += [(d, p) for d, p, _ in neighbours(cell, rows, centre, element, 2.5 * d1)]
    if mixed:
        dm = min(d for d, _ in mixed)
        anyone = [p for d, p in mixed if d <= FACTOR * dm]
        if 3 <= len(anyone) and len(anyone) != cn:
            cands.append(dict(rule='any_species_polyhedron', value=extreme(c, anyone)[0], plausibility=2,
                              reason='没区分配体元素，把最近的各种原子（%d 个）都当成顶点。' % len(anyone)))
    if not big:
        face = min(kit.angle_acos(points[a], points[v], points[b])
                   for v in range(cn) for a, b in itertools.combinations([k for k in range(cn) if k != v], 2))
        cands.append(dict(rule='vertex_on_ligand', value=face, plausibility=1,
                          reason='角的顶点放到了配体上（算成 %s–%s–%s 的最小角）。' % (P, P, P)))
    origin = [0.0, 0.0, 0.0]
    if math.dist(c, origin) > 1e-6 and all(math.dist(p, origin) > 1e-6 for p in points):
        cands.append(dict(rule='not_centred', value=extreme(origin, points)[0], plausibility=1,
                          reason='用配体相对晶胞原点的位置向量算角，没减去中心的坐标。'))
    angles = sorted(kit.angle_acos(points[u], c, points[v]) for u, v in itertools.combinations(range(cn), 2))
    nxt = [x for x in angles if x < theta - 0.5] if big else [x for x in angles if x > theta + 0.5]
    if nxt:
        cands.append(dict(rule='incomplete_pair_search', value=nxt[-1] if big else nxt[0], plausibility=2,
                          reason='没把所有顶点对都比一遍，取到的是次一类的角。'))
    by_distance = sorted(range(cn), key=lambda k: (vertices[k][0], vertices[k][2]))
    cands.append(dict(rule='two_shortest_bonds', value=kit.angle_acos(points[by_distance[0]], c, points[by_distance[1]]),
                      plausibility=2, reason='只算了最短两根键之间的夹角，当成%s角。' % word))
    cands.append(dict(rule='supplement', value=180 - theta, plausibility=1, reason='报了 180° 减去%s角。' % word))

    decimals, tol, sep = 1, '0.05', '0.5'
    chosen, rejected, goal, rank = kit.choose_numeric(theta, cands, decimals=decimals, tolerance=tol, min_separation=sep,
                                                      seed=seed, context=spec['id'], lower=0, upper=180,
                                                      target=spec.get('target_position'), distractor_separation='0.3')
    kit.require_rank(spec, goal, rank)
    options, audit = kit.label_numeric(theta, chosen, decimals=decimals, unit='degree', seed=seed, context=spec['id'],
                                       correct_reason='%d 个 %s（含周期像，≤ 1.2 × %.4f Å）构成的多面体里，%s的 %s–%s–%s 角。'
                                       % (cn, P, d1, word, P, C, P))
    key = kit.validate_numeric(options, theta, decimals=decimals, tolerance=tol, min_separation=sep, unit='degree',
                               distractor_separation='0.3')
    x, y, z = rows[centre][1]
    question = ('The table lists every atom of one conventional cell (cell parameters in the first line of the table) of %s. '
                'Treat the crystal as infinite and periodic. Take the %s atom at fractional (%.4f, %.4f, %.4f) as the centre. '
                'Its coordination polyhedron consists of every %s atom, periodic images included, whose distance from the '
                'centre is at most 1.2 times the shortest %s–%s distance. What is the %s %s–%s–%s angle '
                'between two vertices of this polyhedron? Angles are rounded to 0.1°.'
                ) % (spec['name'], C, x, y, z, P, C, P, ask, P, C, P)
    return dict(
        question=question, scope=spec['scope'],
        inputs=[dict(name=spec['id'] + '-cell.txt', format='fractional-cell-table', unit='fractional; a, b, c in angstrom',
                     text=text)],
        numeric=dict(value=kit.display(theta, decimals), unit='degree', decimals=decimals, tolerance=tol),
        options=options, correct_label=key, option_audit=audit, excluded_candidates=rejected, rank=dict(target=goal, achieved=rank),
        checks=dict(ask=ask, centre_row=centre + 1, coordination_number=cn, d1_A=round(d1, 6),
                    vertex_distances_A=[round(d, 6) for d, _, _ in vertices],
                    next_distance_A=round(env['next'], 6) if env['next'] is not None else None,
                    angle_deg=round(theta, 6), angle_pair=[[round(v, 6) for v in vertices[i][2]],
                                                           [round(v, 6) for v in vertices[j][2]]],
                    reference_angle_deg=round(ref, 4) if ref is not None else None, cell=cell.params, limits=LIMITS),
        scales=dict(input_nm=cell.longest / 10, reasoning_nm=kit.dmax([c] + points) / 10,
                    reasoning_definition='中心原子与多面体全部顶点的最大间距'),
        input_hashes={spec['asset']: digest})
