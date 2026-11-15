"""Polyhedral linkage (spec: templates/family-specs/polyhedral_linkage.md).

polyhedral_linkage (perception): around a named cation of an infinite crystal, count the other polyhedra of the same
cation that share one vertex (corner), two (edge) or three or more (face) with its coordination polyhedron. Polyhedra
follow polyhedron_angle's first-shell rule (every partner within 1.2 x the shortest distance, no partner in the
(1.15, 1.30) x d1 band). Textbook cases: rutile TiO6 8 corners + 2 edges, corundum AlO6 9 + 3 + 1 face, perovskite
TiO6 6 corners. Wrong options are the counts a real misreading gives: no periodic images, an edge counted as two
corners, the second shell included, a face taken for edges.

The independent checker (checkers/linkage.py) was written from the spec alone.
"""
import itertools

import numpy as np

from . import kit
from .epitaxy import composition
from .polyhedra import BAND, FACTOR, SHELL_TOL, environment, first_distance, image_range, load, neighbours

VERSION = '0.1.0'
MAX_ATOMS = 120
REACH = 10.0                 # angstrom: periodic images searched for linked polyhedra
ANIONS = ('N', 'O', 'F', 'P', 'S', 'Cl', 'As', 'Se', 'Br', 'Te', 'I')
QUESTION = ('The table lists every atom of one conventional cell of {NAME} (cell parameters in the first line of the '
            'table). Treat the crystal as infinite and periodic. For every {X} atom, its coordination polyhedron has as '
            'vertices all {P} atoms (periodic images included) within 1.2 times that atom\'s shortest {X}–{P} '
            'distance. Consider the {X} atom in row {ROW} of the table. Two {X} polyhedra are linked when they share at '
            'least one vertex (the same {P} atom, same periodic image): through a corner if they share exactly one '
            'vertex, an edge if exactly two, a face if three or more. Count the other {X} polyhedra (periodic images of '
            'the same {X} atom included) linked to the polyhedron of this atom through a corner, through an edge and '
            'through a face. Which counts are right?')
LIMITS = '多面体按几何的第一配位层规则（1.2 · d₁）划定，不按键价；只数同种阳离子之间的连接；理想晶胞、完全占位。'
MISREADINGS = (     # (rule, plausibility, note); spec 6 order
    ('no_periodic_images', 3, '没考虑周期像，只用表里的原子'),
    ('edge_as_two_corners', 3, '把每个共边数成两个共角'),
    ('second_shell', 2, '把第二配位层也算进多面体'),
    ('face_as_edges', 2, '把共面当成共边'),
    ('shared_vertices_as_corners', 2, '数的是共用顶点总数，不是相邻多面体数'),
    ('corners_edges_swapped', 1, '把共角数和共边数对调'),
)


def show(counts):
    c, e, f = counts
    return '%d through a corner, %d through an edge, %d through a face' % (c, e, f)


def vkey(g):
    return tuple(int(round(x * 1e6)) for x in g)


class Crystal:
    def __init__(self, root, asset, name):
        self.cell, self.rows, self.text, self.digest = load(dict(asset=asset, name=name), root)
        if len(self.rows) > MAX_ATOMS:
            raise ValueError('More than %d atoms' % MAX_ATOMS)
        self.elements = sorted({e for e, _ in self.rows})
        self._poly = {}

    def partner(self, X):
        """The first-shell element P of every X atom (spec 5.2), or ValueError."""
        if X in ANIONS:
            raise ValueError('%s is an anion' % X)
        found = set()
        for i, (e, _) in enumerate(self.rows):
            if e != X:
                continue
            d = {p: first_distance(self.cell, self.rows, i, p) for p in self.elements}
            near = min(d.values())
            shell = [p for p in self.elements if d[p] - near <= SHELL_TOL]
            if len(shell) != 1:
                raise ValueError('%s atom %d has %d first-shell elements' % (X, i + 1, len(shell)))
            found.add(shell[0])
        if len(found) != 1 or next(iter(found)) not in ANIONS:
            raise ValueError('First-shell element of %s is not one anion: %s' % (X, sorted(found)))
        return found.pop()

    def polyhedra(self, X, P, wide=False):
        """{row index: frozenset of vertex keys} for every X atom (spec 4.1), wide = second_shell misreading."""
        k = (X, P, wide)
        if k not in self._poly:
            out = {}
            for i, (e, _) in enumerate(self.rows):
                if e != X:
                    continue
                env = environment(self.cell, self.rows, i, P)
                if env['in_band']:
                    raise ValueError('%s atom %d: a %s atom lies between %.2f and %.2f d1' % (X, i + 1, P, *BAND))
                if len(env['vertices']) < 3:
                    raise ValueError('%s atom %d has fewer than three vertices' % (X, i + 1))
                if wide:
                    if env['next'] is None:
                        raise ValueError('No second shell within reach')
                    verts = [x for x in env['around'] if x[0] <= env['next'] + SHELL_TOL]
                else:
                    verts = env['vertices']
                out[i] = frozenset(vkey(g) for _, _, g in verts)
            self._poly[k] = out
        return self._poly[k]


def linkage(cell, polys, centre, shifts=None):
    """(corners, edges, faces) for the polyhedron of `centre` against every other polyhedron image (spec 4.2-4.4)."""
    mine = polys[centre]
    if shifts is None:                        # vertices lie within ~4 A, so linked centres within REACH of each other
        shifts = list(itertools.product(*image_range(cell, REACH)))
    counts = [0, 0, 0]
    for j, verts in polys.items():
        for s in shifts:
            if j == centre and not any(s):
                continue
            moved = {(v[0] + s[0] * 1000000, v[1] + s[1] * 1000000, v[2] + s[2] * 1000000) for v in verts}
            n = len(mine & moved)
            if n:
                counts[min(n, 3) - 1] += 1
    return tuple(counts)


def linked_span(cell, polys, centre, shifts=None):
    """Reasoning extent in nm: the largest distance between two vertices of the centre polyhedron and of every
    polyhedron image linked to it (the same images linkage() counts)."""
    mine = polys[centre]
    if shifts is None:
        shifts = list(itertools.product(*image_range(cell, REACH)))
    keys = set(mine)
    for j, verts in polys.items():
        for s in shifts:
            if j == centre and not any(s):
                continue
            moved = {(v[0] + s[0] * 1000000, v[1] + s[1] * 1000000, v[2] + s[2] * 1000000) for v in verts}
            if mine & moved:
                keys |= moved
    lattice = np.array(cell.vectors)
    points = [tuple(float(x) for x in (np.array(k, dtype=float) / 1e6) @ lattice) for k in sorted(keys)]
    return kit.dmax(points) / 10


def in_cell_linkage(cr, X, P, centre):
    """no_periodic_images: polyhedra from table atoms only (d1 searched in the table too), neighbours in the table."""
    polys = {}
    for i, (e, _) in enumerate(cr.rows):
        if e != X:
            continue
        inside = neighbours(cr.cell, cr.rows, i, P, float('inf'), images=False)
        if not inside:
            return None
        polys[i] = frozenset(vkey(g) for d, _, g in inside if d <= FACTOR * inside[0][0])
    return linkage(cr.cell, polys, centre, shifts=[(0, 0, 0)])


def answer(cr, X, row):
    P = cr.partner(X)
    polys = cr.polyhedra(X, P)
    centre = row - 1
    if centre not in polys:
        raise ValueError('Row %d is not an %s atom' % (row, X))
    counts = linkage(cr.cell, polys, centre)
    if sum(counts) == 0:
        raise ValueError('The polyhedron has no linked neighbour')
    return P, polys, counts


def misread(cr, X, P, row, truth):
    c, e, f = truth
    out = {}
    nip = in_cell_linkage(cr, X, P, row - 1)
    if nip is not None:
        out['no_periodic_images'] = nip
    if e:
        out['edge_as_two_corners'] = (c + 2 * e, 0, f)
    try:
        out['second_shell'] = linkage(cr.cell, cr.polyhedra(X, P, wide=True), row - 1)
    except ValueError:
        pass
    if f:
        out['face_as_edges'] = (c, e + f, 0)
    out['shared_vertices_as_corners'] = (c + 2 * e + 3 * f, 0, 0)
    out['corners_edges_swapped'] = (e, c, f)
    return out


def build(spec, root, seed):
    cr = Crystal(root, spec['asset'], spec['name'])
    if 'H' in cr.elements:
        raise ValueError('Table contains H')
    X, row = spec['centre'], spec['row']
    P, polys, truth = answer(cr, X, row)
    wrong = misread(cr, X, P, row, truth)
    others, used = [], {truth}
    for rule, plaus, note in MISREADINGS:
        if rule not in wrong or len(others) == 3 or wrong[rule] in used:
            continue
        used.add(wrong[rule])
        others.append((rule, show(wrong[rule]), '%s，得 %s。' % (note, show(wrong[rule])), plaus))
    if len(others) < 3 or sum(1 for o in others if o[3] >= 2) < 2:
        raise ValueError('Fewer than three distinct wrong counts, or fewer than two plausible ones')
    order = kit.place(('correct', show(truth), '按题面规则（含周期像）：%s。' % show(truth), 3), others,
                      spec.get('target_position'), seed, spec['id'], key=lambda p: p[1])
    options = [dict(label=l, value=p[1]) for l, p in zip(kit.LABELS, order)]
    key = kit.validate_verdicts(options, [p[0] == 'correct' for p in order])
    audit = [dict(label=l, value=p[1], rule=p[0], reason=p[2], is_correct=p[0] == 'correct')
             for l, p in zip(kit.LABELS, order)]
    x, y, z = cr.rows[row - 1][1]
    question = (QUESTION.replace('{NAME}', spec['name']).replace('{X}', X).replace('{P}', P).replace('{ROW}', str(row)))
    return dict(question=question, scope=spec['scope'],
                inputs=[dict(name=spec['id'] + '-cell.txt', format='fractional-cell-table',
                             unit='fractional; a, b, c in angstrom', text=cr.text)],
                numeric=None, options=options, correct_label=key, option_audit=audit, excluded_candidates=[], rank=None,
                checks=dict(centre=X, partner=P, row=row, coordination=len(polys[row - 1]), counts=list(truth),
                            misreadings={k: list(v) for k, v in wrong.items()}, limits=LIMITS),
                scales=dict(input_nm=cr.cell.longest / 10, reasoning_nm=linked_span(cr.cell, polys, row - 1),
                            reasoning_definition='中心多面体与全部相连多面体（含周期像）的顶点最大间距'),
                input_hashes={spec['asset']: cr.digest})


# ------------------------------------------------------------------ enumeration support
def isotype(cr):
    p = cr.cell.params
    return (tuple(sorted(n for _, n in composition(cr.rows))), len(cr.rows), round(p['b'] / p['a'], 2),
            round(p['c'] / p['a'], 2), round(p['alpha']), round(p['beta']), round(p['gamma']))


_PLAN = {}


def plan(root, crystals):
    """{cod: [(X, row)]} per spec 7: distinct answers per cation, isotypes kept once (lowest COD). Cached per root."""
    if root in _PLAN:
        return _PLAN[root]
    from .cell import read_cif
    from .epitaxy import has_hydrogen
    seen, out = set(), {}
    for c in sorted(crystals, key=lambda c: int(c['cod'])):
        if c.get('source_kind') == 'xyz_cell':
            continue
        path = root / 'docs' / c['asset']
        atoms = read_cif(path)[1]
        if len(atoms) > MAX_ATOMS or has_hydrogen(path, atoms):
            continue
        cr = Crystal(root, c['asset'], c['name'])
        for X in cr.elements:
            try:
                P = cr.partner(X)
                polys = cr.polyhedra(X, P)
            except ValueError:
                continue
            answers = set()
            for i in sorted(polys):
                counts = linkage(cr.cell, polys, i)
                if sum(counts) == 0 or counts in answers:
                    continue
                answers.add(counts)
                k = (isotype(cr), len(polys[i]), counts)
                if k in seen:
                    continue
                seen.add(k)
                out.setdefault(c['cod'], []).append((X, i + 1))
    _PLAN[root] = out
    return out
