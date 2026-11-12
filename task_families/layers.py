"""Layered crystals: van der Waals gap, layer thickness, interlayer spacing (spec: templates/family-specs/layer_gap.md, F3).

layer_gap (perception): the bonds and the bond-free cuts are those of cleavage_plane (task_families/cleavage.py, the
broken-bond model); a crystal is layered along the family (h k l) with the largest d that has a cut crossing no bond.
Layers are the runs of atomic levels between bond-free gaps; the question asks for the gap width, the thickness of one
layer or the interlayer spacing d_hkl / n, measured along the plane normal.
"""
import itertools
import math

import numpy as np

from . import kit
from .cleavage import bonds, has_hydrogen, planes
from .polyhedra import image_range, load

VERSION = '0.1.0'
MAX_ATOMS = 120
LEVEL_TOL = 1e-6             # fractional u: atoms this close along the normal are one level
CONTACT_RADIUS = 8.0         # angstrom: van der Waals contacts across a gap are a few angstrom
MIN_THICKNESS = 0.5          # angstrom: h-BN and graphene-like sheets are one atomic plane thick
SAME_TOL = 0.01              # angstrom: every gap (every layer) must have the same width (thickness) to this
ASKS = {
    'gap': 'What is the width of the van der Waals gap, that is, the distance between the outermost atomic planes of two '
           'adjacent layers?',
    'layer_thickness': 'What is the thickness of one layer, that is, the distance between its two outermost atomic planes?',
    'interlayer_spacing': 'What is the interlayer spacing, that is, the repeat distance from one layer to the next?',
}
QUESTION = ('The table lists every atom of one conventional cell (cell parameters in the first line of the table) of %s. '
            'Treat the crystal as infinite and periodic. The shortest distance of an atom is its distance to the nearest '
            'other atom; the first-shell elements of an atom are the elements whose nearest atom lies within 0.001 Å '
            'of its shortest distance. Two atoms are bonded if, for at least one of them, the other atom\'s element is one '
            'of its first-shell elements and their distance is at most 1.2 times its shortest distance. The crystal is '
            'layered along the (%d %d %d) planes (Miller indices of this conventional cell): a plane of this family can lie '
            'between two layers without crossing any bond, and a layer is the slab of atoms between two such bond-free '
            'gaps. Measure along the normal to these planes. %s Distances are rounded to 0.01 Å.')
LIMITS = ('层的划分依赖断键模型的几何键定义（层间有离子成键的不算层状）；理想晶胞坐标；不含层间滑移、堆垛层错与热膨胀。')


def crossings(pairs, t):
    return sum(math.floor(b - t) - math.floor(a - t) for a, b in pairs)


def bond_pairs(rows, bond_list, hkl):
    h = np.array(hkl, dtype=float)
    u = np.array([f for _, f in rows], dtype=float) @ h
    out = []
    for i, j, g in bond_list:
        a, b = float(u[i]), float(g @ h)
        if b > a:
            out.append((a, b))
    return out


def levels(rows, hkl):
    u = sorted(float(np.dot(f, hkl)) % 1.0 for _, f in rows)
    out = []
    for x in u:
        if not out or x - out[-1] > LEVEL_TOL:
            out.append(x)
    if len(out) > 1 and out[0] + 1 - out[-1] <= LEVEL_TOL:
        out.pop()
    return out


def extended(rows, bond_list, reach=2):
    """True when the bond network is infinite: walking bonds from atom 0 reaches a periodic image `reach` cells away.
    A crystal of discrete molecules (Mn2(CO)10) stops short, and its 'layers' would be molecules."""
    by = {}
    for i, j, g in bond_list:
        by.setdefault(i, []).append((j, tuple(int(round(x)) for x in np.array(g) - np.array(rows[j][1]))))
    seen, todo = {(0, (0, 0, 0))}, [(0, (0, 0, 0))]
    while todo:
        i, s = todo.pop()
        for j, t in by.get(i, []):
            n = tuple(a + b for a, b in zip(s, t))
            if max(abs(x) for x in n) >= reach:
                return True
            if (j, n) not in seen:
                seen.add((j, n))
                todo.append((j, n))
    return False


def analyse(cell, rows):
    """Stacking family, layers and the three distances, per spec section 4-5; raises ValueError when not admissible."""
    bond_list, _ = bonds(cell, rows)
    if not extended(rows, bond_list):
        raise ValueError('Molecular crystal: the bonded units are finite, so its layers would be molecules')
    free = []
    for hkl in planes():
        pairs = bond_pairs(rows, bond_list, hkl)
        lv = levels(rows, hkl)
        ends = list(zip(lv, lv[1:] + [lv[0] + 1]))
        gaps = [k for k, (lo, hi) in enumerate(ends) if crossings(pairs, (lo + hi) / 2) == 0]
        if gaps:
            free.append((cell.d(hkl), hkl, lv, ends, gaps))
    if not free:
        raise ValueError('No bond-free cut: not layered')
    free.sort(key=lambda x: -x[0])
    if len(free) > 1 and free[0][0] - free[1][0] < 1e-4:
        raise ValueError('Stacking family not unique: %s and %s' % (free[0][1], free[1][1]))
    d, hkl, lv, ends, gaps = free[0]
    m, n = len(lv), len(gaps)
    widths = [(ends[k][1] - ends[k][0]) * d for k in gaps]
    thick = []
    for a, b in zip(gaps, gaps[1:] + [gaps[0] + m]):
        start = lv[(a + 1) % m] + (1 if a + 1 >= m else 0)
        end = lv[b % m] + (b // m)
        thick.append((end - start) * d)
    if max(widths) - min(widths) >= SAME_TOL:
        raise ValueError('Gaps differ in width (%.3f-%.3f A)' % (min(widths), max(widths)))
    if max(thick) - min(thick) >= SAME_TOL:
        raise ValueError('Layers differ in thickness (%.3f-%.3f A)' % (min(thick), max(thick)))
    lo, hi = ends[gaps[0]]
    # Distance from the lower gap face to the next atomic plane inside its layer (e.g. the S plane to the Mo plane);
    # None for a one-plane layer, where there is no next plane inside the layer.
    around = sorted(lv + [x + 1 for x in lv] + [x - 1 for x in lv])
    step = (lo - max(x for x in around if x < lo - LEVEL_TOL)) * d if thick[0] > LEVEL_TOL * d else None
    return dict(hkl=hkl, d=d, n=n, gap=widths[0], thickness=thick[0], spacing=d / n, lo=lo, hi=hi, step=step,
                contact=shortest_contact(cell, rows, hkl, lo, hi))


def shortest_contact(cell, rows, hkl, lo, hi):
    """Shortest distance between an atom on the lower face of the gap (u = lo) and one on the upper face (u = hi)."""
    lattice = np.array(cell.vectors)
    h = np.array(hkl, dtype=float)
    low = [np.array(f) for _, f in rows if abs((np.dot(f, h) - lo + 0.5) % 1.0 - 0.5) <= LEVEL_TOL]
    up = [np.array(f) for _, f in rows if abs((np.dot(f, h) - hi + 0.5) % 1.0 - 0.5) <= LEVEL_TOL]
    best = math.inf
    width = hi - lo
    for t in itertools.product(*image_range(cell, CONTACT_RADIUS)):
        t = np.array(t, dtype=float)
        for a in low:
            for b in up:
                g = b + t
                if abs(np.dot(g - a, h) - width) <= 1e-6:
                    best = min(best, float(np.linalg.norm((g - a) @ lattice)))
    return best


def stacking_edge(cell, hkl):
    """Length of the cell edge most nearly along the plane normal (c for a (0 0 1) stacking)."""
    rec = np.array(cell.reciprocal)
    normal = np.array(hkl, dtype=float) @ rec
    normal /= np.linalg.norm(normal)
    vecs = [np.array(v) for v in cell.vectors]
    k = max(range(3), key=lambda i: (abs(np.dot(vecs[i], normal)) / np.linalg.norm(vecs[i]), -i))
    return float(np.linalg.norm(vecs[k]))


def build(spec, root, seed):
    cell, rows, text, digest = load(spec, root)
    if len(rows) > MAX_ATOMS:
        raise ValueError('Cell holds more than %d atoms' % MAX_ATOMS)
    ask = spec['ask']
    if ask not in ASKS:
        raise ValueError('ask must be one of %s' % sorted(ASKS))
    a = analyse(cell, rows)
    if ask == 'layer_thickness' and a['thickness'] < MIN_THICKNESS:
        raise ValueError('Monatomic layers (thickness %.3f A): no thickness question' % a['thickness'])
    value = dict(gap=a['gap'], layer_thickness=a['thickness'], interlayer_spacing=a['spacing'])[ask]
    edge = abs(value * 100 - math.floor(value * 100) - 0.5) / 100
    if edge < 1e-6:
        raise ValueError('Value %.9f is within 1e-6 A of a rounding edge' % value)
    lattice = stacking_edge(cell, a['hkl'])
    c = []
    c.append(dict(rule='lattice_parameter', value=lattice, plausibility=3,
                  reason='把堆叠方向的晶胞边长 %.3f Å 当成了所问的量。' % lattice))
    if ask in ('gap', 'interlayer_spacing'):
        c.append(dict(rule='ignore_layers_per_cell', value=a['d'], plausibility=3,
                      reason='用一个周期 d = %.3f Å（含 %d 层）当层间距。' % (a['d'], a['n'])))
    if ask == 'gap':
        c += [dict(rule='gap_thickness_swap', value=a['thickness'], plausibility=3, reason='报了单层厚度。'),
              dict(rule='shortest_contact_across_gap', value=a['contact'], plausibility=2,
                   reason='拿跨间隙最短的斜向原子接触 %.3f Å 当垂直间隙。' % a['contact']),
              dict(rule='centre_plane_spacing', value=a['spacing'], plausibility=2, reason='拿相邻两层中心面的距离当间隙。')]
    elif ask == 'layer_thickness':
        c += [dict(rule='gap_thickness_swap', value=a['gap'], plausibility=3, reason='报了范德华间隙。'),
              dict(rule='half_thickness', value=a['thickness'] / 2, plausibility=2, reason='只量了中心面到表面（半层）。'),
              dict(rule='spacing_as_thickness', value=a['spacing'], plausibility=2, reason='把层间距当单层厚度，忘了扣掉间隙。')]
    else:
        c += [dict(rule='gap_as_spacing', value=a['gap'], plausibility=2, reason='把间隙当层间距。'),
              dict(rule='thickness_as_spacing', value=a['thickness'], plausibility=2, reason='把单层厚度当层间距，忘了加上间隙。')]
    # A mistake that lands below the answer (c, d and the spacing are all larger than a gap or a layer): reading the
    # distance between two adjacent atomic planes (the face plane and the next plane inside the layer, e.g. S to Mo) as
    # the gap or the layer. It replaces 'wrong_axis_length' (user, 2026-11-12: a value like 0.77 A for a gap is
    # dismissed at a glance); answer positions are left to the batch's prune-and-stabilize pass.
    if ask in ('gap', 'layer_thickness') and a['step'] is not None:
        c.append(dict(rule='adjacent_plane_spacing', value=a['step'], plausibility=2,
                      reason='把相邻两个原子面（间隙面到同层下一个原子面）的距离 %.3f Å 当成了%s。'
                             % (a['step'], '间隙' if ask == 'gap' else '层厚')))
    if ask == 'gap':
        c.append(dict(rule='half_gap', value=a['gap'] / 2, plausibility=2, reason='从间隙中线量到一侧表面（半个间隙）。'))
    if ask == 'interlayer_spacing' and a['n'] != 2:
        c.append(dict(rule='two_layer_repeat', value=2 * a['spacing'], plausibility=2, reason='数成了两层的重复距离。'))
    decimals, tol, sep = 2, '0.005', '0.10'
    chosen, rejected, goal, rank = kit.choose_numeric(value, c, decimals=decimals, tolerance=tol, min_separation=sep,
                                                      seed=seed, context=spec['id'], lower=0,
                                                      target=spec.get('target_position'), distractor_separation='0.05')
    kit.require_rank(spec, goal, rank)
    options, audit = kit.label_numeric(value, chosen, decimals=decimals, unit='angstrom', seed=seed, context=spec['id'],
                                       correct_reason='沿 (%d %d %d) 法向：d = %.4f Å，每周期 %d 层；间隙 %.4f Å，层厚 %.4f Å，层间距 %.4f Å。'
                                       % (*a['hkl'], a['d'], a['n'], a['gap'], a['thickness'], a['spacing']))
    key = kit.validate_numeric(options, value, decimals=decimals, tolerance=tol, min_separation=sep, unit='angstrom',
                               distractor_separation='0.05')
    return dict(
        question=QUESTION % (spec['name'], *a['hkl'], ASKS[ask]), scope=spec['scope'],
        inputs=[dict(name=spec['id'] + '-cell.txt', format='fractional-cell-table', unit='fractional; a, b, c in angstrom',
                     text=text)],
        numeric=dict(value=kit.display(value, decimals), unit='angstrom', decimals=decimals, tolerance=tol),
        options=options, correct_label=key, option_audit=audit, excluded_candidates=rejected, rank=dict(target=goal, achieved=rank),
        checks=dict(ask=ask, hkl=list(a['hkl']), d_A=round(a['d'], 6), layers_per_period=a['n'], gap_A=round(a['gap'], 6),
                    thickness_A=round(a['thickness'], 6), spacing_A=round(a['spacing'], 6),
                    shortest_contact_A=round(a['contact'], 6), cell=cell.params, limits=LIMITS),
        scales=dict(input_nm=cell.longest / 10, reasoning_nm=a['spacing'] / 10, reasoning_definition='层间重复距离'),
        input_hashes={spec['asset']: digest})


def admissible(root, c):
    """True when the crystal is inorganic, small enough and has a unique stacking family (for the enumerator)."""
    from .cell import read_cif
    if c.get('source_kind') == 'xyz_cell':
        return False
    path = root / 'docs' / c['asset']
    atoms = read_cif(path)[1]
    if len(atoms) > MAX_ATOMS or has_hydrogen(path, atoms):
        return False
    cell, rows, _, _ = load(dict(asset=c['asset'], name=c['name']), root)
    try:
        analyse(cell, rows)
    except ValueError:
        return False
    return True
