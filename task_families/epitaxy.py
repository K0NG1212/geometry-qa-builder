"""Epitaxial substrate matching (spec: templates/family-specs/epitaxy_match.md).

epitaxy_match (design): a film crystal and the plane it is to be grown on; four candidate substrate crystals, each
with a surface plane. The answer is the substrate surface whose reduced 2D surface mesh (true translational
periodicity, centring included) matches the film's with the smallest mismatch, one mesh to one mesh, rotation in the
plane allowed. The distractors are the substrates that common misreadings would pick: the conventional-cell mesh
(centring ignored), the bulk lattice parameter a, the mesh lengths with the angle ignored, the interplanar spacing d.

Every number follows from the five tables as printed (cell parameters at the header's precision), like
polyhedron_angle. The independent checker (checkers/epitaxy.py) was written from the spec alone.
"""
import itertools
import math
import re
from functools import reduce

import numpy as np

from . import kit
from .cell import GeneralCell, general_table, read_cif
from .extinction import parse_table
from .polyhedra import shown_cell

VERSION = '0.1.0'
CENTRING_TOL = 1e-3          # fractional, per coordinate (spec 4.1)
ANGLE_TOL = 2.0              # degree: meshes compatible only within this (spec 4.4)
ANGLE_EDGE = 0.01            # degree: no option's angle difference this close to ANGLE_TOL (the checker refuses 1e-3)
MAX_MISMATCH = 0.10          # spec 5
MARGIN = 0.01                # spec 5: one percentage point over the runner-up
MAX_ATOMS = 80
PLANES = ((0, 0, 1), (0, 1, 0), (1, 0, 0), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1))
RANGE = 3                    # integer search range per axis for in-plane translations (low-index planes, small cells)
QUESTION = ('Table 1 lists every atom of one conventional cell of the film crystal {FILM}; tables 2–5 list every atom '
            'of one conventional cell of four candidate substrate crystals (cell parameters in the first line of each table). '
            'The film is to be grown with its ({h} {k} {l}) plane on the substrate surface. Each option names a substrate '
            'table and the plane of that substrate used as the surface (Miller indices of its conventional cell). For each '
            'crystal use its true translational periodicity: every lattice translation of the structure, including '
            'centring translations. The surface mesh of a plane is its two-dimensional lattice of translations, in reduced '
            'form (the two shortest non-parallel translations in the plane; mesh angle taken between 60\xb0 and 90\xb0). '
            'A film mesh and a substrate mesh are compatible only if their mesh angles differ by at most 2\xb0; their '
            'mismatch is then the larger of |s₁ − f₁|/f₁ and |s₂ − f₂|/f₂, where '
            'f₁ ≤ f₂ and s₁ ≤ s₂ are the two mesh lengths of film and substrate. Meshes are '
            'compared one to one (no supercells), and the film may be rotated within the plane. Which substrate surface '
            'gives the smallest mismatch?')
LIMITS = ('只比几何网格：一对一、不考虑超胞重合（√3×√3 等）、热膨胀、界面化学、表面重构与终止面；「失配最小」是题面定义下的几何判断，'
          '不等于真实生长一定成功。')
MISREADINGS = (
    ('conventional_cell_mesh', 3, '忘了带心平移，用常规晶胞的面内格子算网格'),
    ('bulk_lattice_parameter', 3, '不看晶面，直接比体相晶格常数 a'),
    ('ignore_mesh_angle', 2, '只比两条边长，不管网格角是否相容'),
    ('d_spacing_match', 2, '拿晶面间距 d 当面内周期来比'),
)


class Crystal:
    """One table as the student reads it, with the derived lattice data the family needs."""

    def __init__(self, root, asset, name):
        path = root / 'docs' / asset
        params, atoms = read_cif(path)
        self.text = general_table(GeneralCell(**params), atoms, name)
        self.rows = parse_table(self.text)
        self.cell = shown_cell(params)
        self.digest = kit.sha256(path.read_bytes())
        self.asset, self.name = asset, name
        self.centring = centring(self.rows)
        self.composition = composition(self.rows)
        self._meshes = {}

    def mesh(self, hkl, conventional=False):
        key = (tuple(hkl), conventional)
        if key not in self._meshes:
            self._meshes[key] = plane_mesh(self.cell, [] if conventional else self.centring, hkl)
        return self._meshes[key]


def has_hydrogen(path, atoms):
    """H in the atom sites or in _chemical_formula_sum: many organic CIFs omit the H positions (ravatite C14H10,
    isotactic polypropylene), so the atom list alone does not tell a molecular crystal from an inorganic one."""
    if any(e == 'H' for e, _ in atoms):
        return True
    m = re.search(r'^_chemical_formula_sum\s+(.+)$', path.read_text(encoding='utf-8'), re.M)
    return bool(m and re.search(r"(^|[\s'\"])H\d*([\s'\"]|$)", m.group(1)))


def composition(rows):
    counts = {}
    for e, _ in rows:
        counts[e] = counts.get(e, 0) + 1
    g = reduce(math.gcd, counts.values())
    return tuple(sorted((e, n // g) for e, n in counts.items()))


def centring(rows):
    """Fractional translations t (mod 1, non-zero) that carry every atom onto an atom of the same element (spec 4.1)."""
    by = {}
    for e, f in rows:
        by.setdefault(e, []).append(f)
    arrays = {e: np.array(v, dtype=float) for e, v in by.items()}
    el = min(arrays, key=lambda e: (len(arrays[e]), e))
    f0 = arrays[el][0]
    found = []
    for f in arrays[el]:
        t = (f - f0) % 1.0
        t[np.abs(t - 1) < CENTRING_TOL] = 0.0
        if np.all(np.abs(t) < CENTRING_TOL):
            continue
        if all(_maps_onto(A, t) for A in arrays.values()):
            found.append([float(x) for x in t])
    return sorted(found)


def _maps_onto(A, t):
    shifted = (A + t) % 1.0
    d = np.abs(shifted[:, None, :] - A[None, :, :])
    d = np.minimum(d, 1 - d)
    return bool(np.all((d.max(axis=2) < CENTRING_TOL).any(axis=1)))


def plane_mesh(cell, cent, hkl):
    """(f1, f2, gamma, u, w): reduced 2D mesh of the lattice translations lying in plane (hkl) (spec 4.2-4.3)."""
    L = np.array(cell.vectors)
    shifts = [np.zeros(3)] + [np.array(t) for t in cent]
    n = np.array(list(itertools.product(range(-RANGE, RANGE + 1), repeat=3)), dtype=float)
    frac = np.concatenate([n + s for s in shifts])
    frac = frac[np.abs(frac @ np.array(hkl, dtype=float)) < 1e-9]
    cart = frac @ L
    length = np.linalg.norm(cart, axis=1)
    keep = length > 1e-9
    cart, length = cart[keep], length[keep]
    order = np.lexsort((cart[:, 2], cart[:, 1], cart[:, 0], np.round(length, 9)))
    cart, length = cart[order], length[order]
    u = cart[0]
    w = next(v for v in cart[1:] if np.linalg.norm(np.cross(u, v)) > 1e-6 * np.linalg.norm(v) * np.linalg.norm(u))
    for _ in range(100):                                      # Lagrange-Gauss reduction
        if np.dot(w, w) < np.dot(u, u):
            u, w = w, u
        m = round(float(np.dot(u, w) / np.dot(u, u)))
        if m == 0:
            break
        w = w - m * u
    f1, f2 = sorted((float(np.linalg.norm(u)), float(np.linalg.norm(w))))
    g = math.degrees(math.acos(min(1.0, abs(float(np.dot(u, w))) / (float(np.linalg.norm(u)) * float(np.linalg.norm(w))))))
    return f1, f2, g


def mismatch(film, sub, ignore_angle=False):
    if not ignore_angle and abs(film[2] - sub[2]) > ANGLE_TOL:
        return math.inf
    return max(abs(sub[0] - film[0]) / film[0], abs(sub[1] - film[1]) / film[1])


def show(hkl):
    return '(%d %d %d)' % tuple(hkl)


def scores(film, fplane, subs):
    """Per candidate (crystal, plane): the true mismatch and the value each misreading would minimise."""
    fm, fc = film.mesh(fplane), film.mesh(fplane, conventional=True)
    fd, fa = film.cell.d(fplane), film.cell.params['a']
    out = []
    for crystal, plane in subs:
        sm = crystal.mesh(plane)
        out.append(dict(true=mismatch(fm, sm), mesh=sm,
                        conventional_cell_mesh=mismatch(fc, crystal.mesh(plane, conventional=True)),
                        bulk_lattice_parameter=abs(crystal.cell.params['a'] - fa) / fa,
                        ignore_mesh_angle=mismatch(fm, sm, ignore_angle=True),
                        d_spacing_match=abs(crystal.cell.d(plane) - fd) / fd))
    return fm, out


def build(spec, root, seed):
    film = Crystal(root, spec['asset'], spec['name'])
    fplane = tuple(spec['plane'])
    subs = [(Crystal(root, c['asset'], c['name']), tuple(c['plane'])) for c in spec['candidates']]
    if len(subs) != 4:
        raise ValueError('Exactly four substrate candidates required')
    if max(len(c.rows) for c in [film] + [s for s, _ in subs]) > MAX_ATOMS:
        raise ValueError('A cell holds more than %d atoms' % MAX_ATOMS)
    comps = [film.composition] + [s.composition for s, _ in subs]
    if len(set(comps)) != 5:
        raise ValueError('Substrates must be four different compounds, all different from the film')
    fm, sc = scores(film, fplane, subs)
    near = [i for i in range(4) if abs(abs(fm[2] - sc[i]['mesh'][2]) - ANGLE_TOL) < ANGLE_EDGE]
    if near:
        raise ValueError('A mesh-angle difference lies within %g degree of the %g degree compatibility limit' % (ANGLE_EDGE, ANGLE_TOL))
    ranked = sorted(range(4), key=lambda i: sc[i]['true'])
    best, runner = ranked[0], ranked[1]
    if sc[best]['true'] > MAX_MISMATCH:
        raise ValueError('Best mismatch %.4f exceeds %.2f' % (sc[best]['true'], MAX_MISMATCH))
    if sc[runner]['true'] - sc[best]['true'] < MARGIN:
        raise ValueError('Runner-up within %.1f percentage point of the answer' % (100 * MARGIN))
    # Which misreading would pick each wrong option (the first, in MISREADINGS order, under which it is the unique winner).
    why = {}
    for rule, plaus, note in MISREADINGS:
        vals = [sc[i][rule] for i in range(4)]
        low = min(vals)
        # A misreading only explains a wrong option it would make look good: its own value must be within MAX_MISMATCH
        # (probe runs/enum-epitaxy-v02 had a conventional-cell "winner" at 131%, which no one would pick).
        if low > MAX_MISMATCH or sum(1 for v in vals if abs(v - low) < 1e-9) != 1:
            continue
        pick = vals.index(low)
        if pick != best and pick not in why:
            why[pick] = (rule, '%s时它最好（%.2f%%）。' % (note, 100 * low), plaus)
    if len(why) < 2:
        raise ValueError('Fewer than two wrong options are picked by a registered misreading')
    for i in range(4):
        if i != best and i not in why:
            m = sc[i]['true']
            why[i] = ('runner_up' if i == runner else 'larger_mismatch',
                      ('网格角不相容。' if math.isinf(m) else '失配 %.2f%%，比答案大。' % (100 * m)), 2)
    # Table numbers 2-5 follow the candidates' sorted COD numbers, so they carry no information about the answer.
    tables = {i: n + 2 for n, i in enumerate(sorted(range(4), key=lambda i: spec['candidates'][i]['cod']))}
    label = lambda i: 'Table %d: %s, %s' % (tables[i], spec['candidates'][i]['name'], show(subs[i][1]))
    others = [(why[i][0], label(i), why[i][1], why[i][2]) for i in range(4) if i != best]
    order = kit.place(('correct', label(best), '真实平移格网格 %.4f / %.4f Å、%.2f°，失配 %.2f%%，最小。'
                       % (sc[best]['mesh'][0], sc[best]['mesh'][1], sc[best]['mesh'][2], 100 * sc[best]['true']), 3),
                      others, spec.get('target_position'), seed, spec['id'], key=lambda p: p[0])
    options = [dict(label=l, value=p[1]) for l, p in zip(kit.LABELS, order)]
    key = kit.validate_verdicts(options, [p[0] == 'correct' for p in order])
    audit = [dict(label=l, value=p[1], rule=p[0], reason=p[2], is_correct=p[0] == 'correct') for l, p in zip(kit.LABELS, order)]
    h, k, l = fplane
    question = QUESTION.replace('{FILM}', spec['name']).replace('{h} {k} {l}', '%d %d %d' % (h, k, l))
    inputs = [dict(name=spec['id'] + '-film.txt', format='fractional-cell-table', unit='fractional; a, b, c in angstrom',
                   text=film.text)]
    for i in sorted(range(4), key=lambda i: tables[i]):
        inputs.append(dict(name='%s-substrate-%d.txt' % (spec['id'], tables[i]), format='fractional-cell-table',
                           unit='fractional; a, b, c in angstrom', text=subs[i][0].text))
    hashes = {film.asset: film.digest}
    hashes.update({s.asset: s.digest for s, _ in subs})
    checks = dict(film_mesh=[round(x, 6) for x in fm], film_centring=film.centring, film_plane=show(fplane),
                  candidates=[dict(table=tables[i], name=spec['candidates'][i]['name'], plane=show(subs[i][1]),
                                   mesh=[round(x, 6) for x in sc[i]['mesh']], centring=subs[i][0].centring,
                                   mismatch=None if math.isinf(sc[i]['true']) else round(sc[i]['true'], 6),
                                   **{r: (None if math.isinf(sc[i][r]) else round(sc[i][r], 6)) for r, _, _ in MISREADINGS})
                              for i in range(4)],
                  margin=round(sc[runner]['true'] - sc[best]['true'], 6) if not math.isinf(sc[runner]['true']) else None,
                  limits=LIMITS)
    longest = max(c.cell.longest for c in [film] + [s for s, _ in subs])
    return dict(question=question, scope=spec['scope'], inputs=inputs, numeric=None, options=options, correct_label=key,
                option_audit=audit, excluded_candidates=[], rank=None, checks=checks,
                scales=dict(input_nm=longest / 10, reasoning_nm=max(fm[0], fm[1]) / 10,
                            reasoning_definition='薄膜表面网格的较长边'),
                input_hashes=hashes)


# ------------------------------------------------------------------ enumeration support
_CACHE = {}


def crystal(root, c):
    if c['asset'] not in _CACHE:
        _CACHE[c['asset']] = Crystal(root, c['asset'], c['name'])
    return _CACHE[c['asset']]


def candidate_sets(root, film_c, pool):
    """For each distinct film plane, the four substrate candidates: the true best, then the winners of the registered
    misreadings, then runners-up by the true rule; one compound per option. Yields (plane, [candidate dicts])."""
    film = crystal(root, film_c)
    seen = set()
    for fplane in PLANES:
        key = tuple(round(x, 4) for x in film.mesh(fplane))
        if key in seen:
            continue
        seen.add(key)
        subs = [(c, crystal(root, c), plane) for c in pool if crystal(root, c).composition != film.composition
                for plane in PLANES]
        if not subs:
            continue
        _, sc = scores(film, fplane, [(x, p) for _, x, p in subs])
        rows = [dict(c=c, plane=p, comp=x.composition, **s) for (c, x, p), s in zip(subs, sc)]
        chosen, comps = [], set()

        def take(row):
            if row['comp'] not in comps:
                comps.add(row['comp'])
                chosen.append(row)

        best = min(rows, key=lambda r: (r['true'], r['c']['cod'], r['plane']))
        if best['true'] > MAX_MISMATCH:
            continue
        take(best)
        for rule, _, _ in MISREADINGS:
            if len(chosen) == 4:
                break
            winner = min(rows, key=lambda r: (r[rule], r['c']['cod'], r['plane']))
            if winner[rule] <= MAX_MISMATCH:
                take(winner)                       # only the misreading's own winner; skipped if that compound is in
        for r in sorted(rows, key=lambda r: (r['true'], r['c']['cod'], r['plane'])):
            if len(chosen) == 4:
                break
            take(r)
        if len(chosen) == 4:
            yield fplane, [dict(cod=r['c']['cod'], asset=r['c']['asset'], name=r['c']['name'], plane=list(r['plane']))
                           for r in chosen]
