"""Independent checker for the intercalation_choice family (spec templates/family-specs/intercalation_choice.md).

Recomputed here: stacking-family analysis (F3 rule, helpers reused from the F3 checker), gap-face atoms, the candidate
sites on the mid-plane, their clearances and the expansion, all in a Cartesian frame built from the Cholesky factor
of the metric tensor (positions = L^T f, normal along L^-1 h) with explicit in-plane lattice images.
"""
import itertools
import math
import re
from collections import Counter
from functools import reduce

import numpy as np

from .common import need, verify_hashes, LABELS, CheckError
from . import cells
from .cleavage import _bonds, TABLE_HEAD
from .layers import _structure, _canon, _extended_network, LAYER_TOL, MAX_ATOMS, RANGE, D_TIE, WIDTH_TOL

GUESTS = {'Li⁺': ('0.76', 0.76), 'Na⁺': ('1.02', 1.02), 'K⁺': ('1.38', 1.38), 'Cu⁺': ('0.77', 0.77),
          'Ag⁺': ('1.15', 1.15), 'Mg²⁺': ('0.72', 0.72)}
ANIONS = {'S': ('S²⁻', '1.84', 1.84), 'Se': ('Se²⁻', '1.98', 1.98), 'Te': ('Te²⁻', '2.21', 2.21)}
STACK = (0, 0, 1)
FACTOR, SEPARATION, IMG = 1.2, 0.10, 3
TIE = 1e-7
FLAT_STEP = 1.0           # spec 8: a gap face lies at least 1.0 A from the next atomic plane of its own layer

_PRE = ('Tables 1–4 list every atom of one conventional cell of four layered host crystals (cell parameters in the '
        'first line of each table). Treat each crystal as infinite and periodic. The shortest distance of an atom is '
        'its distance to the nearest other atom; the first-shell elements of an atom are the elements whose nearest '
        'atom lies within 0.001 Å of its shortest distance. Two atoms are bonded if, for at least one of them, the '
        "other atom's element is one of its first-shell elements and their distance is at most 1.2 times its "
        'shortest distance. In every host the layers are stacked along the (0 0 1) planes: a plane of this family '
        'can lie between two layers without crossing any bond, and the van der Waals gap lies between the outermost '
        'atomic planes (the gap faces) of two adjacent layers. A ')
_MID1 = ' ion (radius '
_MID2 = (' Å) is to be placed on the mid-plane of the gap, at the candidate site with the largest clearance. '
         'Candidate sites are the points of the mid-plane directly above or below any atom, and the centroids of any '
         'three atoms of one gap face whose pairwise distances parallel to the planes are all at most 1.2 times the '
         'shortest such distance between atoms of that face. The clearance of a point is the smallest value, over '
         "the atoms of both gap faces, of its distance to the atom minus the atom's ionic radius (")
_MID3 = ('). The layers then move apart rigidly along the normal, keeping the site on the mid-plane; the expansion '
         'is the smallest increase of the gap width that makes the clearance at the site at least ')
_POST = ' Å. Which host needs the smallest expansion?'
TEMPLATE = re.compile(re.escape(_PRE) + r'(?P<guest>\S+)' + re.escape(_MID1) + r'(?P<rg>\d\.\d{2,3})'
                      + re.escape(_MID2) + r'(?P<anions>[^()]+)' + re.escape(_MID3)
                      + r'(?P<rg2>\d\.\d{2,3})' + re.escape(_POST))
INPUT_NAME = re.compile(r'.*-host-([1-4])\.txt')
OPTION = re.compile(r'Table ([1-4]): (.+)')


def _reduced(rows):
    c = Counter(e for e, _ in rows)
    g = reduce(math.gcd, c.values())
    return tuple(sorted((e, n // g) for e, n in c.items()))


def _face_atoms(L, n, rows, target):
    """Atoms whose layer position u (= f_z for the (0 0 1) family) equals target mod 1, with in-plane images.
    Returns [(in-plane vector, normal coordinate, element, row index, (i, j))]."""
    out = []
    for idx, (e, f) in enumerate(rows):
        w = round(target - f[2])
        if abs(f[2] + w - target) > 10 * LAYER_TOL:
            continue
        for i, j in itertools.product(range(-IMG, IMG + 1), repeat=2):
            cart = L.T @ np.array([f[0] + i, f[1] + j, f[2] + w])
            z = float(cart @ n)
            out.append((cart - z * n, z, e, idx, (i, j)))
    return out


def _host(text, name):
    params, rows = cells.parse_table(text)
    need(params is not None, 'Table lacks the six-parameter cell header')
    head = TABLE_HEAD.fullmatch(text.splitlines()[0].strip())
    need(head is not None and head.group('name') == name and len(rows) == int(head.group('n')),
         'Table header malformed or its name differs from the option')
    need(all(len(f) == 3 and all(0 <= x < 1 for x in f) for _, f in rows), 'Fractional coordinates outside [0,1)')
    return params, rows


def _require_extended(params, rows, table):
    """F3 spec section 5 (required for every host by intercalation_choice spec section 6): the bond network must be
    infinitely extended, else the crystal is molecular and has no layers."""
    G = cells.metric(params)
    need(_extended_network(G, np.linalg.inv(G), rows),
         'Table %s violates the extended-network condition (F3 spec section 5): the bond network from the first atom '
         'never reaches a periodic image with max|n_i| >= 2, so the host is a molecular crystal, not a layered host'
         % table)


def _analyse(params, rows, rg):
    """Stacking checks and the section 4 computation for one host."""
    need(len(rows) <= MAX_ATOMS, 'More than %d atoms' % MAX_ATOMS)
    need(all(e != 'H' for e, _ in rows), 'Hydrogen in a table')
    G = cells.metric(params)
    Ginv = np.linalg.inv(G)
    bonds, _ = _bonds(G, Ginv, rows)
    need(bonds, 'No bonds found')
    free = {}
    for c in itertools.product(range(-RANGE, RANGE + 1), repeat=3):
        if any(c) and math.gcd(math.gcd(abs(c[0]), abs(c[1])), abs(c[2])) == 1 and _canon(c) == c:
            s = _structure(Ginv, rows, bonds, c)
            if s['n'] >= 1:
                free[c] = s['d']
    need(STACK in free, '(0 0 1) has no bond-free gap')
    d0 = free[STACK]
    need(all(d < d0 for c, d in free.items() if c != STACK), '(0 0 1) is not the largest-d bond-free family')
    need(all(d0 - d >= D_TIE for c, d in free.items() if c != STACK), 'Stacking family not unique')
    st = _structure(Ginv, rows, bonds, STACK)
    need(max(st['gaps']) - min(st['gaps']) < WIDTH_TOL, 'Gap widths differ by >= 0.01 A')

    h = np.array(STACK, dtype=float)
    u = sorted(f[2] % 1.0 for _, f in rows)
    merged = [u[0]]
    for x in u[1:]:
        if x - merged[-1] > LAYER_TOL:
            merged.append(x)
    if len(merged) > 1 and merged[0] + 1.0 - merged[-1] <= LAYER_TOL:
        merged.pop()
    m = len(merged)
    L = np.linalg.cholesky(G)
    nvec = np.linalg.solve(L, h)
    nvec = nvec / np.linalg.norm(nvec)
    results = []
    d_001 = 1.0 / math.sqrt(Ginv[2, 2])                # interplanar spacing of (0 0 1)
    level = lambda i: merged[i % m] + (i // m)         # atomic plane i, periodic over the m planes of one cell
    a_par, b_par = L.T @ np.array([1.0, 0.0, 0.0]), L.T @ np.array([0.0, 1.0, 0.0])   # in-plane lattice vectors
    basis = np.linalg.pinv(np.column_stack([a_par, b_par]))
    projections = []                                   # spec 4.2(a): every atom, periodic images included
    for _, f in rows:
        for w in range(-IMG, IMG + 1):
            cart = L.T @ np.array([f[0], f[1], f[2] + w])
            inplane = cart - float(cart @ nvec) * nvec
            st_ = basis @ inplane                      # reduce into the central cell of the in-plane lattice
            projections.append(((st_[0] % 1.0) * a_par + (st_[1] % 1.0) * b_par))
    for pos_in_free, k in enumerate(st['free']):
        lo = merged[k]
        hi = merged[k + 1] if k + 1 < m else merged[0] + 1.0
        step = min(level(k) - level(k - 1), level(k + 2) - level(k + 1)) * d_001
        need(step >= FLAT_STEP - 1e-9,
             'Gap face not flat: next atomic plane of its layer only %.3f A away (< 1.0 A, spec section 8)' % step)
        lower, upper = _face_atoms(L, nvec, rows, lo), _face_atoms(L, nvec, rows, hi)
        need(lower and upper, 'Empty gap face')
        v = 0.5 * abs(upper[0][1] - lower[0][1])
        need(abs(2 * v - st['gaps'][pos_in_free]) < 1e-6, 'Gap width mismatch')
        anions = {a[2] for a in lower + upper}
        need(anions <= set(ANIONS), 'Gap-face atom other than S/Se/Te: %s' % sorted(anions))
        allat = np.array([a[0] for a in lower + upper])
        allr = np.array([ANIONS[a[2]][2] for a in lower + upper])

        def clearance(P):
            return float(np.min(np.sqrt(np.sum((allat - P) ** 2, axis=1) + v * v) - allr))

        cands = list(projections)
        for face in (lower, upper):
            pos = np.array([a[0] for a in face])
            dmat = np.sqrt(np.sum((pos[:, None, :] - pos[None, :, :]) ** 2, axis=2))
            lim = FACTOR * min(dmat[dmat > 1e-6]) + 1e-9
            for a in [i for i, at in enumerate(face) if at[4] == (0, 0)]:
                cands.append(pos[a])
                nb = [j for j in range(len(face)) if 1e-6 < dmat[a, j] <= lim]
                for b, c in itertools.combinations(nb, 2):
                    if dmat[b, c] <= lim:
                        cands.append((pos[a] + pos[b] + pos[c]) / 3)
        cl = [clearance(P) for P in cands]
        best = max(cl)
        tied = [P for P, c in zip(cands, cl) if c >= best - TIE]
        ex = []
        for P in tied:
            worst = 0.0
            for at, r in zip(allat, allr):
                hh = float(np.linalg.norm(at - P))
                if rg + r > hh:
                    worst = max(worst, 2 * (math.sqrt((rg + r) ** 2 - hh * hh) - v))
            ex.append(worst)
        need(max(ex) - min(ex) < 1e-6, 'Tied best sites give different expansions')
        results.append(dict(delta=ex[0], clearance=best, anions=anions, gap=2 * v, candidates=len(cands)))
    need(max(r['delta'] for r in results) - min(r['delta'] for r in results) < 1e-6,
         'Gaps of one host give different expansions')
    out = results[0]
    out['composition'] = _reduced(rows)
    return out


def intercalation_choice(packet, key):
    q = packet['question'].strip()
    m = TEMPLATE.fullmatch(q)
    need(m is not None, 'Question does not match the intercalation_choice template (spec section 2)')
    guest = m.group('guest')
    need(guest in GUESTS, 'Unknown guest ion ' + guest)
    need(m.group('rg') == m.group('rg2') == GUESTS[guest][0], 'Guest radius differs from spec section 5')
    rg = GUESTS[guest][1]
    stated = [s.strip() for s in m.group('anions').split(',')]

    inputs = packet['inputs']
    need(len(inputs) == 4 and all(i['format'] == 'fractional-cell-table' for i in inputs),
         'Need four fractional-cell-table inputs')
    tables = {}
    for i in inputs:
        mm = INPUT_NAME.fullmatch(i['name'])
        need(mm is not None, 'Input name must end in -host-N.txt')
        tables[int(mm.group(1))] = i['text']
    need(sorted(tables) == [1, 2, 3, 4], 'Tables 1-4 must each appear once')
    need([o['label'] for o in packet['options']] == LABELS, 'Options must be A, B, C, D')
    opt = {}
    for o in packet['options']:
        mm = OPTION.fullmatch(o['value'])
        need(mm is not None, 'Option value must be "Table N: NAME"')
        opt[o['label']] = (int(mm.group(1)), mm.group(2))
    need(sorted(n for n, _ in opt.values()) == [1, 2, 3, 4], 'Options must name Tables 1-4 once each')
    names = {n: name for n, name in opt.values()}

    paths = verify_hashes(key)
    need(len(paths) == 4 and all(p.suffix == '.cif' for p in paths.values()), 'Key must name four CIF sources')
    need(key.get('numeric_answer') is None, 'numeric_answer must be None')

    hosts, source = {}, {}
    for n in (1, 2, 3, 4):
        params, rows = _host(tables[n], names[n])
        _require_extended(params, rows, n)
        matches = []
        for p in paths.values():
            try:
                cells.same_cell(params, rows, p)
                matches.append(p)
            except CheckError:
                pass
        need(len(matches) == 1, 'Table %d matches %d of the four CIFs (need exactly 1)' % (n, len(matches)))
        source[n], hosts[n] = matches[0], (params, rows)
    need(len(set(source.values())) == 4, 'Two tables come from the same CIF')
    cods = [int(source[n].stem) if source[n].stem.isdigit() else None for n in (1, 2, 3, 4)]
    need(None not in cods and cods == sorted(cods), 'Tables are not numbered by ascending COD number: %s' % cods)

    res = {n: _analyse(*hosts[n], rg) for n in (1, 2, 3, 4)}
    need(len({res[n]['composition'] for n in res}) == 4, 'Hosts do not have four distinct reduced compositions')
    used = set().union(*(res[n]['anions'] for n in res))
    expect = ', '.join('%s %s Å' % (ANIONS[e][0], ANIONS[e][1]) for e in ('S', 'Se', 'Te') if e in used)
    need(', '.join(stated) == expect, 'Anion list "%s" differs from the gap-face anions "%s"' % (', '.join(stated), expect))

    order = sorted(res, key=lambda n: res[n]['delta'])
    best = order[0]
    need(res[order[1]]['delta'] - res[best]['delta'] >= SEPARATION - 1e-9,
         'Answer expansion %.4f is not smaller than the runner-up (%.4f) by 0.10 A'
         % (res[best]['delta'], res[order[1]]['delta']))
    [label] = [lab for lab, (n, _) in opt.items() if n == best]
    need(key['correct_label'] == label, 'Key label %s != recomputed label %s (Table %d)' % (key['correct_label'], label, best))
    return dict(label=label, recomputed='Table %d' % best, parameters=dict(
        guest=guest, rg=rg,
        expansions={n: round(res[n]['delta'], 4) for n in res},
        clearances={n: round(res[n]['clearance'], 4) for n in res},
        gaps={n: round(res[n]['gap'], 4) for n in res},
        sites={n: res[n]['candidates'] for n in res}),
        method='Cholesky Cartesian frame; (0 0 1) unique bond-free stacking family (F3 helpers); explicit candidate '
               'sites (atom projections + near-equilateral face triples) over image atoms; max-clearance site; '
               'expansion = max 2(sqrt((rG+ri)^2-h^2)-v)')


CHECKERS = {'intercalation_choice': intercalation_choice}
