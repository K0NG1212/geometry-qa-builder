"""Independent checker for crosslink_design (F11). Written from templates/family-specs/crosslink_design.md only;
no generation code is imported. Parameters (crosslinker, spacer arm, limit) are read from the question."""
import math
import re
from decimal import Decimal
from .common import need, find, verify_hashes, LABELS

TABLE = {'DSG': ('7.7', '10.4'), 'DSS': ('11.4', '14.1'), 'BS(PEG)5': ('21.7', '24.4')}
TEMPLATE = ('The excerpt contains the ATOM records of the 8 lysine residues involved, from chain {CHAIN} of PDB entry {PDB} '
            '({CONTEXT}), copied unchanged (angstrom). You will crosslink one of the four candidate lysine pairs with {XL} '
            '(spacer arm {L} Å), which joins the two side-chain NZ atoms. Treat a pair as crosslinkable when its NZ–NZ distance is '
            'at most {LIM} Å (the spacer arm plus one 1.35 Å amide C–N bond at each end) and is shorter than its CA–CA distance '
            '(both side chains point toward each other). Exactly one of the four candidate pairs is crosslinkable. Which pair '
            'should you crosslink?')
MARGIN = 0.5
EPS = 1e-9


def _template_regex():
    parts = re.split(r'(\{[A-Z]+\})', TEMPLATE)
    slots = {'{CHAIN}': r'(?P<chain>[A-Za-z0-9]{1,4})', '{PDB}': r'(?P<pdb>[0-9][A-Za-z0-9]{3})', '{CONTEXT}': r'(?P<context>.+?)',
             '{XL}': r'(?P<xl>\S+)', '{L}': r'(?P<l>\d+\.\d)', '{LIM}': r'(?P<lim>\d+\.\d)'}
    return re.compile(''.join(slots[p] if p in slots else re.escape(p) for p in parts))


def _atoms(text):
    """{(resnum, atom name): (x, y, z)}, plus per-residue metadata; strict about altloc and insertion codes."""
    atoms, resnames, chains = {}, {}, set()
    for line in text.splitlines():
        if not line.startswith('ATOM'):
            continue
        need(len(line) >= 54, 'ATOM line too short')
        need(line[16] == ' ', 'Alternate location in excerpt: ' + line[:27])
        need(line[26] == ' ', 'Insertion code in excerpt: ' + line[:27])
        num = int(line[22:26])
        need(num >= 1, 'Residue number below 1')
        name = line[12:16].strip()
        need((num, name) not in atoms, 'Duplicate atom %s in residue %d' % (name, num))
        atoms[(num, name)] = tuple(float(line[c:c + 8]) for c in (30, 38, 46))
        resnames.setdefault(num, set()).add(line[17:20].strip())
        chains.add(line[21])
    return atoms, resnames, chains


def _d(p, q):
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(p, q)))


def crosslink_design(packet, key):
    q = packet['question']
    m = re.fullmatch(_template_regex(), q)
    need(m is not None, 'Question does not match the crosslink_design template')
    chain, pdb, xl = m.group('chain'), m.group('pdb'), m.group('xl')
    need(xl in TABLE, 'Unknown crosslinker ' + xl)
    L, LIM = m.group('l'), m.group('lim')
    need((L, LIM) == TABLE[xl], 'Spacer arm / limit is not the table row for ' + xl)
    need(Decimal(LIM) == (Decimal(L) + 2 * Decimal('1.35')).quantize(Decimal('0.1')), 'LIM != L + 2 x 1.35')
    limit = float(LIM)

    # attachment
    need(len(packet['inputs']) == 1, 'Exactly one input expected')
    [inp] = packet['inputs']
    need(inp['name'] == '%s-%s-design-excerpt.pdb' % (pdb, chain), 'Attachment name mismatch: ' + inp['name'])
    need(inp['format'] == 'pdb-excerpt' and inp['unit'] == 'angstrom', 'Attachment format/unit mismatch')
    lines = inp['text'].splitlines()
    need(lines and lines[-1].strip() == 'END', 'Excerpt must end with END')
    need(all(l.startswith('ATOM') for l in lines[:-1]) and len(lines) > 1, 'Excerpt must be ATOM lines then END')

    # provenance: every line verbatim in the source PDB (first model); excerpt complete for its residues
    paths = verify_hashes(key)
    need(len(paths) == 1, 'Key must name exactly one PDB asset')
    [path] = paths.values()
    src = path.read_text(encoding='utf-8').splitlines()
    first_model = []
    for l in src:
        if l.startswith('ENDMDL'):
            break
        first_model.append(l.rstrip())
    sset = set(l.rstrip() for l in src)
    need(all(l.rstrip() in sset for l in lines[:-1]), 'Excerpt lines not copied unchanged from the source')

    atoms, resnames, chains = _atoms(inp['text'])
    need(chains == {chain}, 'Excerpt chain differs from the question chain')
    residues = sorted(resnames)
    need(len(residues) == 8, 'Excerpt must hold 8 distinct residues, found %d' % len(residues))
    need(all(r == {'LYS'} for r in resnames.values()), 'All 8 residues must be LYS')
    need(all((n, 'CA') in atoms and (n, 'NZ') in atoms for n in residues), 'CA or NZ missing')
    need([int(l[22:26]) for l in lines[:-1]] == sorted(int(l[22:26]) for l in lines[:-1]), 'Excerpt not sorted by residue number')
    srcset = [l for l in first_model if l.startswith('ATOM') and l[21] == chain and int(l[22:26]) in residues]
    need(sorted(srcset) == sorted(l.rstrip() for l in lines[:-1]), 'Excerpt is not exactly all ATOM lines of the 8 residues')

    # options
    pairs = {}
    for o in packet['options']:
        mo = re.fullmatch(r'Lys(\d+)–Lys(\d+)', o['value'])
        need(mo is not None, 'Option %s is not "LysI–LysJ"' % o['label'])
        i, j = int(mo.group(1)), int(mo.group(2))
        need(i < j, 'Option %s: smaller number must come first' % o['label'])
        pairs[o['label']] = (i, j)
    need(list(pairs) == LABELS, 'Options must be A-D')
    used = [n for p in pairs.values() for n in p]
    need(len(set(used)) == 8, 'The four options must use 8 distinct residues')
    need(sorted(used) == residues, 'Option residues differ from excerpt residues')

    # computation
    info, ok = {}, []
    for label, (i, j) in pairs.items():
        dn = _d(atoms[(i, 'NZ')], atoms[(j, 'NZ')])
        dc = _d(atoms[(i, 'CA')], atoms[(j, 'CA')])
        info[label] = dict(pair='%d-%d' % (i, j), NZ_NZ=round(dn, 4), CA_CA=round(dc, 4))
        if dn <= limit + EPS and dn < dc - EPS:
            ok.append(label)
        elif dn <= limit + EPS and abs(dn - dc) <= EPS:
            ok.append(label)  # tie counts as not "shorter": excluded below via margin check
            info[label]['tie'] = True
    need(len(ok) == 1, '%d pairs are crosslinkable (need exactly 1)' % len(ok))
    win = ok[0]
    dn, dc = info[win]['NZ_NZ'], info[win]['CA_CA']
    i, j = pairs[win]
    dn = _d(atoms[(i, 'NZ')], atoms[(j, 'NZ')])
    dc = _d(atoms[(i, 'CA')], atoms[(j, 'CA')])
    need(dn <= limit - MARGIN + EPS, 'Answer NZ-NZ %.3f lacks 0.5 A margin below the limit' % dn)
    need(dn <= dc - MARGIN + EPS, 'Answer NZ-NZ %.3f lacks 0.5 A margin below CA-CA %.3f' % (dn, dc))
    for label, (a, b) in pairs.items():
        if label == win:
            continue
        dn = _d(atoms[(a, 'NZ')], atoms[(b, 'NZ')])
        dc = _d(atoms[(a, 'CA')], atoms[(b, 'CA')])
        need(dn >= limit + MARGIN - EPS or dn >= dc + MARGIN - EPS, 'Wrong option %s fails no criterion by 0.5 A' % label)
        need(abs(dn - limit) >= MARGIN - EPS and abs(dn - dc) >= MARGIN - EPS,
             'Wrong option %s lies within 0.5 A of a criterion edge' % label)
    need(key['correct_label'] == win, 'Key label %s != recomputed label %s' % (key['correct_label'], win))
    need(key.get('numeric_answer') is None, 'numeric_answer must be None')
    return dict(label=win, recomputed=packet_option(packet, win),
                parameters=dict(crosslinker=xl, spacer_A=L, limit_A=limit, pairs=info),
                method='own PDB column parsing; NZ-NZ and CA-CA distances; limit and shorter-than-CA-CA criteria; margins 0.5 A')


def packet_option(packet, label):
    return next(o['value'] for o in packet['options'] if o['label'] == label)


CHECKERS = {'crosslink_design': crosslink_design}
