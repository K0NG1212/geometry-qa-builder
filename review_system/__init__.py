"""Review system L1-L3 (roadmap A6): records, hash bindings, instance status and stratified sampling.

Design (HANDOFF section 7b):
  L0  automatic verification of every instance (independent checkers; already in place)
  L1  task-family review, once per family: a panel of models from at least two vendors other than the author's reads
      the specification and samples and answers fixed questions (templates/review-agent-questions.json); a human
      record (the user arbitrating) is still accepted and overrides when it is newer
  L2  checker review, once per family: the same kind of panel reads the independent checker against the specification
  L3  stratified spot check per batch: a lightweight model answers four fixed questions; every flag goes to a human,
      and a calibration sample of model passes also goes to a human
Records live in reviews/ (append-only JSON). Each L1/L2 record is bound to SHA-256 hashes of the code and
registry row it approved; when those change the record becomes stale and the family must be reviewed again.
Nothing here calls a model or approves anything by itself: records are written only by tools/review.py, from a
named human's decision or from the saved raw outputs of an agent panel (user decision 2026-11-12).
"""
import ast
import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEWS = ROOT / 'reviews'
QUESTIONS = ROOT / 'templates/review-l3-questions.json'
AGENT_QUESTIONS = ROOT / 'templates/review-agent-questions.json'
DECISIONS = {'L1': ('approved', 'revise'), 'L2': ('approved', 'revise')}
VERDICTS = ('pass', 'flag')
STAGES = ('L0', 'L1+L2', 'L3', 'formal')


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode('utf-8')).hexdigest()


def file_sha(rel):
    path = ROOT / rel
    return sha(path.read_bytes()) if path.exists() else None


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


# ------------------------------------------------------------------ review units and bindings
def registry_row(registry, family):
    for t in registry['templates']:
        if family in t.get('engine_families', []) or family == t['id'] or family in t.get('legacy_families', []):
            return t
    return None


def review_form(q):
    """The form a catalog record is reviewed in: its own family instance; for a legacy record, the first independently
    checked four-choice version linked under familyVersions (reviewed with that family); otherwise the legacy template."""
    if q.get('familyInstance'):
        return dict(form='family', unit=q['family'], instance=q['familyInstance'], l0=q.get('independentCheck') == 'pass')
    for v in q.get('familyVersions', []):
        if v.get('independentCheck') == 'pass':
            return dict(form='family-version', unit=v['family'], instance=v['instance'], l0=True)
    return dict(form='legacy', unit='legacy:' + (q.get('family') or q['id']), instance=None, l0=bool(q.get('prototypeScreeningPassed')))


def units(registry, families, checkers, catalog, ids=None):
    """One review unit per task family plus one per legacy template family whose records have no checked family
    version. With ids (e.g. the 160 selection) only the units those records need are returned."""
    out = {}
    needed = None
    if ids is not None:
        needed = {review_form(q)['unit'] for q in catalog['questions'] if q['id'] in ids}
    for f, info in families.items():
        if needed is not None and f not in needed:
            continue
        row = registry_row(registry, f)
        fn = checkers.get(f)
        checker_file = fn.__module__.replace('.', '/') + '.py' if fn else None
        out[f] = dict(unit=f, kind='family', ability=info['ability'], registry_id=row['id'] if row else None,
                      generator=info['module'], checker=checker_file, checker_function=fn.__name__ if fn else None)
    for q in catalog['questions']:
        if q.get('lifecycle') == 'active' and (ids is None or q['id'] in ids) and review_form(q)['form'] == 'legacy':
            f = review_form(q)['unit']
            if f not in out:
                row = registry_row(registry, q.get('family') or '')
                out[f] = dict(unit=f, kind='legacy', ability=q['ability'], registry_id=row['id'] if row else None,
                              generator=None, checker=None, checker_function=None,
                              code=[c for c in (row or {}).get('code', []) if (ROOT / c).exists()])
    return out


def module_closure(rel):
    """The file plus every module of its own package it imports, transitively (relative imports and absolute
    task_families / checkers imports). Added 2026-11-12: the L2 packets held only the checker file and common.py,
    while the checkers also call checkers/cells.py and functions of other family checkers, so a reviewer never saw
    them and a change to them left the record current."""
    packages = ('task_families', 'checkers')
    seen, todo = set(), [rel]
    while todo:
        cur = todo.pop()
        if cur in seen or not (ROOT / cur).exists():
            continue
        seen.add(cur)
        package = cur.split('/')[0]
        for node in ast.walk(ast.parse((ROOT / cur).read_text(encoding='utf-8'))):
            names = []
            if isinstance(node, ast.ImportFrom):
                base = package if node.level == 1 else (node.module or '').split('.')[0] if node.level == 0 else None
                if base in packages:
                    mod = (node.module or '') if node.level == 1 else '.'.join((node.module or '').split('.')[1:])
                    names = [mod] if mod else [a.name for a in node.names]
                    names = ['%s/%s.py' % (base, n.replace('.', '/')) for n in names]
                    if mod and not (ROOT / names[0]).exists():
                        names = ['%s/%s/__init__.py' % (base, mod.replace('.', '/'))]
            elif isinstance(node, ast.Import):
                names = ['%s.py' % a.name.replace('.', '/') for a in node.names if a.name.split('.')[0] in packages and '.' in a.name]
            todo += [n for n in names if (ROOT / n).exists()]
    return sorted(seen)


def bindings(unit, registry):
    """Hashes an L1 / L2 record is bound to: the registry row and every module of the generator's (L1) or the
    checker's (L2) own package that it imports. Any change makes the record stale."""
    row = next((t for t in registry['templates'] if t['id'] == unit['registry_id']), None)
    row_sha = sha(canonical(row)) if row else None
    if unit['kind'] == 'family':
        l1 = dict({'registry_row': row_sha}, **{f: file_sha(f) for f in module_closure(unit['generator'])})
        l2 = {f: file_sha(f) for f in module_closure(unit['checker']) + ['checkers/common.py']} if unit['checker'] else {}
    else:
        l1 = {'registry_row': row_sha}
        l2 = {c: file_sha(c) for c in unit.get('code', [])}
    return dict(L1=l1, L2=l2)


# ------------------------------------------------------------------ records
def validate_record(rec):
    """Schema check for an L1 / L2 record; returns the record or raises ValueError."""
    need(rec.get('level') in DECISIONS, 'level must be L1 or L2')
    need(isinstance(rec.get('unit'), str) and rec['unit'], 'unit missing')
    need(rec.get('decision') in DECISIONS[rec['level']], 'decision must be approved or revise')
    reviewer = rec.get('reviewer') or {}
    if reviewer.get('kind') == 'agent_panel':
        validate_panel(rec)
    else:
        need(reviewer.get('kind') == 'human' and reviewer.get('name', '').strip(),
             'L1/L2 decisions need a named human reviewer or an agent panel')
    need(isinstance(rec.get('bindings'), dict) and rec['bindings'], 'bindings missing')
    need(isinstance(rec.get('date'), str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', rec['date']), 'date must be YYYY-MM-DD')
    for m in rec.get('model_reviews', []):
        need(m.get('model') and m.get('output_sha256'), 'model review needs model id and output hash')
    return rec


def load_agent_questions():
    raw = AGENT_QUESTIONS.read_bytes()
    q = json.loads(raw.decode('utf-8'))
    q['_sha256'] = sha(raw)
    return q


def validate_panel(rec, questions=None):
    """An agent-panel L1 / L2 record: at least two reviewers from at least two vendors, none from the author's vendor,
    each with its raw output stored verbatim (hash-checked) and answering exactly the fixed questions of the level;
    the record is approved only if every reviewer approved."""
    questions = questions or load_agent_questions()
    rule = questions['panel']
    reviewer = rec['reviewer']
    need(reviewer.get('prompt_sha256') == questions['_sha256'], 'panel answered a different question set')
    author = (reviewer.get('author') or {}).get('vendor', '').strip().lower()
    need(author, 'panel record must name the author vendor')
    panel = reviewer.get('panel') or []
    need(len(panel) >= rule['min_reviewers'], 'panel needs at least %d reviewers' % rule['min_reviewers'])
    vendors = [(m.get('vendor') or '').strip().lower() for m in panel]
    need(all(vendors) and all((m.get('model') or '').strip() for m in panel), 'every panel member needs a vendor and a model id')
    need(len(set(vendors)) >= rule['min_vendors'], 'panel needs at least %d vendors' % rule['min_vendors'])
    need(author not in vendors, 'no panel member may come from the author vendor')
    ids = sorted(q['id'] for q in questions['levels'][rec['level']]['questions'])
    for m in panel:
        need(m.get('output_sha256') == sha(m.get('output', '')), 'panel output does not match its hash: ' + m['model'])
        try:
            out = json.loads(m['output'])
        except ValueError:
            raise ValueError('panel output is not JSON: ' + m['model'])
        need(out.get('level') == rec['level'] and out.get('unit') == rec['unit'], 'panel output is for another unit or level: ' + m['model'])
        need(sorted(out.get('answers') or {}) == ids, 'panel output must answer exactly the fixed questions: ' + m['model'])
        need(all((v or {}).get('verdict') in VERDICTS for v in out['answers'].values()), 'bad verdict in ' + m['model'])
        derived = 'approved' if all(v['verdict'] == 'pass' for v in out['answers'].values()) else 'revise'
        need(out.get('decision') == derived == m.get('decision'), 'panel decision must follow its verdicts: ' + m['model'])
    overall = 'approved' if all(m['decision'] == 'approved' for m in panel) else 'revise'
    need(rec['decision'] == overall, 'panel record decision must be approved only when every member approved')
    return rec


def validate_l3(result, questions):
    ids = [q['id'] for q in questions['questions']]
    need(isinstance(result.get('instance'), str), 'instance missing')
    need((result.get('reviewer') or {}).get('kind') in ('model', 'human'), 'reviewer kind must be model or human')
    need((result.get('reviewer') or {}).get('name', '').strip(), 'reviewer name/model id missing')
    answers = result.get('answers') or {}
    need(sorted(answers) == sorted(ids), 'answers must cover exactly the four fixed questions')
    for k, v in answers.items():
        need(v.get('verdict') in VERDICTS and isinstance(v.get('reason', ''), str), 'bad verdict for ' + k)
    need(result.get('questions_sha256') == questions['_sha256'], 'result was produced with a different question set')
    return result


def load_questions():
    raw = QUESTIONS.read_bytes()
    q = json.loads(raw.decode('utf-8'))
    q['_sha256'] = sha(raw)
    return q


def load_records(root=None):
    root = root or REVIEWS
    recs = dict(L1=[], L2=[], L3=[])
    for level in ('L1', 'L2'):
        for p in sorted((root / level).glob('*.json')) if (root / level).exists() else []:
            recs[level].append(validate_record(json.loads(p.read_text(encoding='utf-8'))))
    if (root / 'L3').exists():
        for p in sorted((root / 'L3').glob('*/results.json')):
            batch = json.loads(p.read_text(encoding='utf-8'))
            recs['L3'].append(batch)
    return recs


def unit_state(unit_id, level, current, records):
    """approved (current) | revise (current) | stale | pending: the latest record for the unit decides."""
    mine = [r for r in records[level] if r['unit'] == unit_id]
    if not mine:
        return 'pending', None
    last = sorted(mine, key=lambda r: (r['date'], r.get('seq', 0)))[-1]
    if last['bindings'] != current:
        return 'stale', last
    return last['decision'], last


# ------------------------------------------------------------------ instances, strata, sampling
def cell(reasoning_nm):
    for lo, hi in ((0.1, 1), (1, 10), (10, 100), (100, 1000)):
        if reasoning_nm is not None and lo <= reasoning_nm < hi:
            return '%g-%g' % (lo, hi)
    return 'out-of-range'


def instances(catalog, ids=None):
    """Active catalog records (optionally only ids) with the review form, unit, source and scale cell used for stratification."""
    out = []
    for q in catalog['questions']:
        if q.get('lifecycle') != 'active' or (ids is not None and q['id'] not in ids):
            continue
        f = review_form(q)
        out.append(dict(id=q['id'], unit=f['unit'], form=f['form'], instance=f['instance'], source=q.get('paper') or 'unknown',
                        cell='%s %s' % (q['domain'], cell(q.get('reasoningSizeNm'))), ability=q['ability'], l0=f['l0']))
    return out


def stratum(item):
    return '%s | %s | %s' % (item['unit'], item['source'], item['cell'])


def rank_key(seed, item_id):
    return sha('%s|%s' % (seed, item_id))


def plan_l3(items, history, seed, fraction=0.10, minimum=2):
    """Stratified sample. A stratum whose unit or source has never passed an L3 batch is checked in full
    (first batch of a new family or source); stable strata get max(minimum, ceil(fraction * n))."""
    passed_units, passed_sources = set(), set()
    for batch in history:
        for r in batch.get('results', []):
            if r.get('final') == 'pass':
                passed_units.add(r['unit'])
                passed_sources.add(r['source'])
    groups = {}
    for it in items:
        groups.setdefault(stratum(it), []).append(it)
    plan = []
    for key, members in sorted(groups.items()):
        first = members[0]['unit'] not in passed_units or members[0]['source'] not in passed_sources
        n = len(members) if first else min(len(members), max(minimum, math.ceil(fraction * len(members))))
        chosen = sorted(members, key=lambda it: rank_key(seed, it['id']))[:n]
        plan.append(dict(stratum=key, unit=members[0]['unit'], source=members[0]['source'], cell=members[0]['cell'],
                         size=len(members), sample=n, rule='first batch: all' if first else 'stable: max(%d, %d%%)' % (minimum, fraction * 100),
                         ids=sorted(it['id'] for it in chosen)))
    return plan


def calibration_sample(model_results, seed, fraction=0.10, minimum=3):
    """Model passes that also go to a human, to calibrate the model reviewer."""
    passes = [r['instance'] for r in model_results if all(a['verdict'] == 'pass' for a in r['answers'].values())]
    n = min(len(passes), max(minimum, math.ceil(fraction * len(passes))))
    return sorted(sorted(passes, key=lambda i: rank_key(seed + '/calibration', i))[:n])


def triage(model_results, seed):
    """Human queue after the model pass: every flagged instance plus the calibration sample."""
    flagged = sorted(r['instance'] for r in model_results if any(a['verdict'] == 'flag' for a in r['answers'].values()))
    return dict(flagged=flagged, calibration=calibration_sample(model_results, seed))


def instance_stage(item, unit_states, l3_final):
    if not item['l0']:
        return 'not-verified'
    l1, l2 = unit_states.get(item['unit'], ('pending', 'pending'))
    if l1 != 'approved' or l2 != 'approved':
        return 'L0'
    if l3_final.get(item['id']) != 'pass':
        return 'L1+L2'
    return 'formal'


# ------------------------------------------------------------------ L3 prompt
def reviewer_packet(teacher, record):
    """What the model reviewer sees besides the student packet: answer, option audit, source and limits."""
    if teacher:
        return dict(correct_label=teacher['correct_label'], numeric_answer=teacher.get('numeric_answer'),
                    option_audit=[{k: o.get(k) for k in ('label', 'value', 'rule', 'source_id', 'reason', 'is_correct') if k in o} for o in teacher['option_audit']],
                    source=teacher['source'], license=teacher.get('license'), limits=(teacher.get('checks') or {}).get('limits'),
                    # The recomputed quantities, not only the conclusion: without them a reviewing model can just
                    # agree or disagree with a sentence, instead of following d -> 2theta -> margin for itself.
                    checks={k: v for k, v in (teacher.get('checks') or {}).items() if k != 'limits'},
                    scales=teacher.get('scales'))
    return dict(answer=record.get('answer'), source=record.get('source'), attribution=record.get('attribution'),
                validation=record.get('validation'), rubric=record.get('rubric'))


def l3_prompt(item_id, student_text, reviewer, questions):
    lines = [questions['instructions'], '', 'Instance: %s' % item_id, '', '=== STUDENT PACKET ===', student_text, '',
             '=== REVIEWER PACKET ===', json.dumps(reviewer, ensure_ascii=False, indent=1), '', '=== QUESTIONS ===']
    lines += ['%s: %s' % (q['id'], q['prompt']) for q in questions['questions']]
    lines += ['', 'Output schema: ' + json.dumps(questions['output_schema'], ensure_ascii=False)]
    return '\n'.join(lines) + '\n'
