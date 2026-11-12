"""Intercalation host choice (spec: templates/family-specs/intercalation_choice.md, F4).

intercalation_choice (design): a guest ion and four layered hosts; the answer is the host whose van der Waals gap needs
the smallest rigid expansion before the guest fits at the gap's best mid-plane site. Layers and gaps are those of
layer_gap (task_families/layers.py); the site is the candidate point with the largest clearance (distance to a gap-face
atom minus its ionic radius); the expansion follows from each face atom's in-plane and normal offsets. Principle 9:
nothing is intercalated -- only the host's existing gap geometry and Shannon radii are used.
"""
import itertools
import math
from functools import reduce

import numpy as np

from . import kit
from .layers import analyse, levels
from .polyhedra import image_range, load

VERSION = '0.1.0'
GUESTS = {'Li': ('Li⁺', '0.76'), 'Na': ('Na⁺', '1.02'), 'K': ('K⁺', '1.38'), 'Cu': ('Cu⁺', '0.77'),
          'Ag': ('Ag⁺', '1.15'), 'Mg': ('Mg²⁺', '0.72')}
ANIONS = {'S': ('S²⁻', '1.84'), 'Se': ('Se²⁻', '1.98'), 'Te': ('Te²⁻', '2.21')}
MARGIN = 0.10                # angstrom (spec 6)
FLAT_STEP = 1.0              # angstrom: a gap face must sit this far from the next atomic plane of its layer
FACE_TOL = 1e-6              # fractional u
TRIANGLE = 1.2               # same-face triangles: sides at most this x the face's shortest in-plane distance
IMAGE_RADIUS, SITE_RADIUS = 16.0, 8.0
QUESTION = ('Tables 1–4 list every atom of one conventional cell of four layered host crystals (cell parameters in the '
            'first line of each table). Treat each crystal as infinite and periodic. The shortest distance of an atom is its '
            'distance to the nearest other atom; the first-shell elements of an atom are the elements whose nearest atom lies '
            'within 0.001 Å of its shortest distance. Two atoms are bonded if, for at least one of them, the other atom\'s '
            'element is one of its first-shell elements and their distance is at most 1.2 times its shortest distance. In '
            'every host the layers are stacked along the (0 0 1) planes: a plane of this family can lie between two layers '
            'without crossing any bond, and the van der Waals gap lies between the outermost atomic planes (the gap faces) of '
            'two adjacent layers. A %s ion (radius %s Å) is to be placed on the mid-plane of the gap, at the candidate '
            'site with the largest clearance. Candidate sites are the points of the mid-plane directly above or below any '
            'atom, and the centroids of any three atoms of one gap face whose pairwise distances parallel to the planes are '
            'all at most 1.2 times the shortest such distance between atoms of that face. The clearance of a point is the '
            'smallest value, over the atoms of both gap faces, of its distance to the atom minus the atom\'s ionic radius '
            '(%s). The layers then move apart rigidly along the normal, keeping the site on the mid-plane; the expansion is '
            'the smallest increase of the gap width that makes the clearance at the site at least %s Å. Which host '
            'needs the smallest expansion?')
LIMITS = ('刚性层、位点固定在中面的硬球模型；不计层滑移、电荷转移与客体极化；六配位离子半径；扩张量是几何下限。')
MISREADINGS = (
    ('largest_gap', 3, '选范德华间隙最宽的宿主', 'gap', True),
    ('largest_interlayer_spacing', 3, '选层间距最大的宿主', 'spacing', True),
    ('vertical_only', 2, '只算正对的两个面原子（比 g − 2r）', 'vertical', True),
    ('largest_lattice_c', 2, '选晶格常数 c 最大的宿主', 'c', True),
)


def composition(rows):
    counts = {}
    for e, _ in rows:
        counts[e] = counts.get(e, 0) + 1
    g = reduce(math.gcd, counts.values())
    return tuple(sorted((e, n // g) for e, n in counts.items()))


class Host:
    """One host table and its gap geometry (spec section 4, steps 1-3); raises ValueError when not admissible."""

    def __init__(self, root, asset, name):
        self.cell, self.rows, self.text, self.digest = load(dict(asset=asset, name=name), root)
        self.asset, self.name = asset, name
        self.composition = composition(self.rows)
        a = analyse(self.cell, self.rows)
        if tuple(a['hkl']) != (0, 0, 1):
            raise ValueError('Stacking family %s is not (0 0 1)' % (a['hkl'],))
        self.gap, self.spacing, self.d = a['gap'], a['spacing'], a['d']
        self.c = self.cell.params['c']
        lo, hi = a['lo'], a['hi']
        # Flat gap faces only: in the distorted 1T'-MoTe2 and Td-WTe2 the face Te sit at two heights 0.61 A apart, so the
        # outermost plane holds only half of them and the site depends on which half counts (the independent checker
        # disagreed on all six 1T'-MoTe2 answers, 2026-11-12). Flat faces sit 1.4-1.8 A above the next atomic plane.
        lv = levels(self.rows, (0, 0, 1))
        around = sorted(lv + [x + 1 for x in lv] + [x - 1 for x in lv])
        step = min(lo - max(x for x in around if x < lo - 1e-9), min(x for x in around if x > hi + 1e-9) - hi) * self.d
        if step < FLAT_STEP:
            raise ValueError('Corrugated gap face: next atomic plane %.2f A from the face' % step)
        L = np.array(self.cell.vectors)
        normal = np.array([0.0, 0.0, 1.0]) @ np.array(self.cell.reciprocal)
        normal /= np.linalg.norm(normal)
        proj = lambda q: q - np.dot(q, normal) * normal
        shifts = [np.array(t, dtype=float) for t in itertools.product(*image_range(self.cell, IMAGE_RADIUS))]
        faces, points = {'lo': [], 'hi': []}, []
        for e, f in self.rows:
            for t in shifts:
                g = np.array(f) + t
                q = g @ L
                if np.linalg.norm(proj(q)) > IMAGE_RADIUS:
                    continue
                points.append(proj(q))
                u = float(g[2])
                if abs(u - lo) <= FACE_TOL:
                    faces['lo'].append((e, q))
                if abs(u - hi) <= FACE_TOL:
                    faces['hi'].append((e, q))
        elements = {e for k in faces for e, _ in faces[k]}
        if not elements or any(e not in ANIONS for e in elements):
            raise ValueError('Gap faces are not all S, Se or Te: %s' % sorted(elements))
        self.face_elements = sorted(elements, key=lambda e: list(ANIONS).index(e))
        candidates = [p for p in points if np.linalg.norm(p) <= SITE_RADIUS]
        for k in ('lo', 'hi'):
            pp = [proj(q) for _, q in faces[k] if np.linalg.norm(proj(q)) <= SITE_RADIUS + 4]
            dm = min(np.linalg.norm(x - y) for x, y in itertools.combinations(pp, 2) if np.linalg.norm(x - y) > 1e-6)
            for x, y, z in itertools.combinations(pp, 3):
                if max(np.linalg.norm(x - y), np.linalg.norm(x - z), np.linalg.norm(y - z)) <= TRIANGLE * dm + 1e-9:
                    centroid = (x + y + z) / 3
                    if np.linalg.norm(centroid) <= SITE_RADIUS:
                        candidates.append(centroid)
        mid = (lo + hi) / 2 * self.d
        face_atoms = [(e, q) for k in faces for e, q in faces[k]]
        best = None
        for s in candidates:
            p = s + mid * normal
            clear = min(np.linalg.norm(q - p) - float(ANIONS[e][1]) for e, q in face_atoms)
            if best is None or clear > best[0] + 1e-9:
                best = (clear, p)
        self.clearance, site = best
        self.offsets = [(float(np.linalg.norm(proj(q - site))), abs(float(np.dot(q - site, normal))), float(ANIONS[e][1]))
                        for e, q in face_atoms]
        self.vertical = self.gap - 2 * max(float(ANIONS[e][1]) for e in self.face_elements)

    def expansion(self, r_guest):
        need = 0.0
        for h, v, r in self.offsets:
            reach = r_guest + r
            if reach > h:
                need = max(need, 2 * (math.sqrt(reach * reach - h * h) - v))
        return need


def scores(hosts, guest):
    rg = float(GUESTS[guest][1])
    return [dict(expansion=h.expansion(rg), gap=h.gap, spacing=h.spacing, vertical=h.vertical, c=h.c) for h in hosts]


def winners(sc):
    out = {}
    for rule, plaus, note, key, high in MISREADINGS:
        vals = [s[key] for s in sc]
        best = max(vals) if high else min(vals)
        hits = [i for i, v in enumerate(vals) if abs(v - best) <= 1e-9]
        if len(hits) == 1 and hits[0] not in out:
            out[hits[0]] = (rule, plaus, note, best)
    return out


def build(spec, root, seed):
    guest = spec['guest']
    if guest not in GUESTS:
        raise ValueError('Unknown guest %s' % guest)
    hosts = [Host(root, c['asset'], c['name']) for c in spec['candidates']]
    if len(hosts) != 4 or len({h.composition for h in hosts}) != 4:
        raise ValueError('Four hosts of four different compounds required')
    if any(len(h.rows) > 120 for h in hosts):
        raise ValueError('A cell holds more than 120 atoms')
    sc = scores(hosts, guest)
    order = sorted(range(4), key=lambda i: sc[i]['expansion'])
    best, runner = order[0], order[1]
    if sc[runner]['expansion'] - sc[best]['expansion'] < MARGIN:
        raise ValueError('Runner-up within %.2f A of the answer' % MARGIN)
    wins = winners(sc)
    if not any(i != best for i in wins):
        raise ValueError('No wrong option is picked by a registered misreading')
    tables = {i: n + 1 for n, i in enumerate(sorted(range(4), key=lambda i: spec['candidates'][i]['cod']))}
    label = lambda i: 'Table %d: %s' % (tables[i], spec['candidates'][i]['name'])
    others = []
    for i in range(4):
        if i == best:
            continue
        if i in wins:
            rule, plaus, note, val = wins[i]
            others.append((rule, label(i), '%s时它排第一（%.3f Å）；实际需扩张 %.3f Å。' % (note, val, sc[i]['expansion']), plaus))
        else:
            others.append(('runner_up' if i == runner else 'larger_expansion', label(i),
                           '需扩张 %.3f Å，比答案多。' % sc[i]['expansion'], 2 if i == runner else 1))
    order_opts = kit.place(('correct', label(best), '空穴余量 %.3f Å，需扩张 %.3f Å，最小。' % (hosts[best].clearance, sc[best]['expansion']), 3),
                           others, spec.get('target_position'), seed, spec['id'], key=lambda p: p[0])
    options = [dict(label=l, value=p[1]) for l, p in zip(kit.LABELS, order_opts)]
    key = kit.validate_verdicts(options, [p[0] == 'correct' for p in order_opts])
    audit = [dict(label=l, value=p[1], rule=p[0], reason=p[2], is_correct=p[0] == 'correct') for l, p in zip(kit.LABELS, order_opts)]
    present = [e for e in ANIONS if any(e in h.face_elements for h in hosts)]
    anion_text = ', '.join('%s %s Å' % ANIONS[e] for e in present)
    name, radius = GUESTS[guest]
    inputs = [dict(name='%s-host-%d.txt' % (spec['id'], tables[i]), format='fractional-cell-table',
                   unit='fractional; a, b, c in angstrom', text=hosts[i].text) for i in sorted(range(4), key=lambda i: tables[i])]
    return dict(
        question=QUESTION % (name, radius, anion_text, radius), scope=spec['scope'], inputs=inputs,
        numeric=None, options=options, correct_label=key, option_audit=audit, excluded_candidates=[], rank=None,
        checks=dict(guest=guest, hosts=[dict(table=tables[i], name=spec['candidates'][i]['name'], gap_A=round(hosts[i].gap, 6),
                                             clearance_A=round(hosts[i].clearance, 6), expansion_A=round(sc[i]['expansion'], 6),
                                             spacing_A=round(hosts[i].spacing, 6), c_A=hosts[i].c) for i in range(4)],
                    margin_A=round(sc[runner]['expansion'] - sc[best]['expansion'], 6), limits=LIMITS),
        scales=dict(input_nm=max(h.cell.longest for h in hosts) / 10, reasoning_nm=hosts[best].spacing / 10,
                    reasoning_definition='答案宿主的层间距'),
        input_hashes={h.asset: h.digest for h in hosts})


_HOSTS = {}


def host_pool(root, crystals):
    """[(crystal, Host)] for every crystal that qualifies as a host (cached per asset)."""
    from .layers import admissible
    out = []
    for c in crystals:
        if c['asset'] not in _HOSTS:
            try:
                _HOSTS[c['asset']] = Host(root, c['asset'], c['name']) if admissible(root, c) else None
            except ValueError:
                _HOSTS[c['asset']] = None
        if _HOSTS[c['asset']] is not None:
            out.append((c, _HOSTS[c['asset']]))
    return out


def candidate_sets(pool, answer_cod, guest):
    """The four hosts for one (answer host, guest): the answer, misreading winners, then runners-up by expansion."""
    rg = float(GUESTS[guest][1])
    exp = {c['cod']: h.expansion(rg) for c, h in pool}
    ans = next((c, h) for c, h in pool if c['cod'] == answer_cod)
    others = [(c, h) for c, h in pool if h.composition != ans[1].composition and exp[c['cod']] >= exp[answer_cod] + MARGIN]
    chosen, comps = [ans], {ans[1].composition}
    group = [ans] + others
    for rule, plaus, note, key, high in MISREADINGS:
        vals = {c['cod']: dict(gap=h.gap, spacing=h.spacing, vertical=h.vertical, c=h.c)[key] for c, h in group}
        pick = max(group, key=lambda x: (vals[x[0]['cod']], x[0]['cod']))
        if pick is not ans and pick[1].composition not in comps and len(chosen) < 4:
            chosen.append(pick)
            comps.add(pick[1].composition)
    for c, h in sorted(others, key=lambda x: (exp[x[0]['cod']], x[0]['cod'])):
        if len(chosen) == 4:
            break
        if h.composition not in comps:
            chosen.append((c, h))
            comps.add(h.composition)
    if len(chosen) < 4:
        return None
    return [dict(cod=c['cod'], asset=c['asset'], name=c['name']) for c, _ in chosen]
