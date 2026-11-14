"""Review tooling L1-L3 (roadmap A6). Builds queues and records; never calls a model and never approves by itself.

  python tools/review.py queue [--all]                           # one-click queue -> docs/data/review-queue.json
                                                                 # (default: the 160 selection, tools/select_prototype.py)
  python tools/review.py record-l1 --unit named_bond_angle --reviewer "Name" --decision approved --notes "..."
  python tools/review.py record-l2 --unit named_bond_angle --reviewer "Name" --decision approved --notes "..." \
                                   [--model-review review.txt --model-id <model>]
  python tools/review.py l3-prompts --batch l3-001 [--out runs/review-l3-001]   # prompts for the sampled instances (local)
  python tools/review.py record-l3 --batch l3-001 --model-results model.jsonl [--human human.json] --date YYYY-MM-DD

  # agent panel (user decision 2026-11-12): build a packet outside the repository, give it to reviewers from other
  # vendors, then record their raw JSON outputs
  python tools/review.py agent-packet --level L1 --unit layer_gap --run <run dir> --out D:/GeoBench-review/packets/layer_gap-L1
  python tools/review.py record-agent --level L1 --unit layer_gap --author-vendor anthropic --author-model claude-opus-5-5 \
                                      --review moonshot:kimi-k2.8:review-kimi.json --review openai:gpt-6-luna:review-codex.json

L1/L2 records need a named human reviewer or an agent panel (templates/review-agent-questions.json: two or more
reviewers from two or more vendors, none from the author's) and are bound to the current code/registry hashes. L3 results must
cover the four fixed questions (templates/review-l3-questions.json) and are stored under reviews/L3/<batch>/.
Records are append-only: an existing file is never overwritten.
"""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import review_system as rs  # noqa: E402

LARGE = 40000


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding='utf-8'))


def context(ids=None):
    from task_families import FAMILIES
    import checkers
    registry = read('templates/registry.json')
    catalog = read('docs/data/catalog.json')
    workbench = read('docs/data/family-workbench.json')
    units = rs.units(registry, FAMILIES, checkers.CHECKERS, catalog, ids)
    return registry, catalog, workbench, units


def selection():
    """Ids of the 160 selection (docs/data/prototype-selection.json), or None when it has not been built."""
    path = ROOT / 'docs/data/prototype-selection.json'
    return set(json.loads(path.read_text(encoding='utf-8'))['selected_ids']) if path.exists() else None


def student_text(packet=None, record=None):
    if packet is None:
        return record.get('completeInput') or record.get('question', '')
    parts = [packet['question'], '', 'Options:'] + ['%s. %s %s' % (o['label'], o['value'], o.get('unit') or '') for o in packet['options']]
    parts += ['', 'Scope: ' + packet.get('scope', '')]
    for i in packet['inputs']:
        body = i.get('text')
        if body is None or len(body) > LARGE:
            body = '[large input published at docs/%s, sha256 %s; attach the file itself when prompting]' % (i.get('url'), i.get('sha256'))
        parts += ['', '===== %s (%s, %s) =====' % (i['name'], i['format'], i['unit']), body]
    return '\n'.join(parts)


def card(unit, registry, catalog, workbench, ids=None):
    """L1 family card: what the template claims plus two samples (student view and reviewer view)."""
    row = next((t for t in registry['templates'] if t['id'] == unit['registry_id']), {}) or {}
    keys = ('name', 'concept', 'inputs', 'physical_conditions', 'reasoning_scale', 'scale_limits', 'source_basis', 'answer_method',
            'distractor_mechanisms', 'four_choice_validation', 'principle', 'validation', 'limits', 'template_review')
    info = {k: row.get(k) for k in keys if row.get(k) is not None}
    samples = []
    if unit['kind'] == 'family':
        teachers = {t['id']: t for t in workbench['teacher_answers'] if t['family'] == unit['unit']}
        students = {s['id']: s for s in workbench['student_packets'] if s['id'] in teachers}
        chosen = {rs.review_form(q)['instance'] for q in catalog['questions'] if ids is None or q['id'] in ids}
        for iid in sorted(teachers, key=lambda i: (i not in chosen, i))[:2]:
            s, t = students[iid], teachers[iid]
            samples.append(dict(instance=iid, question=s['question'], options=s['options'], inputs=[i['name'] for i in s['inputs']],
                                correct_label=t['correct_label'],
                                audit=[dict(label=o['label'], rule=o.get('rule') or o.get('source_id'), reason=o.get('reason')) for o in t['option_audit']]))
    else:
        recs = [q for q in catalog['questions'] if q.get('lifecycle') == 'active' and rs.review_form(q)['unit'] == unit['unit']]
        for q in sorted(recs, key=lambda q: (ids is not None and q['id'] not in ids, q['id']))[:2]:
            samples.append(dict(record=q['id'], question=q.get('question'), answer=q.get('answer'), validation=q.get('validation')))
    return dict(template=info, samples=samples)


def reviewer_label(rec):
    """Display name of an L1/L2 record's reviewer: the human's name, or the models of an agent panel."""
    r = rec['reviewer']
    if r.get('kind') == 'agent_panel':
        return 'agent panel: ' + ', '.join(m.get('model', '?') for m in r.get('panel', []))
    return r['name']


def queue(date, scope='selection'):
    ids = selection() if scope == 'selection' else None
    if scope == 'selection' and ids is None:
        raise SystemExit('Run tools/select_prototype.py first, or use --all')
    registry, catalog, workbench, units = context(ids)
    records = rs.load_records()
    questions = rs.load_questions()
    items = rs.instances(catalog, ids)
    counts = {}
    for it in items:
        counts[it['unit']] = counts.get(it['unit'], 0) + 1
    unit_rows, states = [], {}
    for uid, u in sorted(units.items(), key=lambda kv: (kv[1]['kind'], kv[0])):
        b = rs.bindings(u, registry)
        l1, rec1 = rs.unit_state(uid, 'L1', b['L1'], records)
        l2, rec2 = rs.unit_state(uid, 'L2', b['L2'], records)
        states[uid] = (l1, l2)
        unit_rows.append(dict(u, bindings=b, L1=l1, L2=l2, instances=counts.get(uid, 0),
                              L1_record=rec1 and dict(reviewer=reviewer_label(rec1), date=rec1['date'], decision=rec1['decision']),
                              L2_record=rec2 and dict(reviewer=reviewer_label(rec2), date=rec2['date'], decision=rec2['decision']),
                              card=card(u, registry, catalog, workbench, ids)))
    l3_final = {r['id']: r.get('final') for b in records['L3'] for r in b.get('results', [])}
    stages = {it['id']: rs.instance_stage(it, states, l3_final) for it in items}
    seed = 'l3-batch-%03d' % (len(records['L3']) + 1)
    plan = rs.plan_l3(items, records['L3'], seed)
    everything = context()[3]
    summary = dict(scope=scope, units_all_active=len(everything), units=len(unit_rows), families=sum(u['kind'] == 'family' for u in unit_rows),
                   legacy_units=sum(u['kind'] == 'legacy' for u in unit_rows),
                   L1={s: sum(u['L1'] == s for u in unit_rows) for s in ('pending', 'approved', 'revise', 'stale')},
                   L2={s: sum(u['L2'] == s for u in unit_rows) for s in ('pending', 'approved', 'revise', 'stale')},
                   instances=len(items), forms={f: sum(it['form'] == f for it in items) for f in ('family', 'family-version', 'legacy')},
                   stages={s: sum(v == s for v in stages.values()) for s in ('not-verified',) + rs.STAGES},
                   next_l3_batch=seed, l3_sample=sum(p['sample'] for p in plan), l3_strata=len(plan),
                   l3_steady_state_sample=sum(min(p['size'], max(2, -(-p['size'] // 10))) for p in plan),
                   model_calls=0, reviews_recorded=dict(L1=len(records['L1']), L2=len(records['L2']), L3=len(records['L3'])))
    payload = dict(kind='review_queue', date=date, summary=summary, questions={k: v for k, v in questions.items() if k != '_sha256'},
                   questions_sha256=questions['_sha256'], units=unit_rows, l3_plan=plan, stages=stages,
                   forms={it['id']: dict(form=it['form'], instance=it['instance']) for it in items},
                   note='Tooling only: no L1/L2/L3 review has been run yet. Records are written by tools/review.py with a named human reviewer.'
                        + (' Scope: the 160 selection (proposal pending the professor); reserve questions are reviewed later.' if scope == 'selection' else ''))
    path = ROOT / 'docs/data/review-queue.json'
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    return summary


def safe(name):
    return re.sub(r'[^A-Za-z0-9_.-]', '_', name)


def record(level, unit_id, reviewer, decision, notes, date, model_review=None, model_id=None):
    registry, catalog, workbench, units = context()
    if unit_id not in units:
        raise SystemExit('Unknown review unit: ' + unit_id)
    if not reviewer or not reviewer.strip():
        raise SystemExit('A named human reviewer is required')
    rec = dict(level=level, unit=unit_id, decision=decision, notes=notes or '', date=date,
               reviewer=dict(kind='human', name=reviewer.strip()), bindings=rs.bindings(units[unit_id], registry)[level])
    if model_review:
        text = Path(model_review).read_bytes()
        rec['model_reviews'] = [dict(model=model_id, output_sha256=rs.sha(text), output=text.decode('utf-8'))]
    rs.validate_record(rec)
    return write_record(level, unit_id, date, rec)

def agent_packet(level, unit_id, run, out, n=4):
    """Everything a panel reviewer needs and nothing it must not see: the specification, the registry row, n samples
    (student view, attached files, reference answer with the reason for every option) and, for L2, the checker source.
    The generator is never copied. Samples are spread over structures first."""
    registry, catalog, workbench, units = context()
    if unit_id not in units or units[unit_id]['kind'] != 'family':
        raise SystemExit('Unknown task family: ' + unit_id)
    unit, questions = units[unit_id], rs.load_agent_questions()
    run, out = Path(run), Path(out)
    if out.exists() and any(out.iterdir()):
        raise SystemExit('Packet folder is not empty: %s' % out)
    students = {s['id']: s for s in json.loads((run / 'student-packets.json').read_text(encoding='utf-8')) if s['family'] == unit_id}
    teachers = {t['id']: t for t in json.loads((run / 'private-answers.json').read_text(encoding='utf-8')) if t['family'] == unit_id}
    ids = sorted(set(students) & set(teachers), key=lambda i: rs.sha(unit_id + i))
    if not ids:
        raise SystemExit('No %s instances in %s' % (unit_id, run))
    picked, seen = [], set()
    for iid in ids:
        key = (students[iid]['inputs'] or [dict(text=iid)])[0]['text'].split('\n')[0]
        if key not in seen and len(picked) < n:
            picked.append(iid)
            seen.add(key)
    picked += [i for i in ids if i not in picked][:max(0, n - len(picked))]
    (out / 'samples').mkdir(parents=True, exist_ok=True)
    spec = ROOT / 'templates/family-specs' / (unit_id + '.md')
    if spec.exists():
        (out / 'specification.md').write_bytes(spec.read_bytes())
    row = rs.registry_row(registry, unit_id)
    (out / 'registry-row.json').write_text(json.dumps(row, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    for iid in picked:
        st, te = students[iid], teachers[iid]
        d = out / 'samples' / safe(iid)
        d.mkdir()
        lines = ['# ' + iid, '', st['question'], '', 'Options:']
        lines += ['- %s. %s %s' % (o['label'], o['value'], o.get('unit') or '') for o in st['options']]
        lines += ['', 'Attached files: ' + ', '.join(i['name'] for i in st['inputs'])]
        (d / 'question.md').write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
        for i in st['inputs']:
            (d / safe(i['name'])).write_text(i['text'], encoding='utf-8', newline='\n')
        ref = dict(correct_label=te['correct_label'], numeric_answer=te.get('numeric_answer'),
                   options=[dict(label=o['label'], value=o.get('value'), rule=o.get('rule'), reason=o.get('reason'))
                            for o in te['option_audit']])
        (d / 'reference-answer.json').write_text(json.dumps(ref, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    if level == 'L2':
        (out / 'checker').mkdir()
        closure = rs.module_closure(unit['checker'])
        if any(f.startswith('task_families/') for f in closure):
            raise SystemExit('The checker imports generator code: %s' % [f for f in closure if f.startswith('task_families/')])
        for rel in sorted(set(closure) | {'checkers/common.py'}):
            (out / 'checker' / Path(rel).name).write_bytes((ROOT / rel).read_bytes())
    lv = questions['levels'][level]
    body = [lv['role'], '',
            'Packet contents: specification.md, registry-row.json, samples/<id>/ (question.md, the attached files, '
            'reference-answer.json)' + (', checker/ (the checker source)' if level == 'L2' else '')
            + '. The generator code is deliberately not included.', '',
            'Answer every question below. Be concrete: name the sample, the option or the line you mean.', '']
    body += ['%s. %s' % (q['id'], q['text']) for q in lv['questions']]
    body += ['', 'Reply with one JSON object and nothing else, in this format '
             '(decision is "approved" only if every verdict is "pass"):', '',
             json.dumps(dict(questions['output_format'], level=level, unit=unit_id), ensure_ascii=False, indent=1), '',
             'Save it in this folder as review-<your model name>.json.']
    (out / 'prompt.md').write_text('\n'.join(body) + '\n', encoding='utf-8', newline='\n')
    (out / 'packet.json').write_text(json.dumps(dict(level=level, unit=unit_id, run=str(run), samples=picked,
                                                     prompt_sha256=questions['_sha256']), ensure_ascii=False, indent=1) + '\n',
                                     encoding='utf-8', newline='\n')
    return out


def record_agent(level, unit_id, author_vendor, author_model, reviews, notes, date):
    """Store an agent panel's verdict: each review is vendor:model:path to the reviewer's raw JSON output."""
    registry, catalog, workbench, units = context()
    if unit_id not in units:
        raise SystemExit('Unknown review unit: ' + unit_id)
    questions = rs.load_agent_questions()
    panel = []
    for item in reviews:
        vendor, model, path = item.split(':', 2)
        text = Path(path).read_bytes().decode('utf-8-sig')
        panel.append(dict(vendor=vendor, model=model, decision=json.loads(text).get('decision'),
                          output_sha256=rs.sha(text), output=text))
    decision = 'approved' if all(m['decision'] == 'approved' for m in panel) else 'revise'
    rec = dict(level=level, unit=unit_id, decision=decision, notes=notes or '', date=date,
               reviewer=dict(kind='agent_panel', author=dict(vendor=author_vendor, model=author_model),
                             prompt_sha256=questions['_sha256'], panel=panel),
               bindings=rs.bindings(units[unit_id], registry)[level])
    rs.validate_record(rec)
    return write_record(level, unit_id, date, rec)


def write_record(level, unit_id, date, rec):
    folder = rs.REVIEWS / level
    folder.mkdir(parents=True, exist_ok=True)
    n = 1
    while (folder / ('%s-%s-%d.json' % (safe(unit_id), date, n))).exists():
        n += 1
    rec['seq'] = n
    path = folder / ('%s-%s-%d.json' % (safe(unit_id), date, n))
    path.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    return path



def l3_prompts(batch, out, scope='selection'):
    ids = selection() if scope == 'selection' else None
    registry, catalog, workbench, units = context(ids)
    records = rs.load_records()
    questions = rs.load_questions()
    items = rs.instances(catalog, ids)
    plan = rs.plan_l3(items, records['L3'], batch)
    by_id = {q['id']: q for q in catalog['questions']}
    students = {s['id']: s for s in workbench['student_packets']}
    teachers = {t['id']: t for t in workbench['teacher_answers']}
    out = Path(out)
    if out.exists():
        raise SystemExit('Output exists; use a new directory')
    (out / 'prompts').mkdir(parents=True)
    manifest = []
    for p in plan:
        for cid in p['ids']:
            rec = by_id[cid]
            inst = rs.review_form(rec)['instance']
            text = rs.l3_prompt(cid, student_text(students.get(inst), rec), rs.reviewer_packet(teachers.get(inst), rec), questions)
            (out / 'prompts' / ('%s.txt' % cid)).write_text(text, encoding='utf-8', newline='\n')
            manifest.append(dict(id=cid, unit=p['unit'], source=p['source'], stratum=p['stratum'], prompt_sha256=rs.sha(text)))
    (out / 'manifest.json').write_text(json.dumps(dict(batch=batch, questions_sha256=questions['_sha256'], plan=plan, prompts=manifest),
                                                  ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    return len(manifest)


def record_l3(batch, model_results, human, date):
    registry, catalog, workbench, units = context()
    questions = rs.load_questions()
    items = {it['id']: it for it in rs.instances(catalog)}
    results = [rs.validate_l3(json.loads(line), questions) for line in Path(model_results).read_text(encoding='utf-8').splitlines() if line.strip()]
    humans = json.loads(Path(human).read_text(encoding='utf-8')) if human else {}
    for iid, h in humans.items():
        if h.get('decision') not in ('pass', 'fail') or not (h.get('reviewer') or '').strip():
            raise SystemExit('Human verdicts need decision pass/fail and a named reviewer: ' + iid)
    tri = rs.triage(results, batch)
    rows = []
    for r in results:
        it = items[r['instance']]
        needs_human = r['instance'] in tri['flagged'] or r['instance'] in tri['calibration']
        h = humans.get(r['instance'])
        final = h['decision'] if h else ('pending' if needs_human else 'pass')
        rows.append(dict(id=r['instance'], unit=it['unit'], source=it['source'], cell=it['cell'], model=r, human=h,
                         needs_human=needs_human, final=final))
    folder = rs.REVIEWS / 'L3' / safe(batch)
    if folder.exists():
        raise SystemExit('Batch already recorded; use a new batch name')
    folder.mkdir(parents=True)
    path = folder / 'results.json'
    path.write_text(json.dumps(dict(batch=batch, date=date, questions_sha256=questions['_sha256'], triage=tri, results=rows),
                               ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    return path


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    q = sub.add_parser('queue')
    q.add_argument('--date', default=datetime.date.today().isoformat())
    q.add_argument('--all', action='store_true', help='every active question instead of the 160 selection')
    for level in ('l1', 'l2'):
        r = sub.add_parser('record-' + level)
        r.add_argument('--unit', required=True)
        r.add_argument('--reviewer', required=True)
        r.add_argument('--decision', required=True, choices=['approved', 'revise'])
        r.add_argument('--notes', default='')
        r.add_argument('--date', default=datetime.date.today().isoformat())
        if level == 'l2':
            r.add_argument('--model-review')
            r.add_argument('--model-id')
    ap = sub.add_parser('agent-packet')
    ap.add_argument('--level', required=True, choices=['L1', 'L2'])
    ap.add_argument('--unit', required=True)
    ap.add_argument('--run', required=True, help='run directory with student-packets.json and private-answers.json')
    ap.add_argument('--out', required=True, help='packet folder outside the repository')
    ap.add_argument('--samples', type=int, default=4)
    ra = sub.add_parser('record-agent')
    ra.add_argument('--level', required=True, choices=['L1', 'L2'])
    ra.add_argument('--unit', required=True)
    ra.add_argument('--author-vendor', required=True)
    ra.add_argument('--author-model', required=True)
    ra.add_argument('--review', action='append', required=True, help='vendor:model:path-to-raw-json (repeat)')
    ra.add_argument('--notes', default='')
    ra.add_argument('--date', default=datetime.date.today().isoformat())
    lp = sub.add_parser('l3-prompts')
    lp.add_argument('--batch', required=True)
    lp.add_argument('--out')
    lp.add_argument('--all', action='store_true')
    lr = sub.add_parser('record-l3')
    lr.add_argument('--batch', required=True)
    lr.add_argument('--model-results', required=True)
    lr.add_argument('--human')
    lr.add_argument('--date', required=True)
    a = p.parse_args()
    if a.cmd == 'queue':
        print(json.dumps(queue(a.date, 'all' if a.all else 'selection'), ensure_ascii=False))
    elif a.cmd in ('record-l1', 'record-l2'):
        level = a.cmd[-2:].upper()
        if level == 'L2' and bool(a.model_review) != bool(a.model_id):
            raise SystemExit('--model-review and --model-id go together')
        print(record(level, a.unit, a.reviewer, a.decision, a.notes, a.date, getattr(a, 'model_review', None), getattr(a, 'model_id', None)))
    elif a.cmd == 'agent-packet':
        print(agent_packet(a.level, a.unit, a.run, a.out, a.samples))
    elif a.cmd == 'record-agent':
        print(record_agent(a.level, a.unit, a.author_vendor, a.author_model, a.review, a.notes, a.date))
    elif a.cmd == 'l3-prompts':
        print(l3_prompts(a.batch, a.out or ROOT / 'runs' / ('review-' + safe(a.batch)), 'all' if a.all else 'selection'), 'prompts written')
    else:
        print(record_l3(a.batch, a.model_results, a.human, a.date))
