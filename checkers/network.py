"""Independent checker for `network_dimensionality` (spec: templates/family-specs/network_dimensionality.md).
No generation code is imported. Everything is read from the question text, the cell table (confirmed
against its own CIF expansion) and the answer key.

Method:
  - Cartesian geometry from the metric tensor of the printed cell parameters (Cholesky factor);
  - neighbour search per atom against all periodic images at once (numpy), keeping every pair that could be
    bonded under the loosest tolerance (+0.03 A) so the three robustness settings are cheap masks;
  - hydrogen bonds from the stored H...A vectors (angle through the dot product with every covalently bonded D);
  - dimensionality of each connected component: breadth-first cell offsets p(i), closure vectors
    p(i) + t - p(j) of every edge, exact rational rank (Fraction elimination).
"""
import math
import re
from fractions import Fraction

import numpy as np

from .common import need, verify_hashes, LABELS, CheckError
from . import cells

# ---------------------------------------------------------------- spec section 2 (verbatim, one line)
HEAD = 'The table lists every atom of one conventional cell of the crystal '
MID1 = (' (cell parameters in its first line). Bonds: two atoms are bonded when their distance, periodic images of the'
        ' cell included, is at most 1.2 × (r₁ + r₂), with these covalent radii r (Å): ')
MID2 = ('. The criterion applies to covalent, coordination (metal–ligand) and ionic contacts alike, except that two'
        ' metal atoms are bonded only in a crystal without non-metal atoms (non-metals here: H, B, C, N, O, F, Si, P, S,'
        ' Cl, As, Se, Br, Te, I).')
TAIL = (' The bonds join atoms into connected components; atoms with no bond are ignored. The dimensionality of a'
        ' component is the number of independent lattice directions along which it extends without end: 0 for a finite'
        ' molecule or cluster, 1 for a chain, 2 for a layer, 3 for a framework. All components of this crystal have the'
        ' same dimensionality. What is it?')
SUB_PREFIX = ' Consider only the bonds whose two atoms are both of the elements '
SUB_SUFFIX = '; ignore every other bond.'
HB_TEXT = (' Hydrogen bonds also count as bonds: an H atom bonded to an N, O or F atom D forms a hydrogen bond to an N,'
           ' O or F atom A (A not bonded to that H) when H···A ≤ 2.50 Å and the angle D–H···A ≥ 120°.')
QUESTION = re.compile(re.escape(HEAD) + r'(?P<name>.+?)' + re.escape(MID1) + r'(?P<radii>.+?)' + re.escape(MID2)
                      + r'(?P<variant>.*?)' + re.escape(TAIL))
OPTIONS = {0: '0 (finite molecules or clusters)', 1: '1 (infinite chains)', 2: '2 (infinite layers)',
           3: '3 (three-dimensional framework)'}
TABLE_HEAD = re.compile(r'(?P<name>.+); cell a = \d+\.\d{5} b = \d+\.\d{5} c = \d+\.\d{5} angstrom,'
                        r' alpha = \d+\.\d{3} beta = \d+\.\d{3} gamma = \d+\.\d{3} degree;'
                        r' (?P<n>\d+) atoms; element x y z \(fractional\)')
ROW = re.compile(r'[A-Z][a-z]? -?\d+\.\d{8} -?\d+\.\d{8} -?\d+\.\d{8}')

# ---------------------------------------------------------------- spec section 4.1
RADII = {}
for _line in """
H 0.31  Li 1.28  Be 0.96  B 0.84  C 0.76  N 0.71  O 0.66  F 0.57  Na 1.66  Mg 1.41  Al 1.21  Si 1.11  P 1.07
S 1.05  Cl 1.02  K 2.03  Ca 1.76  Sc 1.70  Ti 1.60  V 1.53  Cr 1.39  Mn 1.61  Fe 1.52  Co 1.50  Ni 1.24  Cu 1.32
Zn 1.22  Ga 1.22  Ge 1.20  As 1.19  Se 1.20  Br 1.20  Rb 2.20  Sr 1.95  Y 1.90  Zr 1.75  Nb 1.64  Mo 1.54  Ru 1.46
Rh 1.42  Pd 1.39  Ag 1.45  Cd 1.44  In 1.42  Sn 1.39  Sb 1.39  Te 1.38  I 1.39  Cs 2.44  Ba 2.15  La 2.07  Ce 2.04
Nd 2.01  Sm 1.98  Eu 1.98  Gd 1.96  Er 1.89  Yb 1.87  Lu 1.87  Hf 1.75  Ta 1.70  W 1.62  Re 1.51  Os 1.44  Ir 1.41
Pt 1.36  Au 1.36  Hg 1.32  Tl 1.45  Pb 1.46  Bi 1.48
""".strip().splitlines():
    _t = _line.split()
    RADII.update({_t[k]: float(_t[k + 1]) for k in range(0, len(_t), 2)})
NONMETALS = {'H', 'B', 'C', 'N', 'O', 'F', 'Si', 'P', 'S', 'Cl', 'As', 'Se', 'Br', 'Te', 'I'}
NOF = {'N', 'O', 'F'}
TOL = 1.2
SHIFT = 0.03
EPS = 1e-9
MAX_ATOMS = 600

# (name, covalent delta, H...A limit, angle limit); the strict side shrinks every limit, the loose side widens it
SETTINGS = (('strict', -SHIFT, 2.47, 121.0), ('nominal', 0.0, 2.50, 120.0), ('loose', SHIFT, 2.53, 119.0))


# ---------------------------------------------------------------- geometry
def _cartesian_factor(params):
    G = cells.metric(params)
    L = np.linalg.cholesky(G)          # G = L L^T, cartesian row vector of fractional f is f @ L
    return G, L


def _pair_list(params, elements, frac):
    """All (i, j, t) with |f_j + t - f_i| <= loosest threshold; arrays I, J, T, vec (cartesian i->j image), dist."""
    G, L = _cartesian_factor(params)
    Ginv = np.linalg.inv(G)
    n = len(elements)
    r = np.array([RADII[e] for e in elements])
    isH = np.array([e == 'H' for e in elements])
    isNOF = np.array([e in NOF for e in elements])
    thr = TOL * (r[:, None] + r[None, :]) + SHIFT              # covalent, loosest
    hb_pair = isH[:, None] & isNOF[None, :]
    thr = np.where(hb_pair, np.maximum(thr, SETTINGS[2][2]), thr)
    cmax = float(thr.max())
    spacing = [1.0 / math.sqrt(Ginv[k, k]) for k in range(3)]
    reach = [int(math.ceil(cmax / s)) + 1 for s in spacing]
    T = np.array([(a, b, c) for a in range(-reach[0], reach[0] + 1) for b in range(-reach[1], reach[1] + 1)
                  for c in range(-reach[2], reach[2] + 1)], dtype=np.int64)
    zero = int(np.where((T == 0).all(axis=1))[0][0])
    out_i, out_j, out_t, out_v, out_d = [], [], [], [], []
    for i in range(n):
        shifted = (frac - frac[i])[:, None, :] + T[None, :, :]       # (n, M, 3) fractional i->j+t
        v = shifted @ L
        d = np.sqrt((v * v).sum(axis=2))
        mask = d <= thr[i][:, None] + EPS
        mask[i, zero] = False
        jj, mm = np.nonzero(mask)
        if len(jj):
            out_i.append(np.full(len(jj), i))
            out_j.append(jj)
            out_t.append(T[mm])
            out_v.append(v[jj, mm])
            out_d.append(d[jj, mm])
    if not out_i:
        e0 = np.zeros(0, dtype=np.int64)
        return e0, e0, np.zeros((0, 3), dtype=np.int64), np.zeros((0, 3)), np.zeros(0)
    I, J, TT, V, D = (np.concatenate(x) for x in (out_i, out_j, out_t, out_v, out_d))
    need(float(D.min()) > 0.1, 'Two atoms (or an atom and its image) closer than 0.1 A: overlapping or duplicated atoms')
    return I, J, TT, V, D


# ---------------------------------------------------------------- bonds
def _covalent_mask(pairs, elements, delta, rule=True):
    I, J, _, _, D = pairs
    r = np.array([RADII[e] for e in elements])
    nm = np.array([e in NONMETALS for e in elements])
    ok = D <= TOL * (r[I] + r[J]) + delta + EPS
    if rule:
        if nm.any():
            ok &= nm[I] | nm[J]
    return ok


def _hydrogen_bonds(pairs, elements, cov_all, hlimit, angle):
    """Boolean mask over the pair list: H...A pairs that are hydrogen bonds. cov_all: covalent mask (no metal rule needed)."""
    I, J, _, V, D = pairs
    isH = np.array([e == 'H' for e in elements])
    isNOF = np.array([e in NOF for e in elements])
    hb = np.zeros(len(I), dtype=bool)
    donor = cov_all & isH[I] & isNOF[J]
    cand = (~cov_all) & isH[I] & isNOF[J] & (D <= hlimit + EPS)
    cos_limit = math.cos(math.radians(angle))
    for h in np.unique(I[cand]):
        dsel = np.nonzero(donor & (I == h))[0]
        if not len(dsel):
            continue
        csel = np.nonzero(cand & (I == h))[0]
        vd = V[dsel] / D[dsel][:, None]
        va = V[csel] / D[csel][:, None]
        cosines = va @ vd.T                                  # (candidates, donors) angle D-h...A between h->A and h->D
        hb[csel[(cosines <= cos_limit + EPS).any(axis=1)]] = True
    return hb


# ---------------------------------------------------------------- dimensionality
def _rank(vectors):
    basis = []                                                # reduced rows with distinct pivots
    for v in vectors:
        w = [Fraction(x) for x in v]
        for pivot, b in basis:
            if w[pivot] != 0:
                f = w[pivot] / b[pivot]
                w = [x - f * y for x, y in zip(w, b)]
        for k in range(3):
            if w[k] != 0:
                basis.append((k, w))
                break
        if len(basis) == 3:
            break
    return len(basis)


def _dimensions(n, I, J, T):
    """Per-component dimensionality of the periodic graph with directed edges (I, J, T), both directions present."""
    if not len(I):
        return dict(dims=[], bonded=0, components=0)
    order = np.argsort(I, kind='stable')
    I, J, T = I[order], J[order], T[order]
    start = np.searchsorted(I, np.arange(n + 1))
    comp = np.full(n, -1)
    offset = np.zeros((n, 3), dtype=np.int64)
    ncomp = 0
    for s in range(n):
        if comp[s] >= 0 or start[s] == start[s + 1]:
            continue
        comp[s] = ncomp
        stack = [s]
        while stack:
            a = stack.pop()
            for e in range(start[a], start[a + 1]):
                b = int(J[e])
                if comp[b] < 0:
                    comp[b] = ncomp
                    offset[b] = offset[a] + T[e]
                    stack.append(b)
        ncomp += 1
    closure = offset[I] + T - offset[J]
    cid = comp[I]
    dims = []
    for c in range(ncomp):
        vecs = {tuple(x) for x in closure[cid == c].tolist() if any(x)}
        dims.append(_rank(vecs))
    return dict(dims=dims, bonded=int((comp >= 0).sum()), components=ncomp)


def _symmetrize(I, J, T):
    return np.concatenate([I, J]), np.concatenate([J, I]), np.concatenate([T, -T])


def _network(pairs, elements, setting, variant, subset):
    """Dimension summary for one tolerance setting. variant: 'all', 'sub' or 'hb'."""
    _, delta, hlimit, angle = setting
    I, J, T, _, _ = pairs
    n = len(elements)
    cov = _covalent_mask(pairs, elements, delta)
    keep = cov.copy()
    if variant == 'sub':
        inS = np.array([e in subset for e in elements])
        keep &= inS[I] & inS[J]
    nhb = 0
    ei, ej, et = I[keep], J[keep], T[keep]
    if variant == 'hb':
        hb = _hydrogen_bonds(pairs, elements, _covalent_mask(pairs, elements, delta, rule=False), hlimit, angle)
        nhb = int(hb.sum())
        hi, hj, ht = _symmetrize(I[hb], J[hb], T[hb])
        ei, ej, et = np.concatenate([ei, hi]), np.concatenate([ej, hj]), np.concatenate([et, ht])
    res = _dimensions(n, ei, ej, et)
    res['hydrogen_bonds'] = nhb
    return res


def _answer(res, what):
    need(res['bonded'] > 0, '%s: no bond at all' % what)
    need(len(set(res['dims'])) == 1, '%s: components differ in dimensionality %s' % (what, sorted(set(res['dims']))))
    return res['dims'][0]


# ---------------------------------------------------------------- question
def _list_text(els):
    return els[0] if len(els) == 1 else (', '.join(els[:-1]) + ' and ' + els[-1])


def _parse_variant(text, elements):
    if text == '':
        return 'all', None
    if text == HB_TEXT:
        return 'hb', None
    need(text.startswith(SUB_PREFIX) and text.endswith(SUB_SUFFIX),
         'Variant sentence is none of the three allowed (spec section 2)')
    body = text[len(SUB_PREFIX):-len(SUB_SUFFIX)]
    els = re.split(r', | and ', body)
    need(all(re.fullmatch(r'[A-Z][a-z]?', e) for e in els), 'Element list of the subset variant is malformed')
    need(els == sorted(set(els)) and _list_text(els) == body, 'Subset element list not sorted/unique/formatted as in spec section 2')
    need(set(els) <= set(elements), 'Subset names an element not in the crystal')
    return 'sub', set(els)


def network_dimensionality(packet, key):
    q = packet['question'].strip()
    m = QUESTION.fullmatch(q)
    need(m is not None, 'Question does not match the network_dimensionality template (spec section 2)')
    need(key.get('numeric_answer') is None, 'Categorical family: numeric_answer must be None')
    need(key['correct_label'] in LABELS, 'Key label not one of A-D')

    # options
    opts = {o['label']: o['value'] for o in packet['options']}
    need(sorted(opts) == LABELS and len(packet['options']) == 4, 'Options must be exactly A, B, C, D')
    need(sorted(opts.values()) == sorted(OPTIONS.values()), 'Option values are not the four dimension strings of spec section 2')

    # attachment
    inputs = packet['inputs']
    need(len(inputs) == 1 and inputs[0]['format'] == 'fractional-cell-table', 'Need exactly one fractional-cell-table input')
    need(re.fullmatch(r'.+-cell\.txt', inputs[0]['name']) is not None, 'Input name must be {id}-cell.txt')
    text = inputs[0]['text']
    lines = text.splitlines()
    head = TABLE_HEAD.fullmatch(lines[0].strip())
    need(head is not None, 'Table header does not follow spec section 3')
    name = head.group('name')
    need(name == m.group('name'), 'Crystal name differs between question and table')
    params, rows = cells.parse_table(text)
    need(params is not None, 'Table lacks the six-parameter cell header')
    body = [l.strip() for l in lines[1:] if l.strip()]
    need(all(ROW.fullmatch(l) for l in body), 'A table row does not read "element x y z" with %.8f coordinates')
    need(len(rows) == int(head.group('n')) and len(rows) == len(body), 'Header atom count differs from the rows')
    need(1 <= len(rows) <= MAX_ATOMS, 'Table has %d atoms (limit %d)' % (len(rows), MAX_ATOMS))
    need(all(0.0 <= x < 1.0 for _, f in rows for x in f), 'Fractional coordinates outside [0,1)')
    elements = [e for e, _ in rows]
    present = sorted(set(elements))
    need(all(e in RADII for e in present), 'Table has an element without a radius in spec 4.1: %s' % [e for e in present if e not in RADII])

    # radii sentence
    expected_radii = ', '.join('%s %.2f' % (e, RADII[e]) for e in present)
    need(m.group('radii') == expected_radii,
         'Radii list differs from spec 4.1 values/format/order for the table elements: expected "%s", got "%s"'
         % (expected_radii, m.group('radii')))
    variant, subset = _parse_variant(m.group('variant'), present)
    if variant == 'sub':
        need(subset and subset <= set(present), 'Subset must be a non-empty subset of the crystal elements')
    if variant == 'hb':
        need('H' in present, 'Hydrogen-bond variant but the table has no H atom')

    # provenance
    paths = verify_hashes(key)
    need(len(paths) == 1 and all(p.suffix == '.cif' for p in paths.values()), 'Answer key must name exactly one CIF')
    cif_rel, cif_path = next(iter(paths.items()))
    src_params, src_atoms = cells.cif_cell(cif_path)
    for k, v in params.items():
        tol = 5e-6 if k in ('a', 'b', 'c') else 5e-4          # printed precision: 5 decimals (Å), 3 decimals (degree)
        need(abs(v - src_params[k]) <= tol + 1e-9, 'Cell parameter %s = %s differs from the CIF (%s) beyond printed precision'
             % (k, v, src_params[k]))
    need(len(rows) == len(src_atoms), 'Table has %d atoms, the expanded CIF %d' % (len(rows), len(src_atoms)))
    for e, f in rows:
        need(any(e == s and all(min(abs(x - y) % 1, 1 - abs(x - y) % 1) < cells.MATCH_TOL for x, y in zip(f, g))
                 for s, g in src_atoms), 'Table atom %s %s not in the expanded CIF' % (e, f))

    # computation
    frac = np.array([f for _, f in rows], dtype=float)
    pairs = _pair_list(params, elements, frac)
    results = {s[0]: _network(pairs, elements, s, variant, subset) for s in SETTINGS}
    dims = {k: _answer(v, 'Setting %s' % k) for k, v in results.items()}
    need(len(set(dims.values())) == 1, 'Answer not robust to the +-0.03 A / H-bond shifts: %s' % dims)
    answer = dims['nominal']
    parameters = dict(variant=variant, subset=sorted(subset) if subset else None, cif=cif_rel,
                      per_side=dict(dims), nominal_components=results['nominal']['components'],
                      nominal_bonded_atoms=results['nominal']['bonded'], atoms=len(rows),
                      hydrogen_bonds={k: v['hydrogen_bonds'] for k, v in results.items()})
    if variant != 'all':
        base = {s[0]: _network(pairs, elements, s, 'all', None) for s in SETTINGS}
        base_dims = {k: _answer(v, 'Every-bond network, setting %s' % k) for k, v in base.items()}
        need(len(set(base_dims.values())) == 1, 'Every-bond answer not robust to the +-0.03 A shift: %s' % base_dims)
        every = base_dims['nominal']
        parameters['every_bond_answer'] = every
        parameters['every_bond_components'] = base['nominal']['components']
        need(every != answer, 'Variant answer %d equals the every-bond answer: the restriction/hydrogen bonds change nothing' % answer)
    if variant == 'hb':
        need(results['nominal']['hydrogen_bonds'] > 0, 'No hydrogen bond in the nominal setting')

    # key
    need(opts[key['correct_label']] == OPTIONS[answer],
         'Key label %s names "%s" but the recomputed dimensionality is %d' % (key['correct_label'], opts[key['correct_label']], answer))
    label = next(l for l, v in opts.items() if v == OPTIONS[answer])
    return dict(
        label=label,
        recomputed='dimensionality %d (%s)' % (answer, OPTIONS[answer].split('(')[1].rstrip(')')),
        parameters=parameters,
        method='metric-tensor Cholesky geometry; numpy neighbour search over all periodic images; strict/nominal/loose '
               'tolerance masks; hydrogen bonds from stored H...A vectors; per-component cell offsets, closure vectors '
               'and exact rational rank; own CIF expansion check')


CHECKERS = {'network_dimensionality': network_dimensionality}
