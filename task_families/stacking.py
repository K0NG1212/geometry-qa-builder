"""Stacking sequence of one element's layers (spec: templates/family-specs/stacking_sequence.md).

stacking_sequence (perception): consider only the atoms of one element; along the c axis of a hexagonal/trigonal
cell (one atom per layer, triangular net) or the [1 1 1] direction of a cubic cell (face-centred cubic sublattice),
label each layer A, B or C by its lateral position and give the stacking sequence: ...AAAA..., ...ABAB... (hcp,
wurtzite, 2H metal layers), ...ABCABC... (fcc, sphalerite, 3R), ...AABBAABB... (2H chalcogen layers) or
...AABBCCAABBCC... (3R chalcogen layers). Wrong options are what a real misreading gives: 2H and 3R (hcp and fcc)
confused, the cubic cell read along its c axis, one layer only, paired layers merged or split.

The independent checker (checkers/stacking.py) was written from the spec alone.
"""
import math
from fractions import Fraction

from . import kit
from .epitaxy import composition
from .polyhedra import load

VERSION = '0.1.0'
MAX_ATOMS = 120
TOL = 1e-3
MIN_GAP = 0.01
SHOW = {'A': '…AAAA…', 'AB': '…ABAB…', 'ABC': '…ABCABC…', 'AABB': '…AABBAABB…',
        'AABBCC': '…AABBCCAABBCC…', 'ABAC': '…ABACABAC…'}
ALLOWED = ('A', 'AB', 'ABC', 'AABB', 'AABBCC')
QUESTION = ('The table lists every atom of one conventional cell of {NAME} (cell parameters in the first line of the '
            'table). Treat the crystal as infinite and periodic, and consider only the {E} atoms. Along the {DIRECTION} '
            'they form flat layers. Give every layer a letter by its position within the layer plane: layers at the '
            'same position get the same letter, and A, B and C are the three positions of a close-packed triangular '
            'net. Which sequence describes how the {E} layers are stacked along this direction?')
DIRECTION = {'hex': 'c axis', 'cubic': '[1 1 1] direction of the cubic cell'}
LIMITS = '只处理六方 / 三方晶胞沿 c 且每层一个原子、立方晶胞的面心立方子格；字母是相对位置，按规格 4.3 规范化。'
MISREADINGS = (
    ('two_three_layer_confused', 3, '把 2H 和 3R（hcp 和 fcc）混为一谈'),
    ('cell_axis_as_stacking', 3, '沿立方晶胞的 c 轴而不是 [1 1 1] 看，常规晶胞里只有两层'),
    ('single_layer', 2, '只看一层，以为每层都一样'),
    ('pairs_merged', 2, '把位置相同的相邻两层当成一层（或反过来把每层数成两层）'),
)
SWAP = {'AB': 'ABC', 'ABC': 'AB', 'AABB': 'AABBCC', 'AABBCC': 'AABB'}
PAIR = {'AABB': 'AB', 'AABBCC': 'ABC', 'AB': 'AABB', 'ABC': 'AABBCC'}


def frac(x):
    return x % 1.0


def setting(cell):
    p = cell.params
    if abs(p['a'] - p['b']) < 1e-9 and abs(p['alpha'] - 90) < 1e-9 and abs(p['beta'] - 90) < 1e-9 and abs(p['gamma'] - 120) < 1e-9:
        return 'hex'
    if abs(p['a'] - p['b']) < 1e-9 and abs(p['b'] - p['c']) < 1e-9 and all(abs(p[k] - 90) < 1e-9 for k in ('alpha', 'beta', 'gamma')):
        return 'cubic'
    return None


def near(a, b):
    d = abs(frac(a) - frac(b))
    return min(d, 1 - d) <= TOL


def hex_sequence(rows, E):
    """Spec 4.1: raw letter string in increasing z, or ValueError."""
    pts = sorted(((frac(f[2]), frac(f[0]), frac(f[1])) for e, f in rows if e == E))
    layers = []
    for z, x, y in pts:
        if layers and near(z, layers[-1][0][0]):
            layers[-1].append((z, x, y))
        else:
            layers.append([(z, x, y)])
    if len(layers) > 1 and near(layers[0][0][0], layers[-1][0][0]):     # wrap-around at z = 0 / 1
        layers[0] = layers.pop() + layers[0]
    if any(len(l) != 1 for l in layers):
        raise ValueError('A layer of %s holds more than one atom of the table' % E)
    zs = [l[0][0] for l in layers]
    if len(zs) > 1 and min(min(abs(a - b), 1 - abs(a - b)) for a, b in zip(zs, zs[1:] + zs[:1])) < MIN_GAP:
        raise ValueError('Two layers closer than %.2f in z' % MIN_GAP)
    _, x0, y0 = layers[0][0]
    letters = ''
    for (_, x, y), in layers:
        dx, dy = frac(x - x0), frac(y - y0)
        for lab, (u, v) in (('A', (0.0, 0.0)), ('B', (1 / 3, 2 / 3)), ('C', (2 / 3, 1 / 3))):
            if near(dx, u) and near(dy, v):
                letters += lab
                break
        else:
            raise ValueError('Layer offset (%.4f, %.4f) is not a close-packed position' % (dx, dy))
    return letters


def cubic_fcc(rows, E):
    """Spec 4.2: the E sublattice is face-centred cubic."""
    pts = [f for e, f in rows if e == E]
    if len(pts) != 4:
        return False
    want = {(0, 0, 0), (0, 1, 1), (1, 0, 1), (1, 1, 0)}           # in halves
    for base in pts:
        got = set()
        for f in pts:
            d = [frac(a - b) for a, b in zip(f, base)]
            h = tuple(int(round(2 * x)) % 2 for x in d)
            if any(min(abs(x - 0.5 * hh), 1 - abs(x - 0.5 * hh)) > TOL for x, hh in zip(d, h)):
                return False
            got.add(h)
        if got != want:
            return False
    return True


def canonical(seq):
    """Spec 4.3: shortest repeating unit, relabelled in order of appearance, minimal over rotations and reversal."""
    n = len(seq)
    unit = next(seq[:k] for k in range(1, n + 1) if n % k == 0 and seq[:k] * (n // k) == seq)
    best = None
    for s in (unit, unit[::-1]):
        for k in range(len(s)):
            r = s[k:] + s[:k]
            m, out = {}, ''
            for ch in r:
                if ch not in m:
                    m[ch] = 'ABC'[len(m)]
                out += m[ch]
            if best is None or out < best:
                best = out
    return best


def answer(cell, rows, E):
    mode = setting(cell)
    if mode == 'hex':
        u = canonical(hex_sequence(rows, E))
    elif mode == 'cubic':
        if not cubic_fcc(rows, E):
            raise ValueError('The %s sublattice is not face-centred cubic' % E)
        u = 'ABC'
    else:
        raise ValueError('Cell is neither hexagonal/trigonal nor cubic')
    if u not in ALLOWED:
        raise ValueError('Stacking unit %s is not one of %s' % (u, ALLOWED))
    return mode, u


def neutral_name(rows, cod):
    """Spec section 2: the structure is named by its formula and COD number only. COD titles carry polytype labels
    (2H-WS2, 1T-TiS2, gamma-InSe), phase letters (alpha-titanium) and mineral names (wurtzite, tungstenite) that give the
    stacking away (L1 review, gpt-6.1-sol, 2026-11-13)."""
    counts = {}
    for e, _ in rows:
        counts[e] = counts.get(e, 0) + 1
    g = 0
    for n in counts.values():
        g = math.gcd(g, n)
    first = [e for e in ('C', 'H') if e in counts] if 'C' in counts else []
    order = first + sorted(e for e in counts if e not in first)
    formula = ''.join(e + (str(counts[e] // g) if counts[e] // g > 1 else '') for e in order)
    return '%s (COD %s)' % (formula, cod)


def build(spec, root, seed):
    cell, rows, _, _ = load(spec, root)
    spec = dict(spec, name=neutral_name(rows, spec['cod']))
    cell, rows, text, digest = load(spec, root)
    if len(rows) > MAX_ATOMS:
        raise ValueError('More than %d atoms' % MAX_ATOMS)
    E = spec['element']
    mode, u = answer(cell, rows, E)
    wrong = {}
    if u in SWAP:
        wrong['two_three_layer_confused'] = SWAP[u]
    if mode == 'cubic':
        wrong['cell_axis_as_stacking'] = 'AB'
    wrong['single_layer'] = 'A'
    if u in PAIR:
        wrong['pairs_merged'] = PAIR[u]
    others, used = [], {u}
    for rule, plaus, note in MISREADINGS:
        if rule in wrong and wrong[rule] not in used and len(others) < 3:
            used.add(wrong[rule])
            others.append((rule, SHOW[wrong[rule]], '%s，得 %s。' % (note, SHOW[wrong[rule]]), plaus))
    if sum(1 for o in others if o[3] >= 2) < 2:
        raise ValueError('Fewer than two wrong options from registered misreadings')
    fill = sorted((s for s in SHOW if s not in used), key=lambda s: kit.digest('stacking_sequence', spec['id'], s))
    for s in fill[:3 - len(others)]:
        others.append(('other_sequence', SHOW[s], '补位：不是任何登记误读的结果。', 1))
    order = kit.place(('correct', SHOW[u], '按题面规则逐层定字母，最短重复单元 %s。' % u, 3), others,
                      spec.get('target_position'), seed, spec['id'], key=lambda p: p[1])
    options = [dict(label=l, value=p[1]) for l, p in zip(kit.LABELS, order)]
    key = kit.validate_verdicts(options, [p[0] == 'correct' for p in order])
    audit = [dict(label=l, value=p[1], rule=p[0], reason=p[2], is_correct=p[0] == 'correct')
             for l, p in zip(kit.LABELS, order)]
    question = (QUESTION.replace('{NAME}', spec['name']).replace('{E}', E).replace('{DIRECTION}', DIRECTION[mode]))
    raw = hex_sequence(rows, E) if mode == 'hex' else 'ABC'
    return dict(question=question, scope=spec['scope'],
                inputs=[dict(name=spec['id'] + '-cell.txt', format='fractional-cell-table',
                             unit='fractional; a, b, c in angstrom', text=text)],
                numeric=None, options=options, correct_label=key, option_audit=audit, excluded_candidates=[], rank=None,
                checks=dict(element=E, setting=mode, layer_letters=raw, unit=u, misreadings=wrong, limits=LIMITS),
                scales=dict(input_nm=cell.longest / 10, reasoning_nm=cell.longest / 10,
                            reasoning_definition='堆垛方向上的晶胞重复长度'),
                input_hashes={spec['asset']: digest})


# ------------------------------------------------------------------ enumeration support
def isotype(cell, rows):
    p = cell.params
    return (tuple(sorted(n for _, n in composition(rows))), len(rows), round(p['b'] / p['a'], 2),
            round(p['c'] / p['a'], 2), round(p['alpha']), round(p['beta']), round(p['gamma']))


_PLAN = {}


def plan(root, crystals):
    """{cod: [element]} per spec 7: one element per distinct answer in a crystal, isotypes kept once (lowest COD)."""
    if root in _PLAN:
        return _PLAN[root]
    from .cell import read_cif
    seen, out = set(), {}
    for c in sorted(crystals, key=lambda c: int(c['cod'])):
        if c.get('source_kind') == 'xyz_cell' or len(read_cif(root / 'docs' / c['asset'])[1]) > MAX_ATOMS:
            continue
        cell, rows, _, _ = load(dict(asset=c['asset'], name=c['name']), root)
        answers = set()
        for E in sorted({e for e, _ in rows}):
            try:
                _, u = answer(cell, rows, E)
            except ValueError:
                continue
            if u in answers:
                continue
            answers.add(u)
            k = (isotype(cell, rows), u)
            if k in seen:
                continue
            seen.add(k)
            out.setdefault(c['cod'], []).append(E)
    _PLAN[root] = out
    return out
