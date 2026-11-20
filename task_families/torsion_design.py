"""Single-bond rotation design (spec: templates/family-specs/bond_rotation_design.md).

bond_rotation_design (design): one QM7-X molecule (DFTB3+MBD-optimized XYZ, coordinates unchanged), two named
heavy atoms A and B that are at least four bonds apart, and a contact target T. Rotating part of the molecule about
one bond (every bond length, bond angle and other torsion fixed, clashes ignored) moves B on a circle around that
bond's axis; choose the one candidate bond whose rotation can bring A to within T of B. A bond is rotatable only when
it is in no ring and has an sp3 carbon (four bonded neighbours) at one end -- the rule is printed in the question.

Wrong options are what a real misreading picks: another rotatable bond on the A-B path whose circle stays too far
(geometry not checked), a bond at A or B (A or B sits on the axis, so the distance cannot change), a rotatable bond
that does not lie between A and B, a ring bond or a C=C / C=N double bond on the path (rotation forbidden).

The independent checker (checkers/torsion_design.py) recomputes with its own graph code (bridge finding by
low-link) and a numerical rotation scan instead of the closed form used here.
"""
import itertools
import math
import re

from . import chem_names, kit

VERSION = '0.1.0'
MARGIN = 0.3                  # A: answer reaches T - 0.3; competing rotors stay >= T + 0.3 (spec 5.2, 5.3)
START_MARGIN = 0.5            # the goal is not met before rotation: |AB| >= T + 0.5 (spec 5.1)
TARGETS = (2.8, 3.0, 3.2, 3.4, 3.6, 3.8, 4.0)     # contact targets offered, angstrom (spec 2)
DOUBLE_MAX = 1.40             # a non-rotatable acyclic option is a C=C / C=N / N=N bond no longer than this (spec 5.6)
MIN_PATH_BONDS = 4           # A and B at least four bonds apart, so two interior bonds can compete
PER_MOLECULE = 12             # proposals kept per molecule (kit.digest order); selection takes at most 4
QUESTION = ('{CONTEXT} You want to bring atom A ({A}) to within {T} \xc5 of atom B ({B}) by rotating one part of the '
            'molecule about exactly one bond: every bond length, every bond angle and every other torsion angle stay as '
            'in the supplied geometry, any rotation angle from 0 to 360\xb0 is allowed, and steric clashes are ignored. '
            'Treat a bond as rotatable only when it is not part of any ring and at least one of its two atoms is an sp3 '
            'carbon (a carbon atom with four bonded neighbours); bonded atoms follow the covalent-radius criterion. Exactly '
            'one of the four candidate bonds can achieve the goal. Which bond should you rotate?')
LIMITS = ('刚性扭转模型：只绕一根键转，键长、键角与其余二面角不变；不计位阻、扭转能垒与构象能量；'
          '「可旋转」按题面规则（不在环内、至少一端是 sp3 碳），共轭单键与酰胺 C–N 一律不出现在选项里。')
PLAUSIBILITY = dict(insufficient_rotation=3, double_bond=3, axis_bond=2, ring_bond=2, off_path_bond=1)
PREFERENCE = ('insufficient_rotation', 'double_bond', 'axis_bond', 'ring_bond', 'off_path_bond')


# ------------------------------------------------------------------ geometry
def axis_reach(points, a, b, x, y):
    """(min, max) of |A B| when B turns about the x-y axis and A stays: closed form on the cylinder around the axis."""
    u = kit.sub(points[y], points[x])
    n = kit.norm(u)
    u = tuple(c / n for c in u)

    def cylinder(p):
        v = kit.sub(points[p], points[x])
        h = kit.dot(v, u)
        return h, math.sqrt(max(0.0, kit.dot(v, v) - h * h))

    ha, ra = cylinder(a)
    hb, rb = cylinder(b)
    return math.hypot(ha - hb, ra - rb), math.hypot(ha - hb, ra + rb)


class Graph:
    """Connectivity (kit.bond_graph), bond orders and rings (chem_names), and side splits for one geometry."""

    def __init__(self, elements, points, charge):
        self.elements, self.points = elements, points
        self.names = chem_names.Molecule(elements, points, charge)
        self.edges = self.names.edges
        self.adj = {i: set() for i in range(len(elements))}
        for i, j in self.edges:
            self.adj[i].add(j)
            self.adj[j].add(i)
        self._side = {}

    def bonded(self, i, j):
        return (min(i, j), max(i, j)) in self.edges

    def side(self, start, cut):
        """Atoms reachable from start without crossing the bond cut (cached per start and bond)."""
        k = (start, frozenset(cut))
        if k not in self._side:
            self._side[k] = self._walk(start, cut)
        return self._side[k]

    def _walk(self, start, cut):
        seen, stack = {start}, [start]
        while stack:
            u = stack.pop()
            for v in self.adj[u]:
                if v in seen or {u, v} == set(cut):
                    continue
                seen.add(v)
                stack.append(v)
        return seen

    def in_ring(self, x, y):
        return y in self.side(x, (x, y))

    def sp3_carbon(self, i):
        return self.elements[i] == 'C' and len(self.adj[i]) == 4

    def rotatable(self, x, y):
        return not self.in_ring(x, y) and (self.sp3_carbon(x) or self.sp3_carbon(y))

    def path(self, a, b):
        prev, queue = {a: None}, [a]
        for u in queue:
            for v in sorted(self.adj[u]):
                if v not in prev:
                    prev[v] = u
                    queue.append(v)
        if b not in prev:
            return None
        out = [b]
        while out[-1] != a:
            out.append(prev[out[-1]])
        return out[::-1]

    def heavy(self, i):
        return self.elements[i] != 'H'


def describe(g, a, b, x, y):
    """Classification of candidate bond x-y for the goal A-B (spec 4 and 6). None if the bond may not be offered."""
    if not (g.heavy(x) and g.heavy(y) and g.bonded(x, y)):
        return None
    d0 = math.dist(g.points[a], g.points[b])
    row = dict(bond=(x, y), d0=d0, reach=None)
    if g.in_ring(x, y):
        return dict(row, kind='ring_bond', rotatable=False)
    order = g.names.bond_order(x, y)
    rot = g.rotatable(x, y)
    if not rot:
        # Only genuine acyclic double bonds may appear as non-rotatable options; a conjugated single bond, an amide
        # C-N or a triple bond would make "rotatable" a matter of opinion.
        if order != 2 or len(g.adj[x]) < 2 or len(g.adj[y]) < 2:
            return None
        if not {g.elements[x], g.elements[y]} <= {'C', 'N'} or math.dist(g.points[x], g.points[y]) > DOUBLE_MAX:
            return None
        if any(sum(g.heavy(k) for k in g.adj[i]) < 2 for i in (x, y)):
            return None
    elif order != 1:
        return None
    side = g.side(x, (x, y))
    separates = (a in side) != (b in side)
    on_axis = bool({a, b} & {x, y})
    if separates and not on_axis:
        row['reach'] = axis_reach(g.points, a, b, x, y)
    if not rot:
        return dict(row, kind='double_bond', rotatable=False, separates=separates, on_axis=on_axis)
    if not separates:
        return dict(row, kind='off_path_bond', rotatable=True, separates=False, on_axis=on_axis)
    if on_axis:
        return dict(row, kind='axis_bond', rotatable=True, separates=True, on_axis=True)
    return dict(row, kind='rotor', rotatable=True, separates=True, on_axis=False)


def achieves(r, target):
    return r['kind'] == 'rotor' and r['reach'][0] <= target


def label(g, bond):
    x, y = sorted(bond)
    return '%s%d–%s%d' % (g.elements[x], x + 1, g.elements[y], y + 1)


REASON = {
    'insufficient_rotation': '在 A 与 B 之间、可旋转，但绕它转动时 A–B 最近只能到 %.2f Å（目标 %.1f Å）：只看「在路径上」、没算几何会误选。',
    'double_bond': '这是双键，按题面规则不可旋转%s：把双键当单键会误选。',
    'axis_bond': '连着 %s（该原子在转轴上），绕它转动 A–B 距离恒为 %.2f Å：以为「转紧挨着的那根键」就能挪动它会误选。',
    'ring_bond': '这根键在环内，按题面规则不可旋转：忽略成环约束会误选。',
    'off_path_bond': '可旋转，但 A 与 B 在它同一侧，转动时 A–B 距离恒为 %.2f Å：不看拓扑、随便转一根键会误选。',
}


def reason(g, r, k, target, a, b):
    if k == 'insufficient_rotation':
        return REASON[k] % (r['reach'][0], target)
    if k == 'double_bond':
        extra = '（若能转，A–B 最近可到 %.2f Å）' % r['reach'][0] if r['reach'] else ''
        return REASON[k] % extra
    if k == 'axis_bond':
        end = a if a in r['bond'] else b
        return REASON[k] % ('%s%d' % (g.elements[end], end + 1), r['d0'])
    if k == 'ring_bond':
        return REASON[k]
    return REASON[k] % r['d0']


def distractor_kind(r, target):
    if r['kind'] == 'rotor':
        return 'insufficient_rotation' if r['reach'][0] >= target + MARGIN else None
    return r['kind']


def plausibility(r, kind, target):
    if kind == 'double_bond':
        return 3 if r['reach'] and r['reach'][0] <= target - MARGIN else 2
    return PLAUSIBILITY[kind]


def assess(g, a, b, bonds, target):
    """(answer row, [(kind, row)] for the three others); ValueError when spec section 5 is not met."""
    if not (g.heavy(a) and g.heavy(b)) or a == b:
        raise ValueError('A and B must be two different heavy atoms')
    path = g.path(a, b)
    if path is None or len(path) - 1 < MIN_PATH_BONDS:
        raise ValueError('A and B must be at least %d bonds apart' % MIN_PATH_BONDS)
    d0 = math.dist(g.points[a], g.points[b])
    if d0 < target + START_MARGIN:
        raise ValueError('The goal is already (nearly) met before rotation')
    rows = []
    for x, y in bonds:
        r = describe(g, a, b, x, y)
        if r is None:
            raise ValueError('Bond %d-%d may not be offered (not a heavy-atom bond, or rotatability unclear)' % (x + 1, y + 1))
        rows.append(r)
    if len({tuple(sorted(r['bond'])) for r in rows}) != 4:
        raise ValueError('Four distinct bonds required')
    ok = [r for r in rows if achieves(r, target)]
    if len(ok) != 1:
        raise ValueError('Exactly one candidate bond must achieve the goal, found %d' % len(ok))
    w = ok[0]
    if w['reach'][0] > target - MARGIN:
        raise ValueError('Answer reaches %.3f A, not %.1f A below the target' % (w['reach'][0], MARGIN))
    others = []
    for r in rows:
        if r is w:
            continue
        kind = distractor_kind(r, target)
        if kind is None:
            raise ValueError('A competing rotatable bond reaches within %.1f A of the target' % MARGIN)
        others.append((kind, r))
    if not any(k == 'insufficient_rotation' for k, _ in others):
        raise ValueError('No competing rotatable bond on the path: the answer would follow from topology alone')
    if sum(plausibility(r, k, target) >= 2 for k, r in others) < 2:
        raise ValueError('Fewer than two wrong options come from a plausible misreading')
    return w, others


def build(spec, root, seed):
    if not str(spec.get('molecule', '')).startswith('QM7X-') or spec.get('charge', 0) != 0:
        raise ValueError('bond_rotation_design takes neutral QM7-X molecules only')
    path = root / 'docs' / spec['asset']
    raw = path.read_bytes()
    text = raw.decode('utf-8-sig')
    # Only the comment is anonymized; source hashes retain the original asset bytes.
    visible_lines = text.splitlines(keepends=True)
    visible_lines[1] = re.sub(r', conformer Geom-[^,\r\n]+', '', visible_lines[1])
    visible_text = ''.join(visible_lines)
    elements, points = kit.parse_xyz(text)
    g = Graph(elements, points, spec.get('charge', 0))
    a, b = [r - 1 for r in spec['ends']]
    bonds = [(x - 1, y - 1) for x, y in spec['bonds']]
    target = float(spec['target'])
    if target not in TARGETS:
        raise ValueError('Target %.1f A is not one of the stated targets' % target)
    if len(bonds) != 4:
        raise ValueError('Four candidate bonds required')
    names = [g.names.atom(i) for i in (a, b)]
    if None in names:
        raise ValueError('A or B sits on an atom the naming rules do not recognise')
    w, others = assess(g, a, b, bonds, target)
    order = kit.place(('correct', label(g, w['bond']),
                       '可旋转、位于 A 与 B 之间，绕它转动时 A–B 最近可到 %.2f Å ≤ %.1f Å（当前 %.2f Å）。'
                       % (w['reach'][0], target, w['d0']), 3, w),
                      [(k, label(g, r['bond']), reason(g, r, k, target, a, b), plausibility(r, k, target), r) for k, r in others],
                      spec.get('target_position'), seed, spec['id'], key=lambda p: p[1])
    options = [dict(label=l, value=p[1]) for l, p in zip(kit.LABELS, order)]
    key = kit.validate_verdicts(options, [p[0] == 'correct' for p in order])
    audit = [dict(label=l, value=p[1], rule=p[0], reason=p[2], is_correct=p[0] == 'correct', plausibility=p[3])
             for l, p in zip(kit.LABELS, order)]
    question = (QUESTION.replace('{CONTEXT}', spec['context']).replace('{A}', names[0]).replace('{B}', names[1])
                .replace('{T}', '%.1f' % target))
    rows = [dict(bond=label(g, p[4]['bond']), kind=p[4]['kind'], rotatable=p[4]['rotatable'],
                 reach_min_A=None if not p[4]['reach'] else round(p[4]['reach'][0], 4),
                 reach_max_A=None if not p[4]['reach'] else round(p[4]['reach'][1], 4)) for p in order]
    d0 = w['d0']
    return dict(question=question, scope=spec['scope'],
                inputs=[dict(name=path.name, format='xyz', unit='angstrom', text=visible_text)],
                numeric=None, options=options, correct_label=key, option_audit=audit, excluded_candidates=[], rank=None,
                checks=dict(A=names[0], B=names[1], target_A=target, current_AB_A=round(d0, 4), margin_A=MARGIN,
                            path_bonds=len(g.path(a, b)) - 1, bonds=rows, limits=LIMITS),
                scales=dict(input_nm=kit.dmax(points) / 10, reasoning_nm=d0 / 10,
                            reasoning_definition='目标原子 A、B 之间的当前距离'),
                input_hashes={spec['asset']: kit.sha256(raw)})


# ------------------------------------------------------------------ enumeration support
def candidate_sets(elements, points, charge, context):
    """[(a, b, target, [four bonds])] with 0-based rows; the answer bond first. One set per (A, B) pair: the target is
    the kit.digest pick among TARGETS that meet spec 5; the wrong bonds follow PREFERENCE, one per class first, then
    any remaining class in the same order; within a class the most confusable first (see the sort below). Option
    sets repeat no earlier set of the same molecule (audit U1)."""
    g = Graph(elements, points, charge)
    heavy = [i for i in range(len(elements)) if g.heavy(i) and g.names.atom(i) is not None]
    bonds = sorted(e for e in g.edges if g.heavy(e[0]) and g.heavy(e[1]))
    out, seen = [], set()
    for a, b in itertools.combinations(heavy, 2):
        p = g.path(a, b)
        if p is None or len(p) - 1 < MIN_PATH_BONDS:
            continue
        rows = [r for r in (describe(g, a, b, x, y) for x, y in bonds) if r is not None]
        rotors = sorted((r for r in rows if r['kind'] == 'rotor'), key=lambda r: r['reach'][0])
        if len(rotors) < 2:
            continue
        d0 = rows[0]['d0'] if rows else math.dist(points[a], points[b])
        fits = [t for t in TARGETS if d0 >= t + START_MARGIN and rotors[0]['reach'][0] <= t - MARGIN
                and rotors[1]['reach'][0] >= t + MARGIN]
        if not fits:
            continue
        target = min(fits, key=lambda t: kit.digest('bond_rotation_design', context, a, b, t))
        answer = rotors[0]
        pool = []
        for r in rows:
            if r is answer:
                continue
            kind = distractor_kind(r, target)
            if kind is not None and (r['kind'] != 'rotor' or r['reach'][0] >= target + MARGIN):
                pool.append((kind, r))
        # Most confusable first: the competing rotor whose closest approach is nearest the target; ring, double and
        # off-path bonds that touch the A-B path before those elsewhere in the molecule; then kit.digest order.
        on_path = set(p)
        pool.sort(key=lambda t: (round(t[1]['reach'][0], 6) if t[0] == 'insufficient_rotation' else 0.0,
                                 not set(t[1]['bond']) & on_path,
                                 kit.digest('bond_rotation_design', context, a, b, str(t[1]['bond']))))
        chosen = []
        for rnd in range(2):
            for kind in PREFERENCE:
                for k, r in pool:
                    if len(chosen) == 3:
                        break
                    if k == kind and r not in [c for _, c in chosen]:
                        chosen.append((k, r))
                        break
        if len(chosen) != 3:
            continue
        options = [answer['bond']] + [r['bond'] for _, r in chosen]
        key = frozenset(tuple(sorted(x)) for x in options)
        if key in seen:
            continue
        try:
            assess(g, a, b, options, target)
        except ValueError:
            continue
        seen.add(key)
        out.append((a, b, target, options))
    out.sort(key=lambda s: kit.digest('bond_rotation_design/keep', context, s[0], s[1]))
    return out[:PER_MOLECULE]
