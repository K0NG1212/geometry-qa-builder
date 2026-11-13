"""Independent checker for the salt_bridge family (spec: templates/family-specs/salt_bridge.md)."""
import re
from decimal import Decimal
from .common import need, find, LABELS
from .migrated import verbatim, dec_dist

TEMPLATE = ('The excerpt contains the ATOM records of the 8 residues involved, from chain {CHAIN} of PDB entry {PDB} ({CONTEXT}), '
            'copied unchanged (angstrom). A salt bridge is a pair of an acidic residue (Asp or Glu) and a basic residue (Lys or Arg) '
            'in which at least one side-chain carboxylate oxygen (Asp OD1 or OD2, Glu OE1 or OE2) lies within 4.0 Å of at least '
            'one side-chain nitrogen (Lys NZ, Arg NE, NH1 or NH2). Exactly one of the four candidate pairs forms a salt bridge. '
            'Which pair is it?')
ACID_ATOMS = {'Asp': ('OD1', 'OD2'), 'Glu': ('OE1', 'OE2')}
BASE_ATOMS = {'Lys': ('NZ',), 'Arg': ('NE', 'NH1', 'NH2')}
CUTOFF = Decimal('4.0')
ANSWER_MAX = Decimal('3.8')
WRONG_MIN = Decimal('4.3')
OPTION_RE = re.compile(r'(Asp|Glu)([1-9]\d*)–(Lys|Arg)([1-9]\d*)')


def _template_regex():
    parts = re.split(r'(\{CHAIN\}|\{PDB\}|\{CONTEXT\})', TEMPLATE)
    out = []
    for p in parts:
        if p == '{CHAIN}':
            out.append(r'(?P<chain>[A-Za-z0-9]+)')
        elif p == '{PDB}':
            out.append(r'(?P<pdb>[0-9A-Za-z]{4})')
        elif p == '{CONTEXT}':
            out.append(r'(?P<context>.+)')
        else:
            out.append(re.escape(p))
    return re.compile(''.join(out))


QUESTION_RE = _template_regex()


def _read_excerpt(text):
    """Residues as {(resname, number): {atom_name: (x, y, z) Decimal tuple}}, fixed PDB columns."""
    lines = text.splitlines()
    need(lines and lines[-1].strip() == 'END', 'Excerpt must end with an END line')
    residues, meta, order = {}, {}, []
    for line in lines[:-1]:
        need(line.startswith('ATOM'), 'Excerpt line is not an ATOM record: ' + line[:20])
        need(len(line) >= 54, 'ATOM line too short for coordinates')
        need(line[16] == ' ', 'Alternate location present (column 17): ' + line.strip())
        need(line[26] == ' ', 'Insertion code present (column 27): ' + line.strip())
        number = int(line[22:26])
        need(number >= 1, 'Residue number < 1: ' + line.strip())
        resname = line[17:20].strip().title()
        atom = line[12:16].strip()
        xyz = tuple(Decimal(line[c:c + 8].strip()) for c in (30, 38, 46))
        key = (resname, number)
        need(number not in {k[1] for k in residues if k != key}, 'Residue number %d used by two residue names' % number)
        need(atom not in residues.setdefault(key, {}), 'Duplicate atom %s in %s%d' % (atom, resname, number))
        residues[key][atom] = xyz
        meta.setdefault(key, set()).add(line[21])
        order.append(number)
    need(order == sorted(order), 'Excerpt residues not sorted by residue number')
    return residues, meta


def salt_bridge(packet, key):
    q = packet['question']
    m = QUESTION_RE.fullmatch(q.strip())
    need(m is not None, 'Question does not match the salt_bridge template')
    chain, pdb, context = m.group('chain'), m.group('pdb'), m.group('context')
    need('\n' not in q, 'Question must be a single line')

    need(len(packet['inputs']) == 1, 'Exactly one input expected')
    inp = packet['inputs'][0]
    need(inp.get('format') == 'pdb-excerpt', 'Input format must be pdb-excerpt')
    need(inp.get('unit') == 'angstrom', 'Input unit must be angstrom')
    expected_name = '%s-%s-design-excerpt.pdb' % (pdb, chain)
    need(inp.get('name') == expected_name, 'Attachment name %r != %r' % (inp.get('name'), expected_name))
    source = verbatim(inp['text'], key)
    residues, chains = _read_excerpt(inp['text'])
    need(all(c == {chain} for c in chains.values()), 'Excerpt atoms not all from chain ' + chain)
    # Spec section 3, the other direction: every ATOM line of these residues in the source (first model) is in the excerpt.
    numbers = {k[1] for k in residues}
    want = []
    for line in source.read_text(encoding='utf-8').splitlines():
        if line.startswith('ENDMDL'):
            break
        if line.startswith('ATOM') and line[21] == chain and int(line[22:26]) in numbers:
            want.append(line.rstrip())
    have = [l.rstrip() for l in inp['text'].splitlines() if l.startswith('ATOM')]
    missing = [l for l in want if l not in set(have)]
    need(not missing, 'Excerpt lacks %d ATOM line(s) of its residues, e.g. %s' % (len(missing), missing[:1]))
    need(len(want) == len(have), 'Excerpt has %d ATOM lines, the source has %d for these residues' % (len(have), len(want)))

    options = packet['options']
    need([o['label'] for o in options] == LABELS, 'Options must be exactly A, B, C, D')
    pairs = {}
    for o in options:
        om = OPTION_RE.fullmatch(o['value'])
        need(om is not None, 'Option %s malformed: %r' % (o['label'], o['value']))
        pairs[o['label']] = ((om.group(1), int(om.group(2))), (om.group(3), int(om.group(4))))
    used = [r for p in pairs.values() for r in p]
    need(len(set(used)) == 8, 'Options must use 8 distinct residues')
    need(set(used) == set(residues), 'Excerpt residues differ from the residues named in the options')

    for res, atoms in residues.items():
        table = ACID_ATOMS.get(res[0]) or BASE_ATOMS.get(res[0])
        need(table is not None, 'Unexpected residue type %s%d' % res)
        need('CA' in atoms, 'CA missing in %s%d' % res)
        for name in table:
            need(name in atoms, 'Atom %s missing in %s%d' % (name, res[0], res[1]))

    d_sc, d_ca = {}, {}
    for label, (a, b) in pairs.items():
        d_sc[label] = min(dec_dist(residues[a][x], residues[b][y]) for x in ACID_ATOMS[a[0]] for y in BASE_ATOMS[b[0]])
        d_ca[label] = dec_dist(residues[a]['CA'], residues[b]['CA'])
    bridges = [l for l in LABELS if d_sc[l] <= CUTOFF]
    need(len(bridges) == 1, '%d pairs satisfy the 4.0 A criterion (need exactly 1)' % len(bridges))
    label = bridges[0]
    need(d_sc[label] <= ANSWER_MAX, 'Answer d_sc %.3f exceeds 3.8 A margin' % d_sc[label])
    for l in LABELS:
        if l != label:
            need(d_sc[l] >= WRONG_MIN, 'Option %s d_sc %.3f is below the 4.3 A margin' % (l, d_sc[l]))
    need(key['correct_label'] == label, 'Key label %s != recomputed label %s' % (key['correct_label'], label))
    need(key.get('numeric_answer') is None, 'numeric_answer must be None')

    fmt = lambda d: '%.3f' % d
    return dict(label=label,
                recomputed='%s: min side-chain O-N %s A' % (options[LABELS.index(label)]['value'], fmt(d_sc[label])),
                parameters=dict(chain=chain, pdb=pdb, context=context,
                                d_sidechain_ON={l: fmt(d_sc[l]) for l in LABELS},
                                d_CA_CA={l: fmt(d_ca[l]) for l in LABELS}),
                method='Own PDB column parser; Decimal minimum side-chain carboxylate O to basic N distance; 4.0 A cutoff with 3.8/4.3 A margins')


CHECKERS = {'salt_bridge': salt_bridge}
