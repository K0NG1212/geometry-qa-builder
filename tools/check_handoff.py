"""The merge gate for a batch the structure line hands over (HANDOFF_2026-11-11.md section 5, checks 1-5).

The weak model that downloads structures and runs RUNBOOK steps 5b-9 is not trusted to say it did it right; this
tool looks at what it left behind. Run it in that workspace after the batch, before anything is merged:

    python tools/check_handoff.py                                  # new run = the workbench's run, old = HEAD's
    python tools/check_handoff.py --old-run family-pilot-v57 --new-run family-pilot-v58
    python tools/check_handoff.py --sample 40                      # re-verify 40 instances, not all (the full pass takes ~9 min)
    python tools/check_handoff.py --only 1,5 --json report.json

  1 whitelist    every changed file is one the structure line may touch (templates/handoff-whitelist.json), and
                 templates/structures.json only grew at the end
  2 byte-identical   every instance of the old run is in the new run with the same student packet, private answer,
                 numeric packet and stage record, byte for byte; an instance may vanish only if
                 templates/admission-map.json retires it (retire_family)
  3 independent  verify_all is re-run over the new run (not trusted from the saved file), the saved
                 independent-check file agrees with it, and it was made with the checker code in the repository
  4 counts       manifest, run, workbench, catalog, admission map and capacity file agree with one another, and
                 tools/batch_plan.py reproduces the committed docs/data/batch-plan.json
  5 line endings no file had its CRLF / LF style flipped (the 11-11 merge found eight)

Exit status 1 if any check has a FAIL. Structures themselves are checked by tools/check_structures.py.
"""
import argparse
import fnmatch
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))

WHITELIST = 'templates/handoff-whitelist.json'
CHECKS = OrderedDict([(1, '改动都在白名单里'), (2, '旧题逐字节不变'), (3, '独立复核全过'), (4, '计数咬合'), (5, '行尾没被翻')])
RUN_FILES = ('student-packets.json', 'private-answers.json', 'numeric-student-packets.json', 'stage-records.json')
TEXT_SUFFIXES = {'.md', '.json', '.jsonl', '.py', '.js', '.html', '.css', '.txt', '.csv', '.yml', '.yaml', '.xyz', '.cif', '.pdb'}


def finding(check, level, code, message):
    return OrderedDict(check=check, level=level, code=code, message=message)


# ---------------------------------------------------------------- reading the repository

class WorkTree:
    """Files as they are on disk in the workspace being checked."""

    def __init__(self, root):
        self.root = Path(root)

    def blob(self, rel):
        path = self.root / rel
        return path.read_bytes() if path.is_file() else None

    def listing(self, directory, pattern):
        return sorted(p.relative_to(self.root).as_posix() for p in (self.root / directory).glob(pattern))


class GitRef:
    """Files as a git ref has them -- what the workspace started from."""

    def __init__(self, root, ref='HEAD'):
        self.root, self.ref = Path(root), ref

    def blob(self, rel):
        done = subprocess.run(['git', '-c', 'safe.directory=%s' % self.root, '-C', str(self.root), 'show', '%s:%s' % (self.ref, rel)],
                              capture_output=True)
        return done.stdout if done.returncode == 0 else None

    def listing(self, directory, pattern):
        done = subprocess.run(['git', '-c', 'safe.directory=%s' % self.root, '-C', str(self.root), 'ls-tree', '--name-only', '-z',
                               self.ref, directory.rstrip('/') + '/'], capture_output=True)
        names = [n for n in done.stdout.decode('utf-8').split('\0') if n]
        return sorted(n for n in names if fnmatch.fnmatch(n.rsplit('/', 1)[-1], pattern))


def git(root, *args):
    done = subprocess.run(['git', '-c', 'safe.directory=%s' % root, '-c', 'core.quotepath=off', '-C', str(root), *args],
                          capture_output=True)
    if done.returncode:
        raise SystemExit('git %s 失败：%s' % (' '.join(args), done.stderr.decode('utf-8', 'replace').strip()[:200]))
    return done.stdout.decode('utf-8')


def changed_files(root):
    """[(status, path)] against HEAD: A added (new or untracked), M modified, D deleted."""
    out = []
    parts = git(root, 'diff', '--name-status', '--no-renames', '-z', 'HEAD').split('\0')
    for i in range(0, len(parts) - 1, 2):
        out.append((parts[i][0], parts[i + 1]))
    out += [('A', p) for p in git(root, 'ls-files', '--others', '--exclude-standard', '-z').split('\0') if p]
    return sorted(out, key=lambda x: x[1])


def jload(blob):
    return json.loads(blob.decode('utf-8')) if blob is not None else None


# ---------------------------------------------------------------- 1 whitelist

def glob_regex(pattern):
    """* stays inside a directory, ** crosses them."""
    out, i = '', 0
    while i < len(pattern):
        if pattern.startswith('**/', i):
            out += '(?:.*/)?'
            i += 3
        elif pattern.startswith('**', i):
            out += '.*'
            i += 2
        elif pattern[i] == '*':
            out += '[^/]*'
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile('^' + out + '$')


def rule_for(path, rules):
    for rule in rules:
        if glob_regex(rule['pattern']).match(path):
            return rule
    return None


def check_append_only(path, old, new, lists):
    out = []
    for name in lists:
        before, after = old.get(name, []), new.get(name, [])
        if after[:len(before)] != before:
            first = next((i for i, (a, b) in enumerate(zip(before, after)) if a != b), min(len(before), len(after)))
            out.append(finding(1, 'FAIL', 'not_append_only', '%s 的 %s 不是只在末尾追加：第 %d 条起与原来不同（原 %d 条，现 %d 条）'
                               % (path, name, first, len(before), len(after))))
    for key in sorted(set(old) | set(new)):
        if key not in lists and old.get(key) != new.get(key):
            out.append(finding(1, 'WARN', 'top_level_changed', '%s 的顶层键 %s 变了' % (path, key)))
    return out


def check_json_keys(path, old, new, keys):
    return [finding(1, 'FAIL', 'frozen_key_changed', '%s 里只有 %s 可以变，但 %s 变了' % (path, '、'.join(keys), k))
            for k in sorted(set(old) | set(new)) if k not in keys and old.get(k) != new.get(k)]


def check_prepend_only(path, old, new):
    at = old.find(b'\n## ')
    if at < 0:
        return []
    body = old[at:]
    if not new.endswith(body):
        return [finding(1, 'FAIL', 'sections_edited', '%s 原有各段必须逐字保留，只许在顶部新开一段；现在原有的段被改动或删除了' % path)]
    return []


def check_whitelist(changes, rules, old_blob, new_blob):
    """changes: [(status, path)]; old_blob / new_blob: path -> bytes, for the modes that look inside a file."""
    out = []
    for status, path in changes:
        rule = rule_for(path, rules)
        if rule is None:
            out.append(finding(1, 'FAIL', 'not_whitelisted', '%s（%s）不在结构线可以改的文件里' % (path, {'A': '新增', 'M': '修改', 'D': '删除'}[status])))
            continue
        mode = rule['mode']
        if mode == 'deny':
            out.append(finding(1, 'FAIL', 'denied', '%s 明确禁止：%s' % (path, rule.get('why', ''))))
        elif status == 'D':
            out.append(finding(1, 'FAIL', 'deleted', '%s 被删除了；结构线只许新增或修改，不许删文件' % path))
        elif status == 'M' and mode == 'new_only':
            out.append(finding(1, 'FAIL', 'modified_existing', '%s 是已有的%s，只许新增不许改' % (path, rule.get('why', '记录'))))
        elif status == 'M' and mode in ('append_only_lists', 'json_keys'):
            old, new = jload(old_blob(path)), jload(new_blob(path))
            out += (check_append_only(path, old, new, rule['lists']) if mode == 'append_only_lists'
                    else check_json_keys(path, old, new, rule['keys']))
        elif status == 'M' and mode == 'prepend_only':
            out += check_prepend_only(path, old_blob(path), new_blob(path))
    return out


# ---------------------------------------------------------------- 2 old questions byte for byte

def canonical(entry):
    return json.dumps(entry, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')


def read_run_file(run_dir, name):
    path = Path(run_dir) / name
    return {e['id']: e for e in json.loads(path.read_text(encoding='utf-8'))} if path.is_file() else None


def compare_runs(old_dir, new_dir, retired):
    """Findings plus counts. An old instance may be missing from the new run only if it is in `retired`."""
    out, stats = [], Counter()
    for name in RUN_FILES:
        old, new = read_run_file(old_dir, name), read_run_file(new_dir, name)
        if old is None:
            continue                                  # the old run did not have this file
        if new is None:
            out.append(finding(2, 'FAIL', 'file_missing', '新运行里没有 %s' % name))
            continue
        for ident, entry in old.items():
            if ident not in new:
                # the numeric packet of an instance is named 'N-' + instance (family_engine.py)
                if (ident[2:] if name.startswith('numeric') and ident.startswith('N-') else ident) in retired:
                    stats['retired'] += 1
                else:
                    out.append(finding(2, 'FAIL', 'vanished', '%s：旧运行的 %s 在新运行里没有了，入库表也没有登记退役（retire_family）' % (ident, name)))
            elif canonical(entry) != canonical(new[ident]):
                out.append(finding(2, 'FAIL', 'changed', '%s：%s 与旧运行不是逐字节相同' % (ident, name)))
            else:
                stats['identical'] += 1
    return out, stats


# ---------------------------------------------------------------- 3 independent check

def checker_hashes(repo, saved):
    """The hash of every file the saved check lists, from `repo`, plus any checker file it does not list."""
    now = {p: (hashlib.sha256(b).hexdigest() if (b := repo.blob(p)) is not None else None) for p in saved}
    for p in repo.listing('checkers', '*.py'):
        now.setdefault(p, hashlib.sha256(repo.blob(p)).hexdigest())
    return now


def check_independent(run_dir, saved_path, repo, reverify=True, sample=0):
    import verify_all
    out = []
    packets, keys, origin = verify_all.load(run=run_dir)
    ids = {p['id'] for p in packets}
    if ids != {k['id'] for k in keys}:
        out.append(finding(3, 'FAIL', 'packets_vs_keys', '学生题包 %d 条与参考答案 %d 条不是同一批 id' % (len(ids), len(keys))))
    saved_path = Path(saved_path)
    saved = json.loads(saved_path.read_text(encoding='utf-8')) if saved_path.is_file() else None
    if saved is None:
        out.append(finding(3, 'FAIL', 'independent_missing', '没有独立复核文件 %s（RUNBOOK 第 7 步）' % saved_path.name))
    else:
        if saved.get('checked') != len(ids) or saved.get('passed') != saved.get('checked') or saved.get('failed'):
            out.append(finding(3, 'FAIL', 'independent_not_green', '独立复核文件：检查 %s，通过 %s，失败 %d；运行里有 %d 条'
                               % (saved.get('checked'), saved.get('passed'), len(saved.get('failed') or []), len(ids))))
        elif saved.get('results') and {r['id'] for r in saved['results']} != ids:
            out.append(finding(3, 'FAIL', 'independent_other_ids', '独立复核文件检查的不是这一批题（id 集合对不上）'))
        stale = {p for p, h in checker_hashes(repo, saved.get('checker_sha256', {})).items() if saved.get('checker_sha256', {}).get(p) != h}
        if stale:
            out.append(finding(3, 'FAIL', 'checker_stale', '复核之后检查器代码变过，或复核时少了文件：%s' % '、'.join(sorted(stale)[:6])))
    if reverify:
        chosen = packets[:sample] if sample else packets
        keep = {p['id'] for p in chosen}
        report = verify_all.verify(chosen, [k for k in keys if k['id'] in keep], origin)
        if report['passed'] != report['checked'] or report['failed']:
            out.append(finding(3, 'FAIL', 'reverify_failed', '重新跑独立复核：%d 条里 %d 条没过（%s）' % (
                report['checked'], report['checked'] - report['passed'], '；'.join('%s %s' % (f['id'], f['problem']) for f in report['failed'][:3]))))
    return out, dict(instances=len(ids), reverified=(sample or len(ids)) if reverify else 0)


# ---------------------------------------------------------------- 4 counts agree

def pruned_back(pruned, manifest_ids, restored=()):
    """Pruned instances that are in the manifest again, other than those the selection rule restores
    (templates/batch-selection-rule.json restore_pruned, user decision 2026-11-16)."""
    pruned_ids = set()
    for batch in pruned.get('batches', {}).values():
        pruned_ids |= set(batch.get('ids', {}))
    return sorted((pruned_ids & set(manifest_ids)) - set(restored))


def check_counts(run_dir, repo, catalog, admission, manifest, workbench, capacity, pruned, plan_now, plan_committed,
                 restored=()):
    """Pure over the loaded files, so a test can break one at a time. restored: the rule's restore_pruned ids."""
    out, run = [], Path(run_dir)
    sha = lambda b: hashlib.sha256(b).hexdigest()
    load = lambda n: json.loads((run / n).read_text(encoding='utf-8'))
    verification, packets = load('verification.json'), load('student-packets.json')
    answers, stages, numeric = load('private-answers.json'), load('stage-records.json'), load('numeric-student-packets.json')
    ids = {p['id'] for p in packets}
    mids = [i['id'] for i in manifest['items']]
    bad = lambda code, msg: out.append(finding(4, 'FAIL', code, msg))

    if len(mids) != len(set(mids)):
        bad('manifest_duplicates', '实例清单里有重复的 id（%d 条，唯一 %d）' % (len(mids), len(set(mids))))
    if verification['attempted'] != len(mids):
        bad('attempted_vs_manifest', '运行尝试了 %d 条，清单有 %d 条' % (verification['attempted'], len(mids)))
    if len(packets) != verification['passed'] or len(answers) != len(packets) or len(stages) != len(packets):
        bad('run_files', '通过 %d 条；学生题包 %d、参考答案 %d、生成记录 %d' % (verification['passed'], len(packets), len(answers), len(stages)))
    if verification['attempted'] - verification['passed'] != len(verification['failures']):
        bad('failures', '尝试 %d、通过 %d，但失败记录有 %d 条' % (verification['attempted'], verification['passed'], len(verification['failures'])))
    if not ids <= set(mids):
        bad('packets_not_in_manifest', '运行里有 %d 条题不在实例清单里' % len(ids - set(mids)))
    failed = {f['id'] for f in verification['failures']}
    if set(mids) - ids != failed:
        bad('manifest_vs_run', '清单里没有出题也没有失败记录的有 %d 条' % len(set(mids) - ids - failed))
    if verification.get('manifest_sha256') != sha(repo.blob('templates/family-manifest.json')):
        bad('manifest_hash', '运行记的清单哈希与现在的 templates/family-manifest.json 不符：运行之后清单又变过')
    if verification.get('registry_sha256') != sha(repo.blob('templates/registry.json')):
        bad('registry_hash', '运行记的注册表哈希与现在的 templates/registry.json 不符：运行之后注册表又变过')
    wb = lambda k: len(workbench[k])
    if workbench['run'] != run.name or wb('student_packets') != len(packets) or wb('teacher_answers') != len(answers)             or wb('stage_records') != len(stages) or wb('numeric_student_packets') != len(numeric):
        bad('workbench', '工作台是 %s（题包 %d、数值题包 %d）；运行是 %s（题包 %d、数值题包 %d）：第 8 步导出没跑，或跑的是别的运行'
            % (workbench['run'], wb('student_packets'), wb('numeric_student_packets'), run.name, len(packets), len(numeric)))

    questions = catalog['questions']
    active = {q['familyInstance'] for q in questions if q.get('lifecycle') == 'active' and q.get('familyInstance')}
    if active != ids:
        bad('catalog_vs_run', '目录里在用的家族题 %d 条，运行通过 %d 条；只在目录 %d 条、只在运行 %d 条（第 9 步入库没跑全）'
            % (len(active), len(ids), len(active - ids), len(ids - active)))
    listed = [e['instance'] for e in admission['instances']]
    if len(listed) != len(set(listed)) or set(listed) != ids:
        bad('admission_vs_run', '入库表登记 %d 条（唯一 %d），运行通过 %d 条' % (len(listed), len(set(listed)), len(ids)))
    by_id = {q['id']: q for q in questions}
    for entry in admission.get('retire_family', []):
        q = by_id.get(entry['catalog_id'])
        if q is None or q.get('lifecycle') != 'archived' or q.get('familyInstance') != entry['instance'] or entry['instance'] in ids:
            bad('retire_family', '退役登记 %s（%s）与目录对不上：目录里要有这一条、已归档、实例相同，且这一批运行里不能再出现'
                % (entry['catalog_id'], entry['instance']))
    back = pruned_back(pruned, mids, restored)
    if back:
        bad('pruned_in_manifest', '剪枝记录里的 %d 条又回到了实例清单里（规则文件 restore_pruned 没有登记）：%s'
            % (len(back), ', '.join(back[:5])))

    totals = capacity['totals']
    for key in ('proposals', 'sampled', 'accepted', 'estimated_admissible'):
        got = sum(r.get(key, 0) for r in capacity['rows'])
        if got != totals[key]:
            bad('capacity_totals', '容量文件的合计 %s = %s，逐行相加是 %s' % (key, totals[key], got))
    for r in capacity['rows']:
        if sum(r.get('cells', {}).values()) != r['accepted']:
            bad('capacity_cells', '容量文件 %s × %s：接受 %d，分到各格的合计 %d' % (r['family'], r['structure'], r['accepted'], sum(r['cells'].values())))
            break
    if plan_now != plan_committed:
        bad('batch_plan', 'tools/batch_plan.py 重跑的结果与 docs/data/batch-plan.json 不一致：差距分析没更新（第 10 步）')
    return out


# ---------------------------------------------------------------- 5 line endings

def line_ending_flip(path, old, new):
    """A file whose CRLF lines changed by more than the lines that really changed has had its style flipped."""
    norm = lambda b: [l.rstrip(b'\r') for l in b.split(b'\n')]
    old_c, new_c = Counter(norm(old)), Counter(norm(new))
    added, deleted = sum((new_c - old_c).values()), sum((old_c - new_c).values())
    delta = new.count(b'\r\n') - old.count(b'\r\n')
    if delta > added or -delta > deleted:
        return [finding(5, 'FAIL', 'line_endings_flipped', '%s：CRLF 行从 %d 变成 %d（真正改动的行：增 %d、删 %d），行尾被整体翻了'
                        % (path, old.count(b'\r\n'), new.count(b'\r\n'), added, deleted))]
    return []


def check_line_endings(changes, old_blob, new_blob):
    out = []
    for status, path in changes:
        if Path(path).suffix.lower() not in TEXT_SUFFIXES:
            continue
        new = new_blob(path)
        if new is None or b'\0' in new[:4096]:
            continue
        if status == 'M':
            old = old_blob(path)
            if old is not None:
                out += line_ending_flip(path, old, new)
        elif status == 'A' and new.count(b'\r\n') and new.count(b'\n') > new.count(b'\r\n'):
            out.append(finding(5, 'WARN', 'mixed_endings', '新文件 %s 里 CRLF 与 LF 混用' % path))
    return out


# ---------------------------------------------------------------- driver

def run_name(blob):
    data = jload(blob)
    return data.get('run') if data else None


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--root', default=str(ROOT), help='要检查的工作区（默认这个仓库）')
    parser.add_argument('--old-run', help='上一版运行名；默认取 HEAD 里 docs/data/family-workbench.json 的 run')
    parser.add_argument('--new-run', help='这一批的运行名；默认取工作区里 docs/data/family-workbench.json 的 run')
    parser.add_argument('--only', help='只跑这几条（逗号分隔，如 1,5）')
    parser.add_argument('--no-reverify', action='store_true', help='第 ③ 条不重新跑 verify_all，只信保存的文件（不推荐）')
    parser.add_argument('--sample', type=int, default=0, help='第 ③ 条只重跑前 N 个实例（完整重跑约 9 分钟）')
    parser.add_argument('--json', help='把结果写成 JSON')
    args = parser.parse_args()
    root = Path(args.root).resolve()
    work, head = WorkTree(root), GitRef(root)
    wanted = {int(x) for x in args.only.split(',')} if args.only else set(CHECKS)
    findings, notes = [], OrderedDict()
    changes = changed_files(root)
    rules = json.loads((ROOT / WHITELIST).read_text(encoding='utf-8'))['rules']

    if 1 in wanted:
        findings += check_whitelist(changes, rules, head.blob, work.blob)
        notes[1] = '%d 个改动的文件' % len(changes)
    new_name = args.new_run or run_name(work.blob('docs/data/family-workbench.json'))
    old_name = args.old_run or run_name(head.blob('docs/data/family-workbench.json'))
    new_dir, old_dir = root / 'runs' / str(new_name), root / 'runs' / str(old_name)
    if wanted & {2, 3, 4}:
        if not new_name or not new_dir.is_dir():
            findings.append(finding(2, 'FAIL', 'no_new_run', '找不到这一批的运行目录 %s' % new_dir))
            wanted -= {2, 3, 4}
        elif new_name == old_name:
            findings.append(finding(2, 'FAIL', 'same_run', '这一批的运行 %s 与 HEAD 的是同一个：要换新目录重跑（RUNBOOK 第 6 步）' % new_name))
            wanted -= {2, 3}
    if 2 in wanted:
        retired = {e['instance'] for e in (jload(work.blob('templates/admission-map.json')) or {}).get('retire_family', [])}
        found, stats = compare_runs(old_dir, new_dir, retired)
        findings += found
        notes[2] = '%s → %s：逐字节相同 %d 项，退役 %d 项' % (old_name, new_name, stats['identical'], stats['retired'])
    if 3 in wanted:
        found, stats = check_independent(new_dir, root / 'runs' / ('%s-independent-check.json' % new_name), work,
                                         reverify=not args.no_reverify, sample=args.sample)
        findings += found
        notes[3] = '%d 个实例，重新跑了 %d 个' % (stats['instances'], stats['reverified'])
    if 4 in wanted:
        import batch_plan
        rd = lambda rel: jload(work.blob(rel))
        findings += check_counts(new_dir, work, rd('docs/data/catalog.json'), rd('templates/admission-map.json'),
                                 rd('templates/family-manifest.json'), rd('docs/data/family-workbench.json'),
                                 rd('docs/data/enumeration-capacity.json'), rd('templates/pruned-instances.json'),
                                 batch_plan.plan(), rd('docs/data/batch-plan.json'),
                                 rd('templates/batch-selection-rule.json').get('restore_pruned', {}).get('ids', {}))
        notes[4] = '清单、运行、工作台、目录、入库表、容量文件、差距分析'
    if 5 in wanted:
        findings += check_line_endings(changes, head.blob, work.blob)
        notes[5] = '%d 个改动的文件' % len(changes)

    counts = Counter((f['check'], f['level']) for f in findings)
    for f in findings:
        if f['level'] != 'INFO':
            print('%-4s %s %-22s %s' % (f['level'], '①②③④⑤'[f['check'] - 1], f['code'], f['message']))
    print()
    for n in sorted(wanted | {f['check'] for f in findings}):
        fails, warns = counts[(n, 'FAIL')], counts[(n, 'WARN')]
        print('%s %s  %s%s%s' % ('①②③④⑤'[n - 1], '通过' if not fails else '不通过（%d 处）' % fails, CHECKS[n],
                                '  — ' + notes[n] if n in notes and not fails else '', '，警告 %d' % warns if warns else ''))
    total_fail = sum(v for (n, lvl), v in counts.items() if lvl == 'FAIL')
    print('\n%s' % ('可以合并' if not total_fail else '不能合并：%d 处 FAIL' % total_fail))
    if args.json:
        Path(args.json).write_bytes((json.dumps(OrderedDict(root=str(root), old_run=old_name, new_run=new_name, notes=notes,
                                                            findings=findings), ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    sys.exit(1 if total_fail else 0)


if __name__ == '__main__':
    main()
