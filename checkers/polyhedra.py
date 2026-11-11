"""Independent checker for `polyhedron_angle` (spec: templates/family-specs/polyhedron_angle.md).
No generation code is imported; every parameter is read from the question text and the table.

Method (deliberately different from a Cartesian generator): everything is done on fractional
difference vectors with the metric tensor G -- distances as sqrt(u'Gu), angles as
acos(u'Gv / (|u||v|)) -- and the periodic-image range is derived per atom and per axis from the
rigorous bound |df_i| <= R * sqrt((G^-1)_ii) for any vector of length <= R.
"""
import math
import re
from decimal import Decimal

import numpy as np

from .common import need, find, verify_hashes, judge_numeric
from . import cells

TEMPLATE = re.compile(
    r'The table lists every atom of one conventional cell \(cell parameters in the first line of the table\)'
    r' of (?P<name>.+)\. Treat the crystal as infinite and periodic\.'
    r' Take the (?P<c>[A-Z][a-z]?) atom at fractional \((?P<x>\d+\.\d{4}), (?P<y>\d+\.\d{4}), (?P<z>\d+\.\d{4})\)'
    r' as the centre\. Its coordination polyhedron consists of every (?P<p>[A-Z][a-z]?) atom, periodic images'
    r' included, whose distance from the centre is at most 1\.2 times the shortest (?P=c)–(?P=p) distance\.'
    r' What is the (?P<ask>smallest|largest) (?P=p)–(?P=c)–(?P=p) angle between two vertices of this polyhedron\?'
    r' Angles are rounded to 0\.1°\.')
TABLE_HEAD = re.compile(r'(?P<name>.+); cell a = \d+\.\d{5} b = \d+\.\d{5} c = \d+\.\d{5} angstrom,'
                        r' alpha = \d+\.\d{3} beta = \d+\.\d{3} gamma = \d+\.\d{3} degree;'
                        r' (?P<n>\d+) atoms; element x y z \(fractional\)')
CUTOFF, BAND = 1.2, (1.15, 1.30)
SYMMETRY_ANGLES = (60.0, math.degrees(math.acos(1 / 3)), 90.0, math.degrees(math.acos(-1 / 3)), 120.0, 180.0)
MIN_DISTINCTION = 1.0          # degrees from the regular-polyhedron angle


def _images_within(G, Ginv, centre, f, radius):
    """Every fractional difference vector f + t - centre (t integer) with length <= radius."""
    reach = [radius * math.sqrt(Ginv[i, i]) for i in range(3)]      # max |df_i| on the G-ball of this radius
    base = [x - c for x, c in zip(f, centre)]
    ranges = [range(math.floor(-reach[i] - base[i]), math.ceil(reach[i] - base[i]) + 1) for i in range(3)]
    out = []
    for t0 in ranges[0]:
        for t1 in ranges[1]:
            for t2 in ranges[2]:
                u = np.array([base[0] + t0, base[1] + t1, base[2] + t2])
                d = math.sqrt(float(u @ G @ u))
                if d <= radius:
                    out.append((d, u))
    return out


def polyhedron_angle(packet, key):
    q = packet['question'].strip()
    m = TEMPLATE.fullmatch(q)
    need(m is not None, 'Question does not match the polyhedron_angle template (spec section 2)')
    need('infinite and periodic' in q and '1.2 times' in q and 'rounded to 0.1°' in q,
         'Periodicity, the 1.2 factor or the 0.1° rounding not stated')
    name, centre_el, partner_el, ask = m.group('name'), m.group('c'), m.group('p'), m.group('ask')
    printed = [m.group(k) for k in 'xyz']

    tables = [i for i in packet['inputs'] if i['format'] == 'fractional-cell-table']
    need(len(packet['inputs']) == 1 and len(tables) == 1, 'Need exactly one fractional-cell-table input')
    text = tables[0]['text']
    head = TABLE_HEAD.fullmatch(text.splitlines()[0].strip())
    need(head is not None, 'Table header does not follow the six-parameter format (spec section 3)')
    need(head.group('name') == name, 'Structure name differs between question and table')
    params, rows = cells.parse_table(text)
    need(params is not None, 'Table lacks the six-parameter cell header')
    need(len(rows) == int(head.group('n')), 'Header atom count differs from the table rows')
    need(all(len(f) == 3 and all(0 <= x < 1 for x in f) for _, f in rows), 'Fractional coordinates outside [0,1)')

    # Provenance: the table is exactly the symmetry-expanded CIF named in the key.
    paths = verify_hashes(key)
    need(len(paths) == 1, 'Answer key must name exactly one source CIF')
    [path] = paths.values()
    need(path.suffix == '.cif', 'Source asset is not a CIF')
    cif_atoms = cells.same_cell(params, rows, path)

    # Centre: the one tabulated atom of that element at the printed coordinates; use its table values.
    at = [f for e, f in rows if e == centre_el and all(abs(x - float(p)) <= 1e-4 for x, p in zip(f, printed))]
    need(len(at) == 1, '%d %s atoms at the stated centre (need exactly 1)' % (len(at), centre_el))
    centre = at[0]
    need(['%.4f' % x for x in centre] == printed, 'Printed centre is not the %.4f form of the tabulated atom')
    partners = [f for e, f in rows if e == partner_el]
    need(partners, 'No %s atom in the table' % partner_el)

    G = cells.metric(params)
    Ginv = np.linalg.inv(G)
    # Any actual nonzero partner distance bounds d1 from above: the rounded (minimum-image-like) image of
    # each partner, or one lattice translation when the partner sits on the centre. The search radius
    # 1.3 * d1 is then <= 1.3 * bound, so this radius provably holds every vertex and the whole band.
    candidates = []
    for f in partners:
        u = np.array([x - c - round(x - c) for x, c in zip(f, centre)])
        candidates.append(math.sqrt(float(u @ G @ u)))
    candidates = [d for d in candidates if d > 1e-6] + ([min(params[k] for k in 'abc')] if any(
        all(abs(x - c) < 1e-9 for x, c in zip(f, centre)) for f in partners) else [])
    bound = min(candidates)
    radius = BAND[1] * bound + 1e-6
    found = sorted(((d, u) for f in partners for d, u in _images_within(G, Ginv, centre, f, radius) if d > 1e-6),
                   key=lambda r: r[0])
    need(found, 'No %s neighbour found' % partner_el)
    d1 = found[0][0]
    # First coordination shell only (spec section 5): no non-H atom of any element may be nearer than d1 - 0.001.
    # The radius already exceeds d1, so any nearer atom lies inside it.
    nearest = min(d for e, f in rows if e != 'H' for d, _ in _images_within(G, Ginv, centre, f, radius) if d > 1e-6)
    need(d1 - nearest <= 1e-3, '%s is not the first shell of %s: d1 %.4f Å, nearest non-H atom %.4f Å'
         % (partner_el, centre_el, d1, nearest))
    band = [d for d, _ in found if BAND[0] * d1 < d < BAND[1] * d1]
    need(not band, 'Boundary not clear: %d %s distances in (1.15, 1.30) x d1 (first %.4f Å, d1 %.4f Å)'
         % (len(band), partner_el, band[0] if band else 0, d1))
    vertices = [u for d, u in found if d <= CUTOFF * d1]
    cn = len(vertices)
    need(3 <= cn <= 12, 'Coordination number %d outside 3..12' % cn)

    lengths = [math.sqrt(float(u @ G @ u)) for u in vertices]
    angles = [math.degrees(math.acos(max(-1.0, min(1.0, float(vertices[i] @ G @ vertices[j]) / (lengths[i] * lengths[j])))))
              for i in range(cn) for j in range(i + 1, cn)]
    value = min(angles) if ask == 'smallest' else max(angles)
    for ref in SYMMETRY_ANGLES:      # same rule for both variants and every CN (spec section 5)
        need(abs(value - ref) >= MIN_DISTINCTION, '%s angle %.3f° within %.1f° of the symmetry-fixed angle %.3f° (CN %d)'
             % (ask.capitalize(), value, MIN_DISTINCTION, ref, cn))
    edge = abs((value * 10) % 1 - 0.5) / 10          # degrees to the nearest x.x5 rounding edge
    need(edge >= 1e-6, 'Answer %.9f° within 1e-6° of a rounding edge' % value)

    numeric = key['numeric_answer']
    need(numeric['unit'] == 'degree' and numeric['decimals'] == 1 and str(numeric['tolerance']) == '0.05',
         'Numeric key must be degree, 1 decimal, tolerance 0.05')
    judged = judge_numeric(packet, key, value)
    shown = sorted(Decimal(o['value']) for o in packet['options'])
    need(all(abs(Decimal(o['value']) - Decimal(repr(value))) > Decimal('0.5')
             for o in packet['options'] if o['label'] != judged['label']), 'A wrong option lies within 0.5° of the answer')
    need(all(b - a > Decimal('0.3') for a, b in zip(shown, shown[1:])), 'Two options lie within 0.3° of each other')
    return dict(judged, ask=ask,
                parameters=dict(ask=ask, centre=centre_el, centre_fractional=centre, partner=partner_el, d1_A=round(d1, 6),
                                cn=cn, vertex_distances_A=[round(d, 4) for d in sorted(lengths)],
                                cell=params, cif_atoms=cif_atoms, search_radius_A=round(radius, 4)),
                method='metric-tensor distances and angles (u\'Gv) on fractional difference vectors; image range '
                       'derived from R*sqrt((G^-1)_ii); own CIF expansion')


CHECKERS = {'polyhedron_angle': polyhedron_angle}
