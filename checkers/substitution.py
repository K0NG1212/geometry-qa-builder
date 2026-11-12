"""Independent checker for `substitution_site` (spec: templates/family-specs/substitution_site.md).
No generation code is imported. The question text, the table and the radius block are parsed here; the site
is located in the (CIF-verified) table, the O polyhedron is rebuilt with the metric tensor, and every
misfit is recomputed from the embedded Shannon table (spec section 4).
"""
import math
import re

import numpy as np

from .common import need, find, verify_hashes, LABELS
from . import cells
from .polyhedra import _images_within, TABLE_HEAD, CUTOFF, BAND

# Spec section 4, transcribed as strings (exact printed form): ion -> {CN: radius text}.
SHANNON = {
    'Li⁺': {4: '0.59', 6: '0.76', 8: '0.92'},
    'Na⁺': {6: '1.02', 8: '1.18', 12: '1.39'},
    'Mg²⁺': {4: '0.57', 6: '0.72', 8: '0.89'},
    'Ca²⁺': {6: '1.00', 8: '1.12', 12: '1.34'},
    'Sr²⁺': {6: '1.18', 8: '1.26', 12: '1.44'},
    'Ba²⁺': {6: '1.35', 8: '1.42', 12: '1.61'},
    'Mn²⁺': {4: '0.66', 6: '0.83', 8: '0.96'},
    'Fe²⁺': {4: '0.63', 6: '0.78', 8: '0.92'},
    'Co²⁺': {4: '0.58', 6: '0.745', 8: '0.90'},
    'Ni²⁺': {4: '0.55', 6: '0.69'},
    'Zn²⁺': {4: '0.60', 6: '0.74', 8: '0.90'},
    'Cd²⁺': {4: '0.78', 6: '0.95', 8: '1.10'},
    'Al³⁺': {4: '0.39', 6: '0.535'},
    'Ga³⁺': {4: '0.47', 6: '0.62'},
    'Cr³⁺': {6: '0.615'},
    'Fe³⁺': {4: '0.49', 6: '0.645', 8: '0.78'},
    'Sc³⁺': {6: '0.745', 8: '0.87'},
    'Y³⁺': {6: '0.90', 8: '1.019'},
    'La³⁺': {6: '1.032', 8: '1.16', 12: '1.36'},
    'Nd³⁺': {6: '0.983', 8: '1.109'},
    'Eu³⁺': {6: '0.947', 8: '1.066'},
    'Si⁴⁺': {4: '0.26', 6: '0.40'},
    'Ge⁴⁺': {4: '0.39', 6: '0.53'},
    'Ti⁴⁺': {4: '0.42', 6: '0.605', 8: '0.74'},
    'Zr⁴⁺': {4: '0.59', 6: '0.72', 8: '0.84'},
}
O_RADIUS = 1.40
SUP = {'²': 2, '³': 3, '⁴': 4}

TEMPLATE = re.compile(
    r'The table lists every atom of one conventional cell \(cell parameters in the first line of the table\)'
    r' of (?P<name>.+)\. Treat the crystal as infinite and periodic\.'
    r' Consider the (?P<c>[A-Z][a-z]?) site at fractional \((?P<x>\d+\.\d+), (?P<y>\d+\.\d+), (?P<z>\d+\.\d+)\)\.'
    r' Its coordination polyhedron consists of every O atom, periodic images included, whose distance from the'
    r' site is at most 1\.2 times the shortest (?P=c)–O distance; its coordination number is the number of those'
    r' O atoms and its observed bond length is their mean distance from the site\.'
    r' One of four candidate dopant ions of the same charge is to replace (?P=c) on this site\.'
    r' Shannon effective ionic radii \(Å\) by coordination number: (?P<radii>.+)\.'
    r" Take O²⁻ as 1\.40 Å\. A candidate's expected bond length is its radius at the site's coordination number"
    r' plus 1\.40 Å, and its misfit is \|expected − observed\| / observed\. Which candidate has the smallest misfit\?')
ION = re.compile(r'([A-Z][a-z]?)([²³⁴]?)⁺')
ENTRY = re.compile(r'(?P<ion>[A-Z][a-z]?[²³⁴]?⁺): (?P<cns>CN\d+ \d+(?:\.\d+)?(?:, CN\d+ \d+(?:\.\d+)?)*)')


def _charge(ion):
    m = ION.fullmatch(ion)
    need(m is not None, 'Ion %r is not written as in spec section 4' % ion)
    return SUP[m.group(2)] if m.group(2) else 1


def _parse_radii(block, ions):
    entries = block.split('; ')
    need(len(entries) == 4, 'Radius block must list four ions separated by "; "')
    listed = []
    for e in entries:
        m = ENTRY.fullmatch(e)
        need(m is not None, 'Radius entry %r does not follow "Ion: CN4 0.57, CN6 0.72"' % e)
        ion = m.group('ion')
        need(ion in SHANNON, 'Ion %s is not in the Shannon table' % ion)
        pairs = [(int(a), b) for a, b in re.findall(r'CN(\d+) ([\d.]+)', m.group('cns'))]
        need(pairs == [(cn, SHANNON[ion][cn]) for cn in sorted(SHANNON[ion])],
             'Radii of %s differ from spec section 4 (or CN columns are not exactly the tabulated ones): %s' % (ion, e))
        listed.append(ion)
    need(listed == ions, 'Radius-block ions %s are not the options %s in option order' % (listed, ions))


def substitution_site(packet, key):
    q = packet['question'].strip()
    m = TEMPLATE.fullmatch(q)
    need(m is not None, 'Question does not match the substitution_site template (spec section 2)')
    name, el = m.group('name'), m.group('c')
    printed = [m.group(k) for k in 'xyz']

    opts = packet['options']
    need([o['label'] for o in opts] == LABELS, 'Options must be A, B, C, D')
    ions = [o['value'] for o in opts]
    need(len(set(ions)) == 4, 'Candidate ions are not distinct')
    need(all(i in SHANNON for i in ions), 'An option is not an ion of the Shannon table')
    charges = {_charge(i) for i in ions}
    need(len(charges) == 1, 'Candidate ions differ in charge: %s' % ions)
    _parse_radii(m.group('radii'), ions)

    tables = [i for i in packet['inputs'] if i['format'] == 'fractional-cell-table']
    need(len(packet['inputs']) == 1 and len(tables) == 1, 'Need exactly one fractional-cell-table input')
    text = tables[0]['text']
    head = TABLE_HEAD.fullmatch(text.splitlines()[0].strip())
    need(head is not None, 'Table header does not follow the six-parameter format (spec section 3)')
    need(head.group('name') == name, 'Structure name differs between question and table')
    params, rows = cells.parse_table(text)
    need(params is not None and len(rows) == int(head.group('n')), 'Table header/rows inconsistent')
    need(all(len(f) == 3 and all(0 <= x < 1 for x in f) for _, f in rows), 'Fractional coordinates outside [0,1)')
    need(all(re.fullmatch(r'\d+\.\d{8}', t) for l in text.splitlines()[1:] if l.strip() for t in l.split()[1:]),
         'Table coordinates are not %.8f')

    paths = verify_hashes(key)
    need(len(paths) == 1, 'Answer key must name exactly one source CIF')
    [path] = paths.values()
    need(path.suffix == '.cif', 'Source asset is not a CIF')
    cif_atoms = cells.same_cell(params, rows, path)
    need(all(e != 'H' for e, _ in rows), 'Structure contains hydrogen')
    need(len(rows) <= 600, 'Cell has more than 600 atoms')

    at = [f for e, f in rows if e == el and all(abs(x - float(p)) <= 1e-4 for x, p in zip(f, printed))]
    need(len(at) == 1, '%d %s atoms at the stated site (need exactly 1)' % (len(at), el))
    centre = at[0]
    host = [i for i in ions if ION.fullmatch(i).group(1) == el]
    need(not host, 'Candidate %s is of the site element %s: a dopant must be foreign to the site (spec section 6)'
         % (', '.join(host), el))
    oxy = [f for e, f in rows if e == 'O']
    need(oxy, 'No O atom in the table')

    G = cells.metric(params)
    Ginv = np.linalg.inv(G)
    bounds = []
    for f in oxy:
        u = np.array([x - c - round(x - c) for x, c in zip(f, centre)])
        bounds.append(math.sqrt(float(u @ G @ u)))
    bound = min(bounds)
    need(bound > 1e-6, 'O atom on the site')
    radius = BAND[1] * bound + 1e-6
    found = sorted(d for f in oxy for d, _ in _images_within(G, Ginv, centre, f, radius) if d > 1e-6)
    need(found, 'No O neighbour')
    d1 = found[0]
    nearest = min(d for e, f in rows if e != 'H' for d, _ in _images_within(G, Ginv, centre, f, radius) if d > 1e-6)
    need(d1 - nearest <= 1e-3, 'O is not the first shell: d1 %.4f, nearest non-H %.4f' % (d1, nearest))
    band = [d for d in found if BAND[0] * d1 < d < BAND[1] * d1]
    need(not band, 'Boundary not clear: %d O distances in (1.15, 1.30) x d1' % len(band))
    verts = [d for d in found if d <= CUTOFF * d1]
    cn = len(verts)
    need(cn in (4, 6, 8, 12), 'Coordination number %d not in {4, 6, 8, 12}' % cn)
    observed = math.fsum(verts) / cn
    need(all(cn in SHANNON[i] for i in ions), 'A candidate has no tabulated radius at CN %d' % cn)

    misfits = {i: abs(float(SHANNON[i][cn]) + O_RADIUS - observed) / observed for i in ions}
    ranked = sorted(misfits.items(), key=lambda kv: kv[1])
    best, second = ranked[0][1], ranked[1][1]
    need(best <= 0.10, 'Best misfit %.4f exceeds 0.10' % best)
    need(second >= best + 0.02, 'Runner-up misfit %.4f is not 0.02 above the best %.4f' % (second, best))
    winner = ranked[0][0]
    label = LABELS[ions.index(winner)]
    need(key['correct_label'] == label, 'Key label %s != recomputed %s (%s)' % (key['correct_label'], label, winner))
    need(key.get('numeric_answer') is None, 'Choice question must not carry a numeric answer')
    return dict(label=label, recomputed=winner,
                parameters=dict(cn=cn, observed_A=round(observed, 6), d1_A=round(d1, 6), site=el, charge=charges.pop(),
                                misfits={i: round(v, 6) for i, v in misfits.items()}, cif_atoms=cif_atoms),
                method='metric-tensor distances over derived image range; mean of first-shell O distances; '
                       'misfit from embedded Shannon table; own CIF expansion')


CHECKERS = {'substitution_site': substitution_site}
