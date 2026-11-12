"""Dopant choice for an existing cation site (spec: templates/family-specs/substitution_site.md, F8).

substitution_site (design): one cation site of an existing oxide crystal; four candidate dopant ions of the same charge;
the answer is the ion whose expected bond length (Shannon radius at the site's coordination number + 1.40 A for O2-)
is closest to the site's observed mean M-O distance. Principle 9: nothing is substituted -- the site's coordination
number and bond length are read from the existing structure, the radii are Shannon's (1976), stated in the question.
"""
import math

from . import kit
from .polyhedra import BAND, FACTOR, SHELL_TOL, environment, first_distance, load, neighbours

VERSION = '0.1.0'
O_RADIUS = 1.40
MAX_MISFIT, MIN_GAP = 0.10, 0.02           # spec 6
SITE_CN = (4, 6, 8, 12)
SUP = {1: '⁺', 2: '²⁺', 3: '³⁺', 4: '⁴⁺'}
# Shannon (1976) effective ionic radii, angstrom, kept as the strings printed in the question (spec section 4).
TABLE = (
    ('Li', 1, {4: '0.59', 6: '0.76', 8: '0.92'}), ('Na', 1, {6: '1.02', 8: '1.18', 12: '1.39'}),
    ('Mg', 2, {4: '0.57', 6: '0.72', 8: '0.89'}), ('Ca', 2, {6: '1.00', 8: '1.12', 12: '1.34'}),
    ('Sr', 2, {6: '1.18', 8: '1.26', 12: '1.44'}), ('Ba', 2, {6: '1.35', 8: '1.42', 12: '1.61'}),
    ('Mn', 2, {4: '0.66', 6: '0.83', 8: '0.96'}), ('Fe', 2, {4: '0.63', 6: '0.78', 8: '0.92'}),
    ('Co', 2, {4: '0.58', 6: '0.745', 8: '0.90'}), ('Ni', 2, {4: '0.55', 6: '0.69'}),
    ('Zn', 2, {4: '0.60', 6: '0.74', 8: '0.90'}), ('Cd', 2, {4: '0.78', 6: '0.95', 8: '1.10'}),
    ('Al', 3, {4: '0.39', 6: '0.535'}), ('Ga', 3, {4: '0.47', 6: '0.62'}), ('Cr', 3, {6: '0.615'}),
    ('Fe', 3, {4: '0.49', 6: '0.645', 8: '0.78'}), ('Sc', 3, {6: '0.745', 8: '0.87'}),
    ('Y', 3, {6: '0.90', 8: '1.019'}), ('La', 3, {6: '1.032', 8: '1.16', 12: '1.36'}),
    ('Nd', 3, {6: '0.983', 8: '1.109'}), ('Eu', 3, {6: '0.947', 8: '1.066'}),
    ('Si', 4, {4: '0.26', 6: '0.40'}), ('Ge', 4, {4: '0.39', 6: '0.53'}), ('Ti', 4, {4: '0.42', 6: '0.605', 8: '0.74'}),
    ('Zr', 4, {4: '0.59', 6: '0.72', 8: '0.84'}),
)
IONS = {el + SUP[q]: dict(element=el, charge=q, radii=r) for el, q, r in TABLE}
QUESTION = ('The table lists every atom of one conventional cell (cell parameters in the first line of the table) of %s. '
            'Treat the crystal as infinite and periodic. Consider the %s site at fractional (%.4f, %.4f, %.4f). Its '
            'coordination polyhedron consists of every O atom, periodic images included, whose distance from the site is at '
            'most 1.2 times the shortest %s–O distance; its coordination number is the number of those O atoms and its '
            'observed bond length is their mean distance from the site. One of four candidate dopant ions of the same charge '
            'is to replace %s on this site. Shannon effective ionic radii (Å) by coordination number: %s. Take '
            'O²⁻ as 1.40 Å. A candidate\'s expected bond length is its radius at the site\'s coordination '
            'number plus 1.40 Å, and its misfit is |expected − observed| / observed. Which candidate has the '
            'smallest misfit?')
LIMITS = ('只比尺寸（Goldschmidt 第一规则），不比价态、电负性与晶体场；O²⁻ 半径固定 1.40 Å；答案是题面规则下的尺寸匹配，'
          '不等于实验上一定是这个离子。')
MISREADINGS = (
    ('cn6_radius_always', 3, '不管位点配位数，一律用六配位半径'),
    ('shortest_bond_not_mean', 2, '用最短 M–O 键代替平均键长'),
    ('no_periodic_images', 2, '只用表内晶胞的 O，配位数与平均键长都变了'),
    ('forgot_anion_radius', 1, '拿离子半径直接和整根 M–O 键长比，忘了加 O²⁻ 半径'),
)


def radius(ion, cn):
    r = IONS[ion]['radii'].get(cn)
    return float(r) if r is not None else None


def misfit(r, observed, add_anion=True):
    if r is None:
        return math.inf
    return abs(r + (O_RADIUS if add_anion else 0.0) - observed) / observed


def radii_text(ions):
    return '; '.join('%s: %s' % (ion, ', '.join('CN%d %s' % (cn, IONS[ion]['radii'][cn]) for cn in sorted(IONS[ion]['radii'])))
                     for ion in ions)


def site(cell, rows, centre):
    """The O polyhedron of rows[centre] per spec 5-6, or raise ValueError."""
    env = environment(cell, rows, centre, 'O')
    nearest = min(first_distance(cell, rows, centre, e) for e in sorted({e for e, _ in rows} - {'H'}))
    if env['d1'] - nearest > SHELL_TOL:
        raise ValueError('O is not the first coordination shell of the site')
    if env['in_band']:
        raise ValueError('An O atom lies between %.2f and %.2f x d1: the polyhedron boundary is ambiguous' % BAND)
    cn = len(env['vertices'])
    if cn not in SITE_CN:
        raise ValueError('Coordination number %d not in %s' % (cn, SITE_CN))
    observed = sum(d for d, _, _ in env['vertices']) / cn
    inside = neighbours(cell, rows, centre, 'O', float('inf'), images=False)
    own = [d for d, _, _ in inside if d <= FACTOR * inside[0][0]] if inside else []
    return dict(cn=cn, d1=env['d1'], observed=observed, vertices=[d for d, _, _ in env['vertices']],
                own_cn=len(own), own_observed=(sum(own) / len(own)) if own else None)


def scores(s, ions):
    out = []
    for ion in ions:
        r = radius(ion, s['cn'])
        out.append(dict(ion=ion, misfit=misfit(r, s['observed']), cn6_radius_always=misfit(radius(ion, 6), s['observed']),
                        shortest_bond_not_mean=misfit(r, s['d1']),
                        no_periodic_images=(misfit(radius(ion, s['own_cn']), s['own_observed']) if s['own_observed'] else math.inf),
                        forgot_anion_radius=misfit(r, s['observed'], add_anion=False)))
    return out


def winners(sc):
    out = {}
    for rule, plaus, note in MISREADINGS:
        vals = [x[rule] for x in sc]
        low = min(vals)
        if math.isinf(low):
            continue
        hits = [i for i, v in enumerate(vals) if abs(v - low) < 1e-12]
        if len(hits) == 1 and hits[0] not in out:
            out[hits[0]] = (rule, plaus, note, low)
    return out


def ion_set(s, host, q, exclude=()):
    """Four ions of charge q for site s (best first, then misreading winners, then runners-up), or None.

    The site's own element is never a candidate: a dopant is foreign by definition, and the size rule is only good to
    a few percent -- at rutile's Ti site Ge4+ (1.93 A expected) fits the observed 1.959 A better than Ti4+ (2.005 A),
    which a question would present as an absurdity (found by the independent checker, 2026-11-11). `exclude` removes
    ions from the offer (the answer-share cap of plan())."""
    ions = [ion for ion, v in IONS.items()
            if v['charge'] == q and s['cn'] in v['radii'] and v['element'] != host and ion not in exclude]
    if len(ions) < 4:
        return None
    sc = scores(s, ions)
    order = sorted(range(len(ions)), key=lambda i: (sc[i]['misfit'], ions[i]))
    best = order[0]
    if sc[best]['misfit'] > MAX_MISFIT:
        return None
    # Distractors only from ions at least MIN_GAP worse than the answer: same-charge ions often have near-equal radii
    # (Mg 0.72, Zn 0.74, Co 0.745 at CN 6), and the first scan lost 112 of 158 proposals to the margin.
    pool = [i for i in order[1:] if sc[i]['misfit'] - sc[best]['misfit'] >= MIN_GAP]
    if len(pool) < 3:
        return None
    chosen = [best]
    for rule, _, _ in MISREADINGS:
        pick = min([best] + pool, key=lambda i: (sc[i][rule], ions[i]))
        if pick not in chosen and not math.isinf(sc[pick][rule]) and len(chosen) < 4:
            chosen.append(pick)
    for i in pool:
        if len(chosen) == 4:
            break
        if i not in chosen:
            chosen.append(i)
    four = [ions[i] for i in chosen]
    wins = winners(scores(s, four))
    if not any(k != 0 for k in wins):                  # build() needs one wrong option picked by a misreading
        return None
    return four


def candidate_sets(cell, rows, centre, exclude=()):
    """[(charge, [four ions])] for one site, one per charge that yields a valid set."""
    s = site(cell, rows, centre)
    host = rows[centre][0]
    out = []
    for q in (1, 2, 3, 4):
        four = ion_set(s, host, q, exclude)
        if four:
            out.append((q, four))
    return out


ANSWER_SHARE = 0.25          # one ion is the answer of at most this share of the family (user, 2026-11-12)


def plan(entries):
    """Apply the answer-share cap. entries: [(key, site, host, q, four)] in a deterministic order; returns {key: four}.

    Walk the entries in order; when an entry's answer has reached the cap, offer the same site and charge again without
    the ions already at the cap (the next-best ion becomes the answer if the set is still valid), else drop the entry.
    The cap is floor(share x total); if dropping entries pushes an ion over the share of the smaller total, lower the
    cap by one and walk again. Deterministic: no randomness, ties by the entry order."""
    cap = int(ANSWER_SHARE * len(entries))
    while cap > 0:
        counts, out = {}, {}
        for key, s, host, q, four in entries:
            full = {ion for ion, n in counts.items() if n >= cap}
            if four[0] in full:
                four = ion_set(s, host, q, exclude=full)
                if not four or four[0] in full:
                    continue
            counts[four[0]] = counts.get(four[0], 0) + 1
            out[key] = four
        if out and max(counts.values()) <= ANSWER_SHARE * len(out):
            return out
        cap -= 1
    return {}


def build(spec, root, seed):
    cell, rows, text, digest = load(spec, root)
    centre = spec['centre_row'] - 1
    C = spec['centre']
    if not (0 <= centre < len(rows)) or rows[centre][0] != C:
        raise ValueError('centre_row does not hold a %s atom' % C)
    ions = list(spec['candidates'])
    if len(ions) != 4 or len(set(ions)) != 4 or len({IONS[i]['charge'] for i in ions}) != 1:
        raise ValueError('Four distinct candidate ions of one charge required')
    if any(IONS[i]['element'] == C for i in ions):
        raise ValueError('The site element itself is not a dopant candidate')
    s = site(cell, rows, centre)
    if any(radius(i, s['cn']) is None for i in ions):
        raise ValueError('A candidate has no tabulated radius at CN %d' % s['cn'])
    sc = scores(s, ions)
    order = sorted(range(4), key=lambda i: sc[i]['misfit'])
    best, runner = order[0], order[1]
    if sc[best]['misfit'] > MAX_MISFIT:
        raise ValueError('Best misfit %.3f exceeds %.2f' % (sc[best]['misfit'], MAX_MISFIT))
    if sc[runner]['misfit'] - sc[best]['misfit'] < MIN_GAP:
        raise ValueError('Runner-up within %.0f percentage points' % (100 * MIN_GAP))
    wins = winners(sc)
    if not any(i != best for i in wins):
        raise ValueError('No wrong option is picked by a registered misreading')
    others = []
    for i in range(4):
        if i == best:
            continue
        if i in wins:
            rule, plaus, note, val = wins[i]
            others.append((rule, ions[i], '%s时它最配（%.3f）。' % (note, val), plaus))
        else:
            others.append(('runner_up' if i == runner else 'larger_misfit', ions[i],
                           'misfit %.3f，比答案大。' % sc[i]['misfit'], 2 if i == runner else 1))
    order_opts = kit.place(('correct', ions[best], 'CN %d，实测平均键长 %.4f Å；r = %.3f Å，预期 %.3f Å，misfit %.3f，最小。'
                            % (s['cn'], s['observed'], radius(ions[best], s['cn']), radius(ions[best], s['cn']) + O_RADIUS,
                               sc[best]['misfit']), 3),
                           others, spec.get('target_position'), seed, spec['id'], key=lambda p: p[0])
    options = [dict(label=l, value=p[1]) for l, p in zip(kit.LABELS, order_opts)]
    key = kit.validate_verdicts(options, [p[0] == 'correct' for p in order_opts])
    audit = [dict(label=l, value=p[1], rule=p[0], reason=p[2], is_correct=p[0] == 'correct') for l, p in zip(kit.LABELS, order_opts)]
    shown = [o['value'] for o in options]
    x, y, z = rows[centre][1]
    c = cell.cart(rows[centre][1])
    return dict(
        question=QUESTION % (spec['name'], C, x, y, z, C, C, radii_text(shown)), scope=spec['scope'],
        inputs=[dict(name=spec['id'] + '-cell.txt', format='fractional-cell-table', unit='fractional; a, b, c in angstrom',
                     text=text)],
        numeric=None, options=options, correct_label=key, option_audit=audit, excluded_candidates=[], rank=None,
        checks=dict(centre_row=centre + 1, coordination_number=s['cn'], observed_A=round(s['observed'], 6),
                    vertex_distances_A=[round(d, 6) for d in s['vertices']],
                    misfits={x['ion']: round(x['misfit'], 6) for x in sc}, cell=cell.params, limits=LIMITS),
        scales=dict(input_nm=cell.longest / 10, reasoning_nm=2 * max(s['vertices']) / 10,
                    reasoning_definition='位点多面体的直径（2 × 最长 M–O）'),
        input_hashes={spec['asset']: digest})
