"""Independent checker for `polymorph_comparison` (spec: templates/family-specs/polymorph_comparison.md).
No generation code is imported. The question is parsed against the verbatim templates of spec section 2, both
tables are read as printed and confirmed against their own CIF expansion (one table per CIF, one to one), and the
answer is recomputed from the tables.

Method:
  - geometry from the metric tensor G = L L^T (Cholesky): Cartesian rows are fractional @ L, so
    distance^2 = df' G df; the volume uses the closed formula of spec 4.1 (cross-checked against sqrt(det G));
  - neighbour search by vectorised periodic images (shift range from the reciprocal lengths sqrt(G^-1_kk));
    the search radius grows until it covers 1.3 x the nearest-neighbour distance of every atom;
  - first-shell element, coordination number, band guard and bond network exactly as spec 4.2 / 5.4; the network
    dimension is the rank of the cycle translation vectors of each connected component (BFS with cell offsets).
"""
import math
import re
from fractions import Fraction
from functools import reduce
from math import gcd

import numpy as np

from .common import need, verify_hashes, LABELS, CheckError
from . import cells

# ---------------------------------------------------------------- templates (spec section 2, one line)
_HEAD = ('Tables 1 and 2 list every atom of one conventional cell of two crystal structures of the same composition'
         ' {FORMULA} (cell parameters in the first line of each table). Treat both crystals as infinite and periodic.')
_DENS = _HEAD + (' What is the ratio ρ₁/ρ₂ of the mass density of crystal 1 to that of crystal 2?'
                 ' Give it to three decimals.')
_CN = _HEAD + (" For each {X} atom, its coordination number is the number of {P} atoms (periodic images included) within"
               " 1.2 times that atom's shortest {X}–{P} distance; in both crystals {P} is the element nearest to"
               " every {X} atom. How does the coordination number of {X}, averaged over all {X} atoms of the cell,"
               " change from crystal 1 to crystal 2?")
_EL = r'[A-Z][a-z]?'


def _compile(text, **groups):
    out = re.escape(text)
    first = {}
    for name, pattern in groups.items():
        token = re.escape('{%s}' % name)
        parts = out.split(token)
        built = parts[0]
        for part in parts[1:]:
            built += (r'(?P<%s>%s)' % (name, pattern)) if name not in first else r'(?P=%s)' % name
            first[name] = True
            built += part
        out = built
    return re.compile(out)


TEMPLATES = {
    'density_ratio': _compile(_DENS, FORMULA=r'[A-Za-z0-9]+(?: [A-Za-z0-9]+)*?'),
    'coordination_change': _compile(_CN, FORMULA=r'[A-Za-z0-9]+(?: [A-Za-z0-9]+)*?', X=_EL, P=_EL),
}
TABLE_HEAD = re.compile(r'(?P<f>[^,;]+), crystal (?P<k>\d); cell a = \d+\.\d{5} b = \d+\.\d{5} c = \d+\.\d{5} angstrom,'
                        r' alpha = \d+\.\d{3} beta = \d+\.\d{3} gamma = \d+\.\d{3} degree;'
                        r' (?P<n>\d+) atoms; element x y z \(fractional\)')
ROW = re.compile(_EL + r' -?\d+\.\d{8} -?\d+\.\d{8} -?\d+\.\d{8}')
ANIONS = {'N', 'O', 'F', 'S', 'Cl', 'Se', 'Br', 'Te', 'I'}
MAX_ATOMS = 600
SHELL_TOL = 0.001          # spec 4.2 step 1 (Angstrom)
CN_FACTOR = 1.2
BAND = (1.15, 1.30)
MIN_CONTRAST = 0.01
ROUND_GUARD = 1e-6
CN_ROUND_GUARD = 1e-9
EPS = 1e-9


# ---------------------------------------------------------------- formula / composition
def _composition(elements):
    counts = {}
    for e in elements:
        counts[e] = counts.get(e, 0) + 1
    g = reduce(gcd, counts.values())
    return {e: n // g for e, n in sorted(counts.items())}


def _format_formula(comp):
    return ' '.join(e + (str(n) if n != 1 else '') for e, n in sorted(comp.items()))


def _parse_formula(text):
    comp = {}
    for token in text.split(' '):
        m = re.fullmatch(r'(%s)(\d*)' % _EL, token)
        need(m is not None, 'Formula token %r is not an element with an optional count' % token)
        need(m.group(2) == '' or (m.group(2)[0] != '0' and m.group(2) != '1'),
             'Formula count %r must be omitted when 1 and have no leading zero' % token)
        need(m.group(1) not in comp, 'Formula repeats element ' + m.group(1))
        comp[m.group(1)] = int(m.group(2)) if m.group(2) else 1
    need(reduce(gcd, comp.values()) == 1, 'Formula %r is not a reduced composition' % text)
    need(_format_formula(comp) == text, 'Formula %r is not in sorted-element canonical form (%s)' % (text, _format_formula(comp)))
    return comp


# ---------------------------------------------------------------- CIF facts (read here, spec 5.3)
def _space_group(path):
    text = path.read_text(encoding='utf-8')
    found = set()
    for tag in ('_space_group_IT_number', '_symmetry_Int_Tables_number'):
        for m in re.finditer(r'^\s*%s\s+[\'"]?(\d+)[\'"]?\s*$' % tag, text, re.M):
            found.add(int(m.group(1)))
    need(len(found) == 1, '%s: space-group number found %d times with distinct values (need 1)' % (path.name, len(found)))
    return found.pop()


def _cif_formula_sum(path):
    text = path.read_text(encoding='utf-8')
    m = re.search(r'^\s*_chemical_formula_sum\b[ \t]*(.*)', text, re.M)
    need(m is not None, '%s lacks _chemical_formula_sum' % path.name)
    rest = text[m.start(1):].lstrip()
    if rest[:1] in ('"', "'"):
        end = rest.find(rest[0], 1)
        need(end > 0, '%s: unterminated _chemical_formula_sum' % path.name)
        value = rest[1:end]
    elif rest[:1] == ';':
        end = rest.find('\n;', 1)
        need(end > 0, '%s: unterminated text field in _chemical_formula_sum' % path.name)
        value = rest[1:end]
    else:
        value = rest.split()[0]
    items = re.findall(r'(%s)\s*([\d.]*)' % _EL, value)
    need(items and ''.join(a + b for a, b in items).replace(' ', '') == re.sub(r'\s+', '', value),
         '%s: _chemical_formula_sum %r unreadable' % (path.name, value))
    return value.strip(), {e for e, _ in items}


# ---------------------------------------------------------------- geometry
def _volume(p):
    ca, cb, cg = (math.cos(math.radians(p[k])) for k in ('alpha', 'beta', 'gamma'))
    v = p['a'] * p['b'] * p['c'] * math.sqrt(1 - ca * ca - cb * cb - cg * cg + 2 * ca * cb * cg)
    G = cells.metric(p)
    need(abs(v - math.sqrt(np.linalg.det(G))) < 1e-6 * v, 'Volume formula disagrees with sqrt(det G)')
    return v


class Crystal:
    def __init__(self, params, rows):
        self.params = params
        self.elems = [e for e, _ in rows]
        self.frac = np.array([f for _, f in rows], dtype=float)
        self.n = len(rows)
        self.G = cells.metric(params)
        self.L = np.linalg.cholesky(self.G)
        self.cart = self.frac @ self.L
        self.volume = _volume(params)
        self.names = sorted(set(self.elems))
        self.eidx = np.array([self.names.index(e) for e in self.elems])
        self.data = self._neighbours()

    def _search(self, R):
        Ginv = np.linalg.inv(self.G)
        span = self.frac.max(0) - self.frac.min(0)
        ns = [int(math.ceil(R * math.sqrt(Ginv[k, k]) + span[k])) for k in range(3)]
        axes = [np.arange(-n, n + 1) for n in ns]
        shifts = np.array(np.meshgrid(*axes, indexing='ij')).reshape(3, -1).T
        zero = int(np.where((shifts == 0).all(1))[0][0])
        S = len(shifts)
        img = (self.cart[:, None, :] + (shifts @ self.L)[None, :, :]).reshape(-1, 3)
        jj = np.repeat(np.arange(self.n), S)
        ss = np.tile(np.arange(S), self.n)
        out = []
        for i in range(self.n):
            d = np.sqrt(((img - self.cart[i]) ** 2).sum(1))
            keep = d <= R
            keep &= ~((jj == i) & (ss == zero))
            if not keep.any():
                return None, R * 2
            dmin = d[keep].min()
            need(dmin > 0.1, 'Atoms %d and %d coincide (distance %.4f)' % (i, int(jj[keep][d[keep].argmin()]), dmin))
            cut = CN_FACTOR_MAX * dmin + 0.002
            if cut > R:
                return None, cut + 0.5
            sel = keep & (d <= cut)
            out.append(dict(dmin=float(dmin), d=d[sel], j=jj[sel], t=shifts[ss[sel]]))
        return out, R

    def _neighbours(self):
        R = 4.5
        for _ in range(12):
            out, R = self._search(R)
            if out is not None:
                return out
        raise CheckError('Neighbour search radius did not converge')

    # first shell: elements whose nearest approach is within 0.001 A of the overall nearest approach
    def shell(self, i):
        e = self.data[i]
        best = {}
        for d, j in zip(e['d'], e['j']):
            k = self.elems[j]
            if k not in best or d < best[k]:
                best[k] = float(d)
        dmin = min(best.values())
        return sorted(k for k, v in best.items() if v - dmin <= SHELL_TOL + EPS), best

    def coordination(self, i, P):
        shell, best = self.shell(i)
        need(shell == [P], 'Atom %d (%s): first shell is %s, not exactly [%s]' % (i, self.elems[i], shell, P))
        e = self.data[i]
        dP = np.sort(e['d'][np.array([self.elems[j] == P for j in e['j']])])
        d1 = float(dP[0])
        need(not np.any((dP > BAND[0] * d1) & (dP < BAND[1] * d1)),
             'Atom %d (%s): a %s distance falls in (1.15, 1.30) x d1 = %.4f' % (i, self.elems[i], P, d1))
        return int(np.sum(dP <= CN_FACTOR * d1 + EPS)), d1

    def dimensionality(self):
        adj = [[] for _ in range(self.n)]
        for i in range(self.n):
            e = self.data[i]
            shell, _ = self.shell(i)
            lim = CN_FACTOR * e['dmin'] * (1 + 1e-12)
            for d, j, t in zip(e['d'], e['j'], e['t']):
                if self.elems[j] in shell and d <= lim:
                    t = tuple(int(x) for x in t)
                    adj[i].append((int(j), t))
                    adj[int(j)].append((i, tuple(-x for x in t)))      # bond is symmetric
        offset, dims, comps = {}, [], 0
        for root in range(self.n):
            if root in offset:
                continue
            comps += 1
            offset[root] = (0, 0, 0)
            queue, cycles = [root], []
            while queue:
                i = queue.pop()
                for j, t in adj[i]:
                    o = tuple(a + b for a, b in zip(offset[i], t))
                    if j not in offset:
                        offset[j] = o
                        queue.append(j)
                    elif offset[j] != o:
                        cycles.append([a - b for a, b in zip(o, offset[j])])
            dims.append(int(np.linalg.matrix_rank(np.array(cycles, dtype=float))) if cycles else 0)
        return max(dims), comps, sorted(dims)


CN_FACTOR_MAX = BAND[1]


# ---------------------------------------------------------------- packet
def _read_table(text, k):
    lines = text.splitlines()
    need(lines, 'Table %d is empty' % k)
    head = TABLE_HEAD.fullmatch(lines[0])
    need(head is not None, 'Table %d header does not follow spec section 3' % k)
    need(int(head.group('k')) == k, 'Table %d header says crystal %s' % (k, head.group('k')))
    body = [l for l in lines[1:]]
    while body and not body[-1].strip():
        body.pop()
    need(all(ROW.fullmatch(l) for l in body), 'Table %d has a row that is not "element x y z" with %%.8f' % k)
    params, rows = cells.parse_table(text)
    need(params is not None, 'Table %d lacks the six-parameter header' % k)
    need(len(rows) == int(head.group('n')), 'Table %d header atom count differs from its rows' % k)
    need(len(rows) <= MAX_ATOMS, 'Table %d has %d atoms (> %d)' % (k, len(rows), MAX_ATOMS))
    need('H' not in {e for e, _ in rows}, 'Table %d contains hydrogen' % k)
    return head.group('f'), params, rows


def _cn_text(total, count):
    """Mean coordination number rounded half up to two decimals, trailing zeros dropped (spec 2)."""
    scaled = Fraction(total, count) * 100
    r = math.floor(scaled + Fraction(1, 2))
    s = '%d.%02d' % divmod(r, 100)
    return s.rstrip('0').rstrip('.'), float(abs((scaled - math.floor(scaled)) - Fraction(1, 2)))


def polymorph_comparison(packet, key):
    q = packet['question'].strip()
    ask, m = None, None
    for name, pattern in TEMPLATES.items():
        m = pattern.fullmatch(q)
        if m:
            ask = name
            break
    need(ask is not None, 'Question matches neither polymorph_comparison template (spec section 2)')
    formula = m.group('FORMULA')
    comp_q = _parse_formula(formula)
    X = P = None
    if ask == 'density_ratio':
        need('ρ₁/ρ₂' in q, 'Question lacks the rho1/rho2 symbols')
        need(key.get('numeric_answer') is not None, 'density_ratio needs a numeric_answer')
    else:
        X, P = m.group('X'), m.group('P')
        need('–' in q and '1.2 times' in q, 'Question lacks the en dash or the 1.2 factor')
        need(key.get('numeric_answer') is None, 'coordination_change must not carry numeric_answer')
        need(X in comp_q, 'Centre element %s is not in the composition %s' % (X, formula))
        if len(comp_q) == 1:
            need(P == X, 'Elemental crystal: {P} must equal {X}')
        else:
            need(X not in ANIONS, 'Centre element %s is an anion element (spec 5.6)' % X)
    need(key['correct_label'] in LABELS, 'Key label not one of A-D')

    # inputs
    inputs = packet['inputs']
    need(len(inputs) == 2 and all(i['format'] == 'fractional-cell-table' for i in inputs),
         'Need exactly two fractional-cell-table inputs')
    slots = {}
    for i in inputs:
        n = re.fullmatch(r'(?P<id>.+)-crystal-(?P<k>[12])\.txt', i['name'])
        need(n is not None, 'Unexpected input name %s' % i['name'])
        k = int(n.group('k'))
        need(k not in slots, 'Two inputs for crystal %d' % k)
        slots[k] = (n.group('id'), i['text'])
    need(sorted(slots) == [1, 2] and slots[1][0] == slots[2][0], 'Inputs must be crystal-1 and crystal-2 of one id')
    tables = {}
    for k in (1, 2):
        name, params, rows = _read_table(slots[k][1], k)
        need(name == formula, 'Table %d formula %r differs from the question formula %r' % (k, name, formula))
        comp = _composition([e for e, _ in rows])
        need(comp == comp_q, 'Table %d reduced composition %s differs from %s' % (k, comp, formula))
        tables[k] = (params, rows)
    need(tables[1][0] != tables[2][0] or [e for e, _ in tables[1][1]] != [e for e, _ in tables[2][1]]
         or tables[1][1] != tables[2][1], 'The two tables are identical')

    # provenance: each table is one CIF of the key, one to one
    paths = verify_hashes(key)
    need(len(paths) == 2 and all(p.suffix == '.cif' for p in paths.values()), 'Answer key must name exactly two CIFs')
    parsed = {rel: cells.cif_cell(p) for rel, p in paths.items()}
    source = {}
    for k, (params, rows) in tables.items():
        hits = []
        for rel, (cp, catoms) in parsed.items():
            if len(catoms) == len(rows) and all(abs(params[a] - cp[a]) < 1e-3 for a in params):
                try:
                    cells.same_cell(params, rows, paths[rel])
                    hits.append(rel)
                except CheckError:
                    pass
        need(len(hits) == 1, 'Table %d matches %d CIFs of the key (need exactly 1)' % (k, len(hits)))
        source[k] = hits[0]
    need(source[1] != source[2], 'Both tables come from the same CIF')
    cods = []
    for k in (1, 2):
        m_cod = re.findall(r'(?<!\d)(\d{7})(?!\d)', source[k])
        cods.append(int(m_cod[-1]) if m_cod else None)
    if all(c is not None for c in cods):
        need(cods[0] < cods[1], 'Table 1 must be the CIF with the smaller COD number (%s vs %s)' % tuple(cods))

    # CIF facts: no H, different space groups
    groups, cif_formula = {}, {}
    for k in (1, 2):
        groups[k] = _space_group(paths[source[k]])
        cif_formula[k], elements = _cif_formula_sum(paths[source[k]])
        need('H' not in elements, 'CIF %s lists hydrogen in _chemical_formula_sum (%s)' % (source[k], cif_formula[k]))
    need(groups[1] != groups[2], 'Both crystals have space group number %d (not different phases)' % groups[1])

    # geometry, bond networks (spec 5.4)
    crystals = {k: Crystal(*tables[k]) for k in (1, 2)}
    dims = {}
    for k, c in crystals.items():
        dims[k] = c.dimensionality()
        need(dims[k][0] >= 2, 'Crystal %d bond network is %d-dimensional (< 2): not an extended solid' % (k, dims[k][0]))
    atoms = {k: crystals[k].n for k in (1, 2)}
    volumes = {k: crystals[k].volume for k in (1, 2)}
    common_params = dict(formula=formula, atoms=atoms, volumes_A3=volumes, space_groups=groups,
                         network_dimension={k: dict(max=dims[k][0], components=dims[k][1], per_component=dims[k][2])
                                            for k in (1, 2)},
                         cif={k: source[k] for k in (1, 2)}, cif_formula_sum=cif_formula)
    options = packet['options']
    need([o['label'] for o in options] == LABELS, 'Options must be exactly A, B, C, D')
    values = [o['value'] for o in options]
    need(len(set(values)) == 4, 'Duplicate option values')

    if ask == 'density_ratio':
        ratio = (atoms[1] / volumes[1]) / (atoms[2] / volumes[2])
        need(abs(ratio - 1) >= MIN_CONTRAST, 'Density contrast |rho1/rho2 - 1| = %.5f < 0.01' % abs(ratio - 1))
        frac = (1000 * ratio) % 1
        need(abs(frac - 0.5) >= ROUND_GUARD, '1000 x ratio has fractional part %.9f too close to 0.5' % frac)
        from decimal import Decimal, ROUND_HALF_UP
        expected = str(Decimal(repr(ratio)).quantize(Decimal('0.001'), rounding=ROUND_HALF_UP))
        need(all(o.get('unit') == 'dimensionless' for o in options), 'Option units must be "dimensionless"')
        need(all(re.fullmatch(r'-?\d+\.\d{3}', v) for v in values), 'Option values must be three-decimal numbers')
        need(len({Decimal(v) for v in values}) == 4, 'Option values are not distinct numbers')
        na = key['numeric_answer']
        if isinstance(na, dict):
            need(na.get('unit') == 'dimensionless', 'numeric_answer unit must be "dimensionless"')
            need(na.get('decimals') == 3, 'numeric_answer decimals must be 3')
            if 'tolerance' in na:
                need(Decimal(str(na['tolerance'])) == Decimal('0.0005'), 'numeric_answer tolerance must be 0.0005')
            na = na.get('value')
        need(isinstance(na, str) and na == expected,
             'Key numeric_answer %r != recomputed %s' % (key['numeric_answer'], expected))
        hits = [o['label'] for o in options if Decimal(o['value']) == Decimal(expected)]
        need(len(hits) == 1, 'Recomputed %s matches %d options (need exactly 1)' % (expected, len(hits)))
        need(key['correct_label'] == hits[0], 'Key label %s != recomputed label %s' % (key['correct_label'], hits[0]))
        # spec 6.1: wrong options at least 0.010 from the correct value and at least 0.005 from each other
        wrong = [Decimal(o['value']) for o in options if o['label'] != hits[0]]
        for w in wrong:
            need(abs(w - Decimal(expected)) >= Decimal('0.010'),
                 'Wrong option %s is closer than 0.010 to the correct value %s (spec 6.1)' % (w, expected))
        for i in range(len(wrong)):
            for j in range(i + 1, len(wrong)):
                need(abs(wrong[i] - wrong[j]) >= Decimal('0.005'),
                     'Wrong options %s and %s are closer than 0.005 (spec 6.1)' % (wrong[i], wrong[j]))
        return dict(label=hits[0], recomputed=expected,
                    parameters=dict(common_params, ratio=ratio, density_ratio_unrounded='%.9f' % ratio),
                    method='N/V per table with V from the cell parameters printed in the header (metric tensor, '
                           'closed volume formula); ratio rounded half up to three decimals; CIF asset hashes, '
                           'own table-to-CIF one-to-one matching, space groups, no-H, bond-network dimension (>= 2)')

    # coordination_change
    cns, means, d1s = {}, {}, {}
    for k, c in crystals.items():
        idx = [i for i, e in enumerate(c.elems) if e == X]
        need(idx, 'Crystal %d has no %s atom' % (k, X))
        res = [c.coordination(i, P) for i in idx]
        cns[k] = [r[0] for r in res]
        d1s[k] = [round(r[1], 5) for r in res]
        means[k] = (sum(cns[k]), len(cns[k]))
    t1, g1 = _cn_text(*means[1])
    t2, g2 = _cn_text(*means[2])
    need(Fraction(*means[1]) != Fraction(*means[2]), 'Mean coordination numbers are equal')
    need(t1 != t2, 'Mean coordination numbers display the same (%s)' % t1)
    need(g1 >= CN_ROUND_GUARD and g2 >= CN_ROUND_GUARD,
         '100 x mean CN lies within 1e-9 of a rounding boundary (%.3g, %.3g)' % (g1, g2))
    answer = '%s → %s' % (t1, t2)
    need(all(re.fullmatch(r'\d+(?:\.\d{1,2})? → \d+(?:\.\d{1,2})?', v) for v in values),
         'Option values must read "a → b"')
    hits = [o['label'] for o in options if o['value'] == answer]
    need(len(hits) == 1, 'Recomputed %r matches %d options (need exactly 1)' % (answer, len(hits)))
    need(key['correct_label'] == hits[0], 'Key label %s != recomputed label %s' % (key['correct_label'], hits[0]))
    return dict(label=hits[0], recomputed=answer,
                parameters=dict(common_params, centre=X, partner=P, cn_per_atom=cns, shortest_distance_A=d1s,
                                mean_cn={k: round(means[k][0] / means[k][1], 6) for k in (1, 2)}),
                method='first-shell element per %s atom (0.001 A rule, exactly one, = %s), CN = count within 1.2 d1 '
                       'over periodic images found by vectorised image search, (1.15, 1.30) d1 band guard, '
                       'mean over all %s atoms; CIF hashes, one-to-one table-to-CIF match, space groups, no-H, '
                       'bond-network dimension (>= 2)' % (X, P, X))


CHECKERS = {'polymorph_comparison': polymorph_comparison}
