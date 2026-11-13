"""Independent checker for `stacking_sequence` (spec: templates/family-specs/stacking_sequence.md).
No generation code is imported; every parameter is read from the question text and the table.

Method: the E atoms of the printed table are layered by z (tolerance 0.001, wrap-around at z = 0/1);
each layer's in-plane offset to the lowest layer is classified as A/B/C; the layer string is reduced to
its shortest repeating unit and written in a canonical form (all cyclic shifts and reversals,
relabelled by first appearance, lexicographically smallest). Cubic cells: the E sublattice must be the
four face-centred translations, giving ABC along [1 1 1].
"""
import re

from .common import need, verify_hashes, packet_shape, LABELS

# Spec section 2 (L1 review, 2026-11-13): no polytype label anywhere in the question (2H, 3R, 1T, 1T', 4H, 6H, 15R ...),
# and the structure is named only as "<formula> (COD <number>)".
POLYTYPE = re.compile(r"(?<![A-Za-z0-9])\d{1,2}[HRTCOM](?:[′'’]|(?![a-z]))")
NEUTRAL_NAME = re.compile(r'(?P<formula>(?:[A-Z][a-z]?\d*)+) \(COD (?P<cod>\d{7})\)')


def hill_formula(rows):
    """Reduced composition of the table in Hill order (C, H first when C is present, then alphabetical)."""
    counts = {}
    for e, _ in rows:
        counts[e] = counts.get(e, 0) + 1
    g = 0
    for n in counts.values():
        while n:
            g, n = n, g % n
    first = ['C', 'H'] if 'C' in counts else []
    order = [e for e in first if e in counts] + sorted(e for e in counts if e not in first)
    return ''.join(e + (str(counts[e] // g) if counts[e] // g > 1 else '') for e in order)
from . import cells

ELLIPSIS = '…'
SIX = ['AAAA', 'ABAB', 'ABCABC', 'AABBAABB', 'AABBCCAABBCC', 'ABACABAC']
SIX_OPTIONS = [ELLIPSIS + s + ELLIPSIS for s in SIX]
UNIT_TO_OPTION = {'A': SIX_OPTIONS[0], 'AB': SIX_OPTIONS[1], 'ABC': SIX_OPTIONS[2],
                  'AABB': SIX_OPTIONS[3], 'AABBCC': SIX_OPTIONS[4]}
DIRECTIONS = ('c axis', '[1 1 1] direction of the cubic cell')
TOL = 0.001
EPS = 1e-9
MIN_GAP = 0.01
MAX_ATOMS = 120

_TEXT = ('The table lists every atom of one conventional cell of {NAME} (cell parameters in the first line of the '
         'table). Treat the crystal as infinite and periodic, and consider only the {E} atoms. Along the {DIRECTION} '
         'they form flat layers. Give every layer a letter by its position within the layer plane: layers at the same '
         'position get the same letter, and A, B and C are the three positions of a close-packed triangular net. '
         'Which sequence describes how the {E} layers are stacked along this direction?')
_parts = re.split(r'(\{NAME\}|\{E\}|\{DIRECTION\})', _TEXT)
_regex, _seen_e = '', False
for _p in _parts:
    if _p == '{NAME}':
        _regex += r'(?P<name>.+)'
    elif _p == '{E}':
        _regex += r'(?P<e>[A-Z][a-z]?)' if not _seen_e else r'(?P=e)'
        _seen_e = True
    elif _p == '{DIRECTION}':
        _regex += r'(?P<dir>c axis|\[1 1 1\] direction of the cubic cell)'
    else:
        _regex += re.escape(_p)
TEMPLATE = re.compile(_regex)
TABLE_HEAD = re.compile(r'(?P<name>.+); cell a = \d+\.\d{5} b = \d+\.\d{5} c = \d+\.\d{5} angstrom,'
                        r' alpha = \d+\.\d{3} beta = \d+\.\d{3} gamma = \d+\.\d{3} degree;'
                        r' (?P<n>\d+) atoms; element x y z \(fractional\)')

OFFSETS = {'A': (0.0, 0.0), 'B': (1 / 3, 2 / 3), 'C': (2 / 3, 1 / 3)}
FCC_SHIFTS = [(0.0, 0.5, 0.5), (0.5, 0.0, 0.5), (0.5, 0.5, 0.0)]


def _cd(a, b):
    """Circular distance on [0, 1)."""
    d = abs(a - b) % 1.0
    return min(d, 1.0 - d)


def _shortest_unit(s):
    n = len(s)
    for d in range(1, n + 1):
        if n % d == 0 and s[:d] * (n // d) == s:
            return s[:d]
    return s


def _relabel(s):
    mapping = {}
    for ch in s:
        if ch not in mapping:
            mapping[ch] = 'ABC'[len(mapping)]
    return ''.join(mapping[ch] for ch in s)


def _canonical(u):
    cands = []
    for w in (u, u[::-1]):
        for i in range(len(w)):
            cands.append(_relabel(w[i:] + w[:i]))
    return min(cands)


def _layers(zs):
    """Cluster values (mod 1) into layers: neighbours within TOL chain together, wrap-around at 0/1.
    Returns a list of layers, each a list of (index, unwrapped z), ordered from lowest z."""
    order = sorted(range(len(zs)), key=lambda i: zs[i] % 1.0)
    clusters = [[order[0]]]
    for i in order[1:]:
        if zs[i] % 1.0 - zs[clusters[-1][-1]] % 1.0 <= TOL + EPS:
            clusters[-1].append(i)
        else:
            clusters.append([i])
    out = [[(i, zs[i] % 1.0) for i in c] for c in clusters]
    if len(out) > 1 and (out[0][0][1] + 1.0) - out[-1][-1][1] <= TOL + EPS:
        out[0] = [(i, z - 1.0) for i, z in out.pop()] + out[0]      # the topmost cluster continues below z = 0
    return out


def stacking_sequence(packet, key):
    packet_shape(packet)
    q = packet['question'].strip()
    m = TEMPLATE.fullmatch(q)
    need(m is not None, 'Question does not match the stacking_sequence template (spec section 2)')
    name, el, direction = m.group('name'), m.group('e'), m.group('dir')
    need(POLYTYPE.search(q) is None, 'Question carries a polytype label %r (spec section 2)' % (POLYTYPE.search(q) or [''])[0])
    neutral = NEUTRAL_NAME.fullmatch(name)
    need(neutral is not None, 'Structure name %r is not "<formula> (COD <number>)" (spec section 2)' % name)
    need(direction in DIRECTIONS, 'Direction is not one of the two allowed strings')

    tables = [i for i in packet['inputs'] if i['format'] == 'fractional-cell-table']
    need(len(packet['inputs']) == 1 and len(tables) == 1, 'Need exactly one fractional-cell-table input')
    text = tables[0]['text']
    head = TABLE_HEAD.fullmatch(text.splitlines()[0].strip())
    need(head is not None, 'Table header does not follow the six-parameter format (spec section 3)')
    need(head.group('name') == name, 'Structure name differs between question and table')
    params, rows = cells.parse_table(text)
    need(params is not None, 'Table lacks the six-parameter cell header')
    need(len(rows) == int(head.group('n')), 'Header atom count differs from the table rows')
    need(len(rows) <= MAX_ATOMS, 'Cell has %d atoms (limit %d)' % (len(rows), MAX_ATOMS))
    need(all(len(f) == 3 and all(0 <= x < 1 for x in f) for _, f in rows), 'Fractional coordinates outside [0,1)')

    # Provenance: the table is exactly the symmetry-expanded CIF named in the key.
    paths = verify_hashes(key)
    need(len(paths) == 1, 'Answer key must name exactly one source CIF')
    [path] = paths.values()
    need(path.suffix == '.cif', 'Source asset is not a CIF')
    cif_atoms = cells.same_cell(params, rows, path)
    need(neutral.group('cod') == path.stem, 'COD number in the name differs from the source CIF %s' % path.name)
    need(neutral.group('formula') == hill_formula(rows),
         'Formula in the name %s differs from the table composition %s' % (neutral.group('formula'), hill_formula(rows)))

    # Cell shape against the direction (spec 4.1 / 4.2).
    p = params
    hexagonal = (abs(p['a'] - p['b']) < EPS and abs(p['alpha'] - 90) < EPS and abs(p['beta'] - 90) < EPS
                 and abs(p['gamma'] - 120) < EPS)
    cubic = (abs(p['a'] - p['b']) < EPS and abs(p['b'] - p['c']) < EPS
             and all(abs(p[k] - 90) < EPS for k in ('alpha', 'beta', 'gamma')))
    if direction == 'c axis':
        need(hexagonal, 'Direction "c axis" needs a hexagonal cell header (a = b, 90, 90, 120)')
    else:
        need(cubic, 'Direction [1 1 1] needs a cubic cell header (a = b = c, 90, 90, 90)')

    atoms = [f for e, f in rows if e == el]
    need(atoms, 'No %s atom in the table' % el)

    if direction == 'c axis':
        layers = _layers([f[2] for f in atoms])
        need(all(len(l) == 1 for l in layers), 'A layer holds %s %s atoms (need exactly one each)'
             % ('/'.join(str(len(l)) for l in layers), el))
        zs = [l[0][1] for l in layers]
        n = len(layers)
        if n > 1:
            gaps = [b - a for a, b in zip(zs, zs[1:])] + [zs[0] + 1.0 - zs[-1]]
            need(min(gaps) >= MIN_GAP - EPS, 'Adjacent layers closer than 0.01 in z (%.5f)' % min(gaps))
        x0, y0 = atoms[layers[0][0][0]][:2]
        letters = ''
        for l in layers:
            x, y = atoms[l[0][0]][:2]
            hit = [k for k, (ox, oy) in OFFSETS.items() if _cd(x - x0, ox) <= TOL + EPS and _cd(y - y0, oy) <= TOL + EPS]
            need(len(hit) == 1, 'Layer offset (%.5f, %.5f) is not A, B or C' % ((x - x0) % 1, (y - y0) % 1))
            letters += hit[0]
        method = 'z layering (tol 0.001, wrap-around), in-plane offsets A/B/C, shortest unit, canonical form'
    else:
        need(len(atoms) == 4, 'Cubic fcc test needs exactly 4 %s atoms, got %d' % (el, len(atoms)))
        for i in range(4):
            for j in range(i + 1, 4):
                d = [atoms[j][k] - atoms[i][k] for k in range(3)]
                need(any(all(_cd(d[k], s[k]) <= TOL + EPS for k in range(3)) for s in FCC_SHIFTS),
                     'E atoms %d and %d differ by %s, not a face-centring translation' % (i, j, [round(x % 1, 5) for x in d]))
        letters = 'ABC'
        zs = sorted(f[2] for f in atoms)
        method = 'cubic cell: E sublattice tested to be face-centred cubic, so ABC along [1 1 1]'

    unit = _canonical(_shortest_unit(letters))
    need(unit in UNIT_TO_OPTION, 'Canonical unit %s is not one of A, AB, ABC, AABB, AABBCC' % unit)
    answer = UNIT_TO_OPTION[unit]

    values = [o['value'] for o in packet['options']]
    need(len(values) == 4 and len(set(values)) == 4, 'Options must be four distinct strings')
    need(all(v in SIX_OPTIONS for v in values), 'An option is not one of the six allowed sequences')
    hits = [o['label'] for o in packet['options'] if o['value'] == answer]
    need(len(hits) == 1, 'Recomputed answer %s matches %d options (need exactly 1)' % (answer, len(hits)))
    need(key['correct_label'] == hits[0], 'Key label %s != recomputed label %s' % (key['correct_label'], hits[0]))
    need(hits[0] in LABELS, 'Bad label')
    need(key.get('numeric_answer') is None, 'numeric_answer must be None for this family')

    return dict(label=hits[0], recomputed=answer,
                parameters=dict(element=el, direction=direction, setting='hexagonal' if direction == 'c axis' else 'cubic',
                                layer_letters=letters, unit=unit, layers_per_cell=len(letters),
                                layer_z=[round(z, 5) for z in zs], cell=params, cif_atoms=cif_atoms),
                method=method)


CHECKERS = {'stacking_sequence': stacking_sequence}
