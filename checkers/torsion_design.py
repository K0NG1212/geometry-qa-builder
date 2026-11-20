"""Independent checker for bond_rotation_design. Written from templates/family-specs/bond_rotation_design.md; no
generation code is imported. A, B, the target and the four bonds are read from the question and the options.

Method (deliberately different from the generator): its own covalent-radius table and adjacency; ring bonds by
Tarjan's bridge finding (low-link numbers) instead of reachability after cutting the bond; the closest approach by a
numerical scan of the rotation angle (Rodrigues rotation, 0.1 degree steps, then a local golden-section refinement)
instead of the closed form on the cylinder around the axis.
"""
import math
import re

from .common import need, verify_hashes, LABELS

TEMPLATE = ('{CONTEXT} You want to bring atom A ({A}) to within {T} Å of atom B ({B}) by rotating one part of the '
            'molecule about exactly one bond: every bond length, every bond angle and every other torsion angle stay as '
            'in the supplied geometry, any rotation angle from 0 to 360° is allowed, and steric clashes are ignored. '
            'Treat a bond as rotatable only when it is not part of any ring and at least one of its two atoms is an sp3 '
            'carbon (a carbon atom with four bonded neighbours); bonded atoms follow the covalent-radius criterion. Exactly '
            'one of the four candidate bonds can achieve the goal. Which bond should you rotate?')
TARGETS = {'2.8', '3.0', '3.2', '3.4', '3.6', '3.8', '4.0'}
RADII = {'H': 0.31, 'C': 0.76, 'N': 0.71, 'O': 0.66, 'S': 1.05, 'Cl': 1.02}     # angstrom; spec 4 (x 1.2)
FACTOR = 1.2
MARGIN, START_MARGIN, MIN_PATH = 0.3, 0.5, 4
DOUBLE_MAX = 1.40            # spec 5.6: an acyclic non-rotatable option is a C/N double bond, shorter than this
EPS = 1e-9


def _regex():
    parts = re.split(r'(\{[A-Z]+\})', TEMPLATE)
    atom = r'(?P<e{0}>[A-Z][a-z]?)(?P<r{0}>\d+), the (?P<n{0}>.+?)'
    slots = {'{CONTEXT}': r'(?P<context>.+?)', '{A}': atom.format('a'), '{B}': atom.format('b'), '{T}': r'(?P<t>\d\.\d)'}
    return re.compile(''.join(slots[p] if p in slots else re.escape(p) for p in parts), re.S)


def _xyz(text):
    lines = text.splitlines()
    need(len(lines) >= 3 and lines[0].strip().isdigit(), 'XYZ header invalid')
    rows = [l.split() for l in lines[2:] if l.strip()]
    need(len(rows) == int(lines[0]), 'XYZ count does not match rows')
    out = []
    for r in rows:
        need(len(r) == 4, 'XYZ row must be element x y z')
        el = r[0][0].upper() + r[0][1:].lower()
        need(el in RADII, 'Element outside the stated radius table: ' + el)
        out.append((el, tuple(float(v) for v in r[1:])))
    return out


def _adjacency(atoms):
    adj = {i: set() for i in range(len(atoms))}
    for i, (ei, pi) in enumerate(atoms):
        for j in range(i + 1, len(atoms)):
            ej, pj = atoms[j]
            if math.dist(pi, pj) <= FACTOR * (RADII[ei] + RADII[ej]) + EPS:
                adj[i].add(j)
                adj[j].add(i)
    return adj


def _bridges(adj):
    """Tarjan: bonds whose removal disconnects the graph (iterative DFS with low-link numbers)."""
    disc, low, out, clock = {}, {}, set(), [0]
    for root in adj:
        if root in disc:
            continue
        disc[root] = low[root] = clock[0]
        clock[0] += 1
        stack = [(root, None, iter(sorted(adj[root])))]
        while stack:
            u, parent, it = stack[-1]
            advanced = False
            for v in it:
                if v == parent:
                    continue
                if v in disc:
                    low[u] = min(low[u], disc[v])
                else:
                    disc[v] = low[v] = clock[0]
                    clock[0] += 1
                    stack.append((v, u, iter(sorted(adj[v]))))
                    advanced = True
                    break
            if not advanced:
                stack.pop()
                if parent is not None:
                    low[parent] = min(low[parent], low[u])
                    if low[u] > disc[parent]:
                        out.add(frozenset((parent, u)))
    return out


def _hops(adj, a, b):
    seen, frontier, n = {a}, [a], 0
    while frontier:
        if b in frontier:
            return n
        n += 1
        nxt = []
        for u in frontier:
            for v in adj[u]:
                if v not in seen:
                    seen.add(v)
                    nxt.append(v)
        frontier = nxt
    return None


def _component(adj, start, x, y):
    seen, stack = {start}, [start]
    while stack:
        u = stack.pop()
        for v in adj[u]:
            if {u, v} == {x, y} or v in seen:
                continue
            seen.add(v)
            stack.append(v)
    return seen


def _rotate(p, origin, axis, theta):
    v = [p[k] - origin[k] for k in range(3)]
    c, s = math.cos(theta), math.sin(theta)
    kxv = [axis[1] * v[2] - axis[2] * v[1], axis[2] * v[0] - axis[0] * v[2], axis[0] * v[1] - axis[1] * v[0]]
    kv = sum(axis[k] * v[k] for k in range(3))
    return tuple(origin[k] + v[k] * c + kxv[k] * s + axis[k] * kv * (1 - c) for k in range(3))


def _closest(pa, pb, px, py):
    """min over theta of |A - R(theta) B|, R the rotation about the x-y axis: scan, then golden-section refine."""
    n = [py[k] - px[k] for k in range(3)]
    norm = math.sqrt(sum(c * c for c in n))
    axis = [c / norm for c in n]
    f = lambda t: math.dist(pa, _rotate(pb, px, axis, t))
    step = math.radians(0.1)
    best = min(range(3600), key=lambda i: f(i * step)) * step
    lo, hi = best - step, best + step
    g = (math.sqrt(5) - 1) / 2
    for _ in range(60):
        m1, m2 = hi - g * (hi - lo), lo + g * (hi - lo)
        if f(m1) < f(m2):
            hi = m2
        else:
            lo = m1
    return min(f(best), f((lo + hi) / 2))


def bond_rotation_design(packet, key):
    q = packet['question']
    m = _regex().fullmatch(q)
    need(m is not None, 'Question does not match the bond_rotation_design template')
    need(m.group('t') in TARGETS, 'Target %s is not one of the stated targets' % m.group('t'))
    target = float(m.group('t'))
    need(len(packet['inputs']) == 1, 'Exactly one input expected')
    [inp] = packet['inputs']
    need(inp['format'] == 'xyz' and inp['unit'] == 'angstrom' and inp['name'].endswith('.xyz'), 'Attachment must be one XYZ')
    paths = verify_hashes(key)
    need(len(paths) == 1, 'Key must name exactly one molecule asset')
    [path] = paths.values()
    need(path.name == inp['name'], 'Attachment name differs from the asset')
    # Independently normalize only the source comment; all coordinate text must match.
    expected_lines = path.read_bytes().decode('utf-8-sig').splitlines(keepends=True)
    expected_lines[1] = re.sub(r', conformer Geom-[^,\r\n]+', '', expected_lines[1])
    need(''.join(expected_lines) == inp['text'], 'Attachment differs from the comment-anonymized asset')

    atoms = _xyz(inp['text'])
    adj = _adjacency(atoms)
    bridges = _bridges(adj)
    a, b = int(m.group('ra')) - 1, int(m.group('rb')) - 1
    need(0 <= a < len(atoms) and 0 <= b < len(atoms) and a != b, 'A or B row out of range')
    need(atoms[a][0] == m.group('ea') and atoms[b][0] == m.group('eb'), 'A or B element differs from the XYZ row')
    need('H' not in (atoms[a][0], atoms[b][0]), 'A and B must be heavy atoms')
    hops = _hops(adj, a, b)
    need(hops is not None and hops >= MIN_PATH, 'A and B must be at least %d bonds apart' % MIN_PATH)
    pa, pb = atoms[a][1], atoms[b][1]
    d0 = math.dist(pa, pb)
    need(d0 >= target + START_MARGIN - EPS, 'Goal (nearly) met before rotation: |AB| = %.3f' % d0)

    sp3c = lambda i: atoms[i][0] == 'C' and len(adj[i]) == 4
    info, hits, between = {}, [], []
    for o in packet['options']:
        mo = re.fullmatch(r'([A-Z][a-z]?)(\d+)–([A-Z][a-z]?)(\d+)', o['value'])
        need(mo is not None, 'Option %s is not "Xi–Yj"' % o['label'])
        x, y = int(mo.group(2)) - 1, int(mo.group(4)) - 1
        need(x < y, 'Option %s: smaller row must come first' % o['label'])
        need(0 <= y < len(atoms) and atoms[x][0] == mo.group(1) and atoms[y][0] == mo.group(3),
             'Option %s elements differ from the XYZ rows' % o['label'])
        need('H' not in (atoms[x][0], atoms[y][0]) and y in adj[x], 'Option %s is not a bond between heavy atoms' % o['label'])
        ring = frozenset((x, y)) not in bridges
        rotatable = not ring and (sp3c(x) or sp3c(y))
        row = dict(bond=o['value'], ring=ring, rotatable=rotatable)
        if not ring and not rotatable:
            need({atoms[x][0], atoms[y][0]} <= {'C', 'N'} and math.dist(atoms[x][1], atoms[y][1]) <= DOUBLE_MAX,
                 'Option %s: acyclic, not rotatable, and not a C/N double bond (rotatability unclear)' % o['label'])
        if rotatable:
            side = _component(adj, x, x, y)
            split = (a in side) != (b in side)
            if split and not {a, b} & {x, y}:
                closest = _closest(pa, pb, atoms[x][1], atoms[y][1])
                between.append(o['label'])
            else:
                closest = d0                       # A on the axis, or A and B on one side: distance cannot change
            row['closest_A'] = round(closest, 4)
            if closest <= target + EPS:
                hits.append((o['label'], closest))
            else:
                need(closest >= target + MARGIN - EPS, 'Option %s fails by less than %.1f A' % (o['label'], MARGIN))
        info[o['label']] = row
    need(list(info) == LABELS, 'Options must be A-D')
    need(len({r['bond'] for r in info.values()}) == 4, 'Duplicate bonds')
    need(len(hits) == 1, '%d candidate bonds achieve the goal (need exactly 1)' % len(hits))
    win, closest = hits[0]
    need(closest <= target - MARGIN + EPS, 'Answer reaches %.3f A, lacks the %.1f A margin' % (closest, MARGIN))
    need(len(between) >= 2, 'No second rotatable bond between A and B: the answer would follow from topology alone')
    need(key['correct_label'] == win, 'Key label %s != recomputed label %s' % (key['correct_label'], win))
    need(key.get('numeric_answer') is None, 'numeric_answer must be None')
    return dict(label=win, recomputed=info[win]['bond'],
                parameters=dict(A=a + 1, B=b + 1, target_A=target, current_AB_A=round(d0, 4), bonds=info),
                method='own covalent-radius graph; Tarjan bridges for ring bonds; numerical Rodrigues rotation scan '
                       '(0.1 deg + golden-section) for the closest approach; margins 0.3 / 0.5 A')


CHECKERS = {'bond_rotation_design': bond_rotation_design}
