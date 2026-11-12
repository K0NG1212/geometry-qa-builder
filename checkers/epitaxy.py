"""Independent checker for `epitaxy_match` (spec: templates/family-specs/epitaxy_match.md).
No generation code is imported; the film plane is read from the question text, the substrate planes
from the options, and every structure from its table (confirmed against its own CIF expansion).

Method (exact lattice algebra instead of enumerating translation vectors):
  - centring translations: candidates are the differences of one element's sites, kept when every atom
    maps onto a same-element atom within 1e-3 per coordinate; they are snapped to multiples of 1/m
    (m = order of the translation group) and the set is checked to be a group;
  - translation lattice: integer Hermite normal form of {m e_i} + {m t} gives a basis B / m;
  - in-plane lattice: the integer kernel of x -> x.(B h) is read off a unimodular column reduction
    (extended Euclid on the three integers), so its two vectors span every in-plane translation;
  - Lagrange-Gauss reduction of that 2D basis with lengths and angles from the metric tensor G.
"""
import math
import re
from fractions import Fraction
from functools import reduce
from math import gcd

import numpy as np

from .common import need, verify_hashes, LABELS, CheckError
from . import cells

# Spec section 2, verbatim (one line, single spaces): U+2013 en dash, U+2081/U+2082 subscripts,
# U+2212 minus, U+2264 less-or-equal, U+00B0 degree sign.
_TEMPLATE_TEXT = (
    'Table 1 lists every atom of one conventional cell of the film crystal {FILM}; tables 2–5 list every atom of one'
    ' conventional cell of four candidate substrate crystals (cell parameters in the first line of each table).'
    ' The film is to be grown with its ({H} {K} {L}) plane on the substrate surface. Each option names a substrate table'
    ' and the plane of that substrate used as the surface (Miller indices of its conventional cell). For each crystal use'
    ' its true translational periodicity: every lattice translation of the structure, including centring translations.'
    ' The surface mesh of a plane is its two-dimensional lattice of translations, in reduced form (the two shortest'
    ' non-parallel translations in the plane; mesh angle taken between 60° and 90°). A film mesh and a substrate mesh are'
    ' compatible only if their mesh angles differ by at most 2°; their mismatch is then the larger of |s₁ − f₁|/f₁ and'
    ' |s₂ − f₂|/f₂, where f₁ ≤ f₂ and s₁ ≤ s₂ are the two mesh lengths of film and substrate. Meshes are compared one to'
    ' one (no supercells), and the film may be rotated within the plane. Which substrate surface gives the smallest mismatch?')
_INT = r'(-?\d+)'
TEMPLATE = re.compile(re.escape(_TEMPLATE_TEXT)
                      .replace(re.escape('{FILM}'), r'(?P<film>.+)')
                      .replace(re.escape('{H}'), _INT).replace(re.escape('{K}'), _INT).replace(re.escape('{L}'), _INT))
SPECIAL = ('–', '₁', '₂', '−', '≤', '°')
TABLE_HEAD = re.compile(r'(?P<name>.+); cell a = \d+\.\d{5} b = \d+\.\d{5} c = \d+\.\d{5} angstrom,'
                        r' alpha = \d+\.\d{3} beta = \d+\.\d{3} gamma = \d+\.\d{3} degree;'
                        r' (?P<n>\d+) atoms; element x y z \(fractional\)')
OPTION = re.compile(r'Table (?P<n>[2-5]): (?P<name>.+), \((-?\d+) (-?\d+) (-?\d+)\)')
COORD_TOL = 1e-3          # spec 4.1, per fractional coordinate, modulo 1
ANGLE_LIMIT = 2.0         # degrees, spec 4.4
ANGLE_GUARD = 1e-3        # degrees: a mesh-angle difference this close to 2° is not decidable from the printed cell
MAX_MISMATCH, MIN_MARGIN, MAX_ATOMS = 0.10, 0.01, 80


# ------------------------------------------------------------------ translation lattice
def _circ(a, b):
    d = abs(a - b) % 1.0
    return min(d, 1.0 - d)


def _maps_onto(rows, t):
    return all(any(e == s and all(_circ(x + dx, y) <= COORD_TOL for x, dx, y in zip(f, t, g)) for s, g in rows)
               for e, f in rows)


def centring(rows):
    """Nonzero centring translations (as Fractions mod 1) and the group order m."""
    counts = {}
    for e, _ in rows:
        counts[e] = counts.get(e, 0) + 1
    probe = min(counts, key=lambda e: (counts[e], e))
    sites = [f for e, f in rows if e == probe]
    found = []
    for g in sites[1:]:
        t = [(y - x) % 1.0 for x, y in zip(sites[0], g)]
        if all(min(v, 1.0 - v) <= COORD_TOL for v in t):
            continue                                   # a duplicate of the reference site, not a translation
        if _maps_onto(rows, t):
            found.append(t)
    m = len(found) + 1
    exact = set()
    for t in found:
        snapped = tuple(Fraction(round(v * m) % m, m) for v in t)
        need(all(_circ(v, float(s)) <= COORD_TOL for v, s in zip(t, snapped)),
             'Centring translation %s is not a multiple of 1/%d' % (['%.4f' % v for v in t], m))
        need(any(snapped), 'Centring translation snapped to zero')
        exact.add(snapped)
    need(len(exact) == len(found), 'Centring translations coincide after snapping to 1/%d' % m)
    group = exact | {(Fraction(0),) * 3}
    need(all(tuple((x + y) % 1 for x, y in zip(a, b)) in group for a in group for b in group),
         'Centring translations within the 1e-3 tolerance do not form a group')
    return sorted(exact), m


def _hnf_rows(gens):
    """Row-style Hermite reduction of integer generators; returns the 3 nonzero basis rows."""
    rows = [list(r) for r in gens]
    basis = []
    for col in range(3):
        while True:
            live = [r for r in rows if r[col] != 0]
            if len(live) <= 1:
                break
            pivot = min(live, key=lambda r: abs(r[col]))
            for r in live:
                if r is not pivot:
                    q = r[col] // pivot[col]
                    for j in range(3):
                        r[j] -= q * pivot[j]
        live = [r for r in rows if r[col] != 0]
        need(len(live) == 1, 'Translation lattice is not three-dimensional')
        basis.append(live[0])
        rows = [r for r in rows if r is not live[0]]
    need(all(not any(r) for r in rows), 'Hermite reduction left a nonzero row')
    return basis


def translation_basis(rows):
    """Integer basis B (rows) and denominator m: lattice = Z^3 B / m."""
    ts, m = centring(rows)
    gens = [[m if i == j else 0 for j in range(3)] for i in range(3)]
    gens += [[int(x * m) for x in t] for t in ts]
    B = _hnf_rows(gens)
    det = round(abs(np.linalg.det(np.array(B, dtype=float))))
    need(det * (len(ts) + 1) == m ** 3, 'Lattice index %d differs from the number of centring translations + 1' % (m ** 3 // max(det, 1)))
    return B, m, ts


def plane_basis(B, hkl):
    """Two integer vectors (numerators over m, fractional coordinates) spanning the in-plane translations."""
    n = [sum(b * h for b, h in zip(row, hkl)) for row in B]
    U = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]            # columns are coefficient vectors; invariant n_now = n U
    cur = n[:]
    while sum(1 for v in cur if v) > 1:
        i = min((k for k in range(3) if cur[k]), key=lambda k: abs(cur[k]))
        for j in range(3):
            if j != i and cur[j]:
                q = cur[j] // cur[i]
                cur[j] -= q * cur[i]
                for r in range(3):
                    U[r][j] -= q * U[r][i]
    keep = [j for j in range(3) if cur[j] == 0]
    need(len(keep) == 2, 'Plane %s does not cut the lattice' % (hkl,))
    out = []
    for j in keep:
        x = [U[r][j] for r in range(3)]
        out.append([sum(x[r] * B[r][c] for r in range(3)) for c in range(3)])
    for v in out:
        need(sum(a * h for a, h in zip(v, hkl)) == 0, 'Kernel vector not in the plane')
    return out


def gauss(G, u, w, m):
    """Lagrange-Gauss reduction of an integer 2D basis (numerators over m); returns (f1, f2, angle, u, w)."""
    def ip(a, b):
        return float(np.array(a, dtype=float) @ G @ np.array(b, dtype=float)) / (m * m)
    for _ in range(10000):
        if ip(u, u) > ip(w, w):
            u, w = w, u
        mu = round(ip(u, w) / ip(u, u))
        if mu == 0:
            break
        w = [b - mu * a for a, b in zip(u, w)]
    else:
        raise CheckError('Gauss reduction did not terminate')
    f1, f2 = math.sqrt(ip(u, u)), math.sqrt(ip(w, w))
    cosine = abs(ip(u, w)) / (f1 * f2)
    angle = math.degrees(math.acos(min(1.0, cosine)))
    need(60.0 - 1e-6 <= angle <= 90.0 + 1e-9, 'Reduced mesh angle %.4f° outside 60–90°' % angle)
    return f1, f2, angle, u, w


def mesh(params, rows, hkl, lattice):
    B, m, _ = lattice
    u, w = plane_basis(B, hkl)
    f1, f2, angle, u, w = gauss(cells.metric(params), u, w, m)
    frac = lambda v: ' '.join(str(Fraction(x, m)) for x in v)
    return dict(lengths_A=[round(f1, 6), round(f2, 6)], angle_deg=round(angle, 4), u=frac(u), w=frac(w)), (f1, f2, angle)


def mismatch(film, sub):
    f1, f2, gf = film
    s1, s2, gs = sub
    d = abs(gf - gs)
    need(abs(d - ANGLE_LIMIT) > ANGLE_GUARD, 'Mesh-angle difference %.5f° within %.0e° of the 2° limit' % (d, ANGLE_GUARD))
    if d > ANGLE_LIMIT:
        return math.inf
    return max(abs(s1 - f1) / f1, abs(s2 - f2) / f2)


# ------------------------------------------------------------------ packet
def _composition(rows):
    counts = {}
    for e, _ in rows:
        counts[e] = counts.get(e, 0) + 1
    g = reduce(gcd, counts.values())
    return tuple(sorted((e, n // g) for e, n in counts.items()))


def _read_table(text, label):
    head = TABLE_HEAD.fullmatch(text.splitlines()[0].strip())
    need(head is not None, '%s header does not follow the six-parameter format (spec section 3)' % label)
    params, rows = cells.parse_table(text)
    need(params is not None, '%s lacks the six-parameter cell header' % label)
    need(len(rows) == int(head.group('n')), '%s header atom count differs from its rows' % label)
    need(len(rows) <= MAX_ATOMS, '%s has %d atoms (> %d)' % (label, len(rows), MAX_ATOMS))
    need(all(len(f) == 3 and all(0 <= x < 1 for x in f) for _, f in rows), '%s has fractional coordinates outside [0,1)' % label)
    return head.group('name'), params, rows


def _hkl(groups, what):
    hkl = tuple(int(x) for x in groups)
    need(any(hkl), '%s plane (0 0 0) is not a plane' % what)
    return hkl


def epitaxy_match(packet, key):
    q = packet['question'].strip()
    m = TEMPLATE.fullmatch(q)
    need(m is not None, 'Question does not match the epitaxy_match template (spec section 2)')
    need(all(c in q for c in SPECIAL), 'Question lacks a required special character (– ₁ ₂ − ≤ °)')
    film_name = m.group('film')
    film_hkl = _hkl(m.groups()[1:4], 'Film')
    need(key.get('numeric_answer') is None, 'Categorical family: numeric_answer must be None')
    need(key['correct_label'] in LABELS, 'Key label not one of A-D')

    # Inputs: exactly one film table and substrate tables 2..5 with a common id prefix.
    inputs = packet['inputs']
    need(len(inputs) == 5 and all(i['format'] == 'fractional-cell-table' for i in inputs),
         'Need exactly five fractional-cell-table inputs')
    slots = {}
    for i in inputs:
        n = re.fullmatch(r'(?P<id>.+)-(?:film|substrate-(?P<n>[2-5]))\.txt', i['name'])
        need(n is not None, 'Unexpected input name %s' % i['name'])
        slot = int(n.group('n')) if n.group('n') else 1
        need(slot not in slots, 'Two inputs for table %d' % slot)
        slots[slot] = (n.group('id'), i['text'])
    need(sorted(slots) == [1, 2, 3, 4, 5], 'Inputs must be one film and substrate tables 2-5')
    need(len({v[0] for v in slots.values()}) == 1, 'Input names do not share one id prefix')
    tables = {n: _read_table(text, 'Table %d' % n) for n, (_, text) in slots.items()}
    need(tables[1][0] == film_name, 'Film name differs between question and table 1')

    # Options: four different substrate tables, names as in the tables.
    picks = {}
    for o in packet['options']:
        p = OPTION.fullmatch(o['value'])
        need(p is not None, 'Option %s does not read "Table N: NAME, (h k l)"' % o['label'])
        n = int(p.group('n'))
        need(p.group('name') == tables[n][0], 'Option %s name differs from the header of table %d' % (o['label'], n))
        picks[o['label']] = (n, _hkl(p.groups()[2:5], 'Option %s' % o['label']))
    need(sorted(n for n, _ in picks.values()) == [2, 3, 4, 5], 'Options must name tables 2, 3, 4 and 5 once each')

    # Provenance: each table is exactly one symmetry-expanded CIF of the key; the assignment is one-to-one.
    paths = verify_hashes(key)
    need(len(paths) == 5 and all(p.suffix == '.cif' for p in paths.values()), 'Answer key must name exactly five CIFs')
    parsed = {rel: cells.cif_cell(p) for rel, p in paths.items()}
    source = {}
    for n, (_, params, rows) in tables.items():
        hits = []
        for rel, (cp, catoms) in parsed.items():
            if len(catoms) == len(rows) and all(abs(params[k] - cp[k]) < 1e-4 for k in params):
                try:
                    cells.same_cell(params, rows, paths[rel])
                    hits.append(rel)
                except CheckError:
                    pass
        need(len(hits) == 1, 'Table %d matches %d CIFs of the key (need exactly 1)' % (n, len(hits)))
        source[n] = hits[0]
    need(len(set(source.values())) == 5, 'Two tables come from the same CIF')

    # Spec section 5: five different compounds by reduced composition.
    comps = {n: _composition(rows) for n, (_, _, rows) in tables.items()}
    need(len(set(comps.values())) == 5, 'Film and substrates are not five different compounds: %s'
         % {n: dict(c) for n, c in comps.items()})

    lattices = {n: translation_basis(rows) for n, (_, _, rows) in tables.items()}
    film_info, film_mesh = mesh(tables[1][1], tables[1][2], film_hkl, lattices[1])
    results = {}
    for label, (n, hkl) in picks.items():
        info, sub = mesh(tables[n][1], tables[n][2], hkl, lattices[n])
        results[label] = (mismatch(film_mesh, sub), n, hkl, info)

    ranked = sorted(results, key=lambda l: results[l][0])
    best, second = ranked[0], ranked[1]
    best_mis, runner = results[best][0], results[second][0]
    need(best_mis <= MAX_MISMATCH, 'Smallest mismatch %.4f%% exceeds 10%%' % (100 * best_mis))
    need(runner - best_mis >= MIN_MARGIN - 1e-12, 'Margin to the runner-up %.4f percentage points (< 1.0)'
         % (100 * (runner - best_mis)))
    need(key['correct_label'] == best, 'Key label %s != recomputed %s' % (key['correct_label'], best))

    pct = lambda x: 'incompatible' if math.isinf(x) else round(100 * x, 4)
    fmt_t = lambda ts: [' '.join(str(x) for x in t) for t in ts]
    n_best, hkl_best = results[best][1], results[best][2]
    return dict(
        label=best,
        recomputed='Table %d: %s, (%s) mismatch %.4f%%' % (n_best, tables[n_best][0], ' '.join(map(str, hkl_best)), 100 * best_mis),
        parameters=dict(
            film=dict(name=film_name, plane=list(film_hkl), mesh=film_info, cif=source[1],
                      centring=fmt_t(lattices[1][2])),
            options={l: dict(table=n, name=tables[n][0], plane=list(hkl), mesh=info, mismatch_pct=pct(mis),
                             cif=source[n], centring=fmt_t(lattices[n][2]))
                     for l, (mis, n, hkl, info) in sorted(results.items())},
            margin_pct=pct(runner - best_mis) if not math.isinf(runner) else 'incompatible runner-up',
            compositions={n: dict(c) for n, c in comps.items()}),
        method='centring translations from same-element site differences tested on every atom; Hermite basis of the '
               'translation lattice; in-plane lattice as the integer kernel of a unimodular column reduction; '
               'Lagrange-Gauss reduction with metric-tensor lengths and angles; own CIF expansion')


CHECKERS = {'epitaxy_match': epitaxy_match}
