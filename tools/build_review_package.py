"""Review package for the advisor's L3 check: a copy of the per-question folders, made safe to share privately.

  python tools/build_review_package.py --qa D:/GeoBench-data/qa \
      --out D:/GeoBench-review/hf-package/GeoBench-review-2026-11 [--papers-root <repo with inputs/>] [--force]

Input is the tree tools/export_qa_folders.py writes (one folder per question plus `_toolkit/` and index.json).
It is only read. The output is a copy of it with four changes:

  1. Paper full texts are kept only where the licence explicitly allows redistribution. The licence of each
     question's paper comes from docs/data/license-audit.json (keyed by the catalog's `paper` field) and, for
     JATS XML, must also be stated in the copy itself. Anything else -- arXiv's non-exclusive licence, PMC author
     manuscripts, "all rights reserved", NC/ND terms, or no licence found -- counts as not redistributable: the full
     text and the two files rendered from it (论文核对.html, SOURCE_CHECK.txt) are dropped and source/EXCERPT.md
     takes their place, with the verbatim sentences the question rests on, where they are, and the DOI.
  2. info.json and instruction.md of those questions are patched to describe what is actually in the folder.
  3. Top level: README.md (Chinese guide for the reviewer, with the Hugging Face dataset-card YAML header),
     审核总表.xlsx (one row per question plus a stratified sample to review first), 论文许可处理表.md and
     PACKAGE_MANIFEST.json.
  4. Next to the package: UPLOAD.md with the commands the user runs; nothing here logs in or uploads.

The package is the quality-checking copy (answers included), never what a model under test is given.
"""
import argparse
import collections
import datetime
import html
import json
import random
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))

TOOLKIT = '_toolkit'
MARKER = 'PACKAGE_MANIFEST.json'
SEED = 20261117
ERRORS = '出题常见错误一览.md'
SAMPLE = 150
PAPER_KINDS = ('measured_values_from_paper_no_coordinates', 'evidence_from_paper_no_coordinates')
# Licences that allow anyone to redistribute the work as it is. Everything else is treated as "no".
REDISTRIBUTABLE = {'CC-BY-4.0': 'CC BY 4.0', 'CC-BY-3.0': 'CC BY 3.0', 'CC-BY-SA-4.0': 'CC BY-SA 4.0',
                   'CC0-1.0': 'CC0 1.0', 'public-domain': '公有领域'}
PAPER_SUFFIX = ('.pdf', '.xml')
RENDERED = ('论文核对.html', 'SOURCE_CHECK.txt')      # rendered from the full text by review_system/stock.py
DOMAIN = {'biology': '生物', 'chemistry': '化学', 'materials': '材料', 'quantum': '物理', 'physics': '物理'}
ABILITY = {'perception': '感知', 'inference': '推断', 'design': '设计'}
VERDICTS = ('通过', '需修改', '不通过')
TREATMENT = {'full_text': '全文', 'excerpt': '摘录（EXCERPT.md）',
             'no_copy_in_folder': '许可允许，但文件夹里没有全文副本'}
NL = chr(10)


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_text(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding='utf-8', newline=NL)


def write_json(path, obj):
    write_text(path, json.dumps(obj, ensure_ascii=False, indent=1) + NL)


# ----------------------------------------------------------------------------------------------- licences

def licence_in_copy(path):
    """The licence a JATS XML states about itself, normalised; None when it states none we recognise."""
    if Path(path).suffix != '.xml':
        return None
    raw = Path(path).read_text(encoding='utf-8', errors='replace')
    block = ' '.join(re.findall(r'<license\b.*?</license>', raw, re.S)) or ''
    if not block:
        return None
    m = re.search(r'creativecommons\.org/licenses/(by(?:-sa)?)/(\d\.\d)', block)
    if m:
        return 'CC-%s-%s' % (m.group(1).upper(), m.group(2))
    m = re.search(r'\bCC[- ]BY(-SA)?[- ](\d\.\d)\b', block)
    if m:
        return 'CC-BY%s-%s' % ('-SA' if m.group(1) else '', m.group(2))
    m = re.search(r'Creative Commons Attribution(-ShareAlike)? (\d\.\d)', block)
    if m:
        return 'CC-BY%s-%s' % ('-SA' if m.group(1) else '', m.group(2))
    return None


class Licences:
    """Per-question paper licence decisions, from the licence audit and the paper copy itself."""

    def __init__(self, audit, catalog):
        self.rows = {r['source']: r for r in audit['rows']}
        self.paper_of = {q['id']: q.get('paper') for q in catalog['questions']}

    def decide(self, qid, paper_file):
        """(full_text_allowed, licence, basis, row) for the paper behind question `qid`."""
        key = self.paper_of.get(qid)
        row = self.rows.get(key) if key else None
        if row is None:
            return False, None, '许可审计里查不到这道题的论文来源（catalog paper=%s），按不允许处理' % key, None
        licence = row.get('license')
        basis = ['许可审计 %s：%s（确认方式 %s，审计结论 %s）'
                 % (row['source'], row.get('license_label') or licence, row.get('confirmation'), row.get('verdict'))]
        if licence not in REDISTRIBUTABLE:
            basis.append('CC BY-NC/ND 类许可只允许非商业、原样转发，放到第三方托管平台是否算在内不明确，保守按不允许处理'
                         if licence and 'NC' in licence else '该许可不授权第三方再分发全文')
            return False, licence, '；'.join(basis), row
        if row.get('confirmation') not in ('publisher_copy', 'publisher_page'):
            basis.append('许可只有本库自己的记录、没有出版方原文佐证，按不明确处理')
            return False, licence, '；'.join(basis), row
        if paper_file is not None and Path(paper_file).suffix == '.xml':
            stated = licence_in_copy(paper_file)
            if stated != licence:
                basis.append('全文副本自身写的许可是 %s，与审计不一致或未写明，按不明确处理' % stated)
                return False, licence, '；'.join(basis), row
            basis.append('全文 XML 的 <license> 也写明 %s' % REDISTRIBUTABLE[stated])
        return True, licence, '；'.join(basis), row


# ----------------------------------------------------------------------------------------------- excerpts

def trim(passage, wanted, limit=700):
    """The sentences of a located window that carry the fact, verbatim, with … where the window was cut."""
    from review_system import sources
    parts = re.split(r'(?<=[.!?;])\s+(?=[A-Z(\[“"])', passage.strip('… ').strip())
    keep = [i for i, s in enumerate(parts) if any(sources.found(t, s) for t in wanted)]
    if not keep:
        return passage[:limit]
    lo, hi = min(keep), max(keep)
    text = ' '.join(parts[lo:hi + 1])
    if len(text) > limit:
        text = ' … '.join(parts[i] for i in keep)
        text = text[:limit] + ('…' if len(text) > limit else '')
    return ('…' if lo > 0 or not parts[0][:1].isupper() else '') + text + ('…' if hi < len(parts) - 1 else '')


STOP = set('''about above after again also among because been before being below between both cannot could does doing
during each either every from further have having into itself just more most much must only other over same should
since some such than that their them then there these they this those through under until very were what when where
which while whose with within would show shows shown image images region regions paper measured observed'''.split())


def keywords(text):
    return sorted({w.lower()[:6] for w in re.findall(r'[A-Za-z][A-Za-z-]{4,}', text)} - {w[:6] for w in STOP})


def sentences_of(body):
    return [s for s in re.split(r'(?<=[.!?])\s+(?=[A-Z(\[])', body) if 30 <= len(s) <= 800]


def keyword_located(segs, text, keep=1):
    """For a fact with no number or name to search for: the sentences sharing most of its content words.

    Weaker than the number match, so it is reported as such and asks for a reviewer's check."""
    kw = keywords(text)
    if len(kw) < 3:
        return []
    need = max(4, int(0.5 * len(kw) + 0.999))
    scored = []
    for label, body in segs:
        for s in sentences_of(body):
            words = {w.lower()[:6] for w in re.findall(r'[A-Za-z][A-Za-z-]{4,}', s)}
            score = sum(1 for k in kw if k in words)
            if score >= need:
                scored.append((score, -len(s), label, s))
    scored.sort(reverse=True)
    return [(score, len(kw), label, s) for score, _, label, s in scored[:keep]]


def evidence_facts(folder):
    """[(Ei, text)] from the question's evidence attachment."""
    out = []
    for path in sorted((folder / 'source' / 'data').glob('*.txt')):
        for line in path.read_text(encoding='utf-8').splitlines():
            m = re.match(r'^(E\d+)[.:]\s*(.+)$', line.strip())
            if m:
                out.append((m.group(1), m.group(2)))
    return out


def md(text):
    """Text safe inside a markdown blockquote line (no stray backslash escapes, no line breaks)."""
    return re.sub(r'\s+', ' ', str(text)).replace('\\', '\\\\').strip()


def excerpt_md(qid, info, paper_path, licence, basis):
    """EXCERPT.md: what the question uses from a paper that may not be redistributed, quoted and located."""
    from review_system import sources
    orig, loc = info.get('originality') or {}, info.get('locator') or {}
    links = [m.group(0) for u in orig.get('links') or [] for m in [re.match(r'https?://[^\s；;，,（(）)]+', u)] if m]
    doi = next((u for u in links if 'doi.org' in u), None)
    if not doi:
        m = re.search(r'doi:\s*(10\.[^\s,;；，)）]+)', loc.get('paper') or orig.get('citation') or '')
        doi = 'https://doi.org/' + m.group(1) if m else None
    if not doi:                                            # arXiv's own DOI for the preprint
        m = next((re.search(r'arxiv\.org/abs/(\d{4}\.\d{4,5})', u) for u in links if 'arxiv.org/abs/' in u), None)
        doi = 'https://doi.org/10.48550/arXiv.%s（arXiv 预印本）' % m.group(1) if m else None
    lines = ['# %s · 原文摘录' % qid, '',
             '这篇论文的许可不允许再分发全文，所以本文件夹**不附全文**，只逐字摘录题目实际用到的原文句子，'
             '并标明位置，供核对题目不是编造的。完整原文请经下面的 DOI 或链接自行访问。', '',
             '- 论文：%s' % md(loc.get('paper') or orig.get('citation') or '—'),
             '- DOI：%s' % (doi or '—'),
             '- 链接：%s' % ('；'.join(links) or '—'),
             '- 许可：%s' % md(orig.get('license') or licence or '未知'),
             '- 不附全文的依据：%s' % md(basis), '']
    segs = sources.segments(paper_path) if paper_path else []
    if not segs:
        lines += ['> **本机没有这篇论文的副本，无法自动摘录。** 请经 DOI 打开原文，按下面卡片记的位置人工核对。', '']
    status = dict(facts=0, located=0, unlocated=[])
    facts = evidence_facts(Path(info['_folder'])) if info.get('_folder') else []
    where = loc.get('facts') or {}
    if facts:
        lines += ['## 逐条事实', '',
                  '「题目里的转述」是附件 `data/` 里给考生的那句话；「原文」是从论文副本里按其中的数字与专名定位到的段落，'
                  '照抄未改（PDF 抽取的文字可能有连字、断行造成的小瑕疵）。位置是从原文读出的页码或小节/表号，'
                  '「卡片记的位置」是出题时人工记录的，两者不一致时以原文为准并请记入备注。', '']
    for key, text in facts:
        status['facts'] += 1
        lines += ['### %s' % key, '', '- 题目里的转述：%s' % md(text), '- 卡片记的位置：%s' % md(where.get(key) or '—')]
        hits = []
        if segs:
            numbers, named = sources.tokens(text)
            hits = sources.best_located(segs, numbers, named, keep=2)
            wanted = named + numbers
        weak = keyword_located(segs, text) if segs and not hits else []
        if hits:
            status['located'] += 1
            for score, label, passage in hits:
                lines += ['- 原文位置：%s（命中 %d/%d 个数字或专名）' % (label, score, len(wanted)), '',
                          '  > %s' % md(html.unescape(trim(passage, wanted))), '']
        elif weak:
            status['located'] += 1
            status.setdefault('by_keywords', []).append(key)
            for score, total, label, sentence in weak:
                lines += ['- 原文位置：%s（这条没有数字可查，按实词重合定位：%d/%d 个词，请核对是否就是这一句）'
                          % (label, score, total), '', '  > %s' % md(html.unescape(sentence)), '']
        else:
            status['unlocated'].append(key)
            lines += ['- 原文：**未能自动定位**，请按卡片记的位置人工核对。', '']
    others = [(k, v) for k, v in loc.items() if k not in ('asset_files', 'paper', 'facts') and v]
    if others:
        lines += ['## 题目用到的其他原文位置（出题时记录）', '']
        for k, v in others:
            lines.append('- %s：%s' % (k, md(json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v)))
        lines.append('')
    lines += ['---', '',
              '摘录只为审核核对题目来源，版权归原作者与出版方；请勿转载。本文件由 tools/build_review_package.py 生成。', '']
    return NL.join(lines), status


# ----------------------------------------------------------------------------------------------- packaging

def paper_files(source):
    return sorted(p for p in source.iterdir() if p.is_file() and p.suffix.lower() in PAPER_SUFFIX)


def fallback_paper(row, papers_root):
    """The audit's full-text path, under the main checkout, for a question folder that carries no copy."""
    if not row or not row.get('fulltext_checked') or not papers_root:
        return None
    path = Path(papers_root) / row['fulltext_checked']
    return path if path.exists() else None


OLD_ROLES = ('论文全文（本地副本，按许可不得再分发）', '论文全文（本地副本，不得再分发）')
EXCERPT_ROW = '| `EXCERPT.md` | 原文逐字摘录与位置（论文许可不允许再分发全文，审核包未附全文） |'
EXCERPT_LINE = '- 论文全文按许可未随审核包附带；题目用到的原文句子逐字摘录在本目录的 `EXCERPT.md`，附 DOI。'


def patch_instruction(path, removed, kept_role):
    """Make instruction.md describe the folder as packaged. `removed` empty means the full text was kept."""
    out, placed = [], False
    for line in path.read_text(encoding='utf-8').splitlines():
        hit = [n for n in removed if '`%s`' % n in line]
        if hit and line.startswith('|'):                    # the file table: one row per file
            if any(r in line for r in OLD_ROLES) and not placed:
                out.append(EXCERPT_ROW)
                placed = True
            continue
        if hit and '论文全文就在本目录' in line:
            out.append(EXCERPT_LINE)
            continue
        if kept_role:
            for r in OLD_ROLES:
                line = line.replace(r, kept_role)
        out.append(line)
    note = ['', '## 审核包说明（打包时加）', '']
    if removed:
        if not placed:
            out.append(EXCERPT_LINE)
        note.append('论文许可不允许再分发全文：%s 已从审核包里去掉，改放 `EXCERPT.md`（逐字摘录 + 位置 + DOI）。'
                    % '、'.join('`%s`' % n for n in removed))
    else:
        note.append('论文全文按其许可允许再分发，随包附带：%s。' % kept_role)
    path.write_text(NL.join(out + note) + NL, encoding='utf-8', newline=NL)


def patch_source_txt(path, paper_names):
    if not path.exists() or not paper_names:
        return
    text = path.read_text(encoding='utf-8')
    new = text.replace('已复制到本目录', '按许可未随审核包附带，题目用到的原文见 EXCERPT.md')
    if new != text:
        path.write_text(new, encoding='utf-8', newline=NL)


def patch_info(path, removed, excerpt, kept_role, decision):
    info = read_json(path)
    files = []
    for f in info.get('files') or []:
        name = f['path'].split('/')[-1]
        if name in removed:
            continue
        if kept_role and f.get('role', '').startswith('论文全文'):
            f = dict(f, role=kept_role)
        files.append(f)
    if excerpt:
        files.append({'path': 'source/EXCERPT.md', 'role': '原文逐字摘录与位置（全文按许可不随审核包附带）'})
    info['files'] = files
    info['review_package'] = decision
    write_json(path, info)


def handle_papers(qid, folder, info, licences, papers_root):
    """Apply the licence decision to one copied folder. Returns the record for the paper table, or None."""
    source = folder / 'source'
    kind = (info.get('data_origin') or {}).get('kind')
    found = paper_files(source)
    if not found and kind not in PAPER_KINDS:
        return None
    paper = found[0] if found else None
    allowed, licence, basis, row = licences.decide(qid, paper)
    orig, loc = info.get('originality') or {}, info.get('locator') or {}
    record = dict(id=qid, kind=kind, source=row['source'] if row else None,
                  paper=loc.get('paper') or orig.get('citation'),
                  links=orig.get('links') or [], license=licence,
                  license_label=(row or {}).get('license_label') or licence, basis=basis,
                  file=paper.name if paper else None)
    if allowed:
        role = '论文全文（%s，允许再分发）' % REDISTRIBUTABLE[licence]
        record.update(treatment='full_text' if paper else 'no_copy_in_folder', excerpt=None)
        patch_instruction(source / 'instruction.md', [], role)
        patch_info(folder / 'info.json', [], False, role,
                   dict(paper_licence=licence, treatment='full_text', basis=basis))
        return record
    text_from = paper or fallback_paper(row, papers_root)
    removed = [p.name for p in found] + [n for n in RENDERED if (source / n).exists()]
    info['_folder'] = str(folder)
    text, status = excerpt_md(qid, info, text_from, licence, basis)
    write_text(source / 'EXCERPT.md', text)
    for name in removed:
        (source / name).unlink()
    patch_instruction(source / 'instruction.md', removed, None)
    patch_source_txt(source / 'SOURCE.txt', [p.name for p in found])
    patch_info(folder / 'info.json', removed, True, None,
               dict(paper_licence=licence, treatment='excerpt', basis=basis, removed=removed,
                    excerpt_from=Path(text_from).name if text_from else None))
    record.update(treatment='excerpt', removed=removed, excerpt=status,
                  excerpt_from=('题目文件夹里的副本' if paper else ('主仓库 ' + row['fulltext_checked'] if text_from else None)))
    return record


# ----------------------------------------------------------------------------------------------- table and sample

def answer_text(qa):
    a = qa.get('answer') or {}
    if a.get('text'):
        return a['text']
    if a.get('numeric') is not None:
        return '%s %s' % (a['numeric'], a.get('unit') or '')
    return str(a.get('label') or a.get('value') or '')


def rows_for(qa_root, ids, catalog, tree):
    from subdomain_map import scale_of
    cat = {q['id']: q for q in catalog['questions']}
    rows = []
    for qid in ids:
        folder = qa_root / qid
        info, qa = read_json(folder / 'info.json'), read_json(folder / 'QA.json')
        cls, origin = info.get('classification') or {}, info.get('data_origin') or {}
        q = cat.get(qid)
        leaf = None
        if q is not None and tree is not None:
            try:
                leaf = tree.question(q)
            except KeyError:
                leaf = None
        leaf = leaf or cls.get('subdomain')
        sub = leaf or ''
        if tree is not None and leaf in tree.leaf:
            one = tree.leaf[leaf]
            sub = '%s %s（%s）' % (leaf, one['name'], tree.level1[one['l1']]['name'])
        size = q.get('reasoningSizeNm') if q else None
        rows.append(dict(id=qid, family=(info.get('how_to_extract') or {}).get('family') or qa.get('family'),
                         domain=cls.get('domain'), ability=cls.get('ability'),
                         scale=('%s nm' % scale_of(size)) if size is not None else (cls.get('scale') or ''),
                         subdomain=sub, title=info.get('title') or qa.get('title'), answer=answer_text(qa),
                         origin=origin.get('kind'), origin_label=origin.get('what_it_is') or '',
                         folder=qid + '/'))
    return rows


def stratified(rows, n=SAMPLE, seed=SEED):
    """At least one per family x domain x ability stratum; the rest in proportion to stratum size."""
    strata = collections.defaultdict(list)
    for r in rows:
        strata[(r['family'] or '', r['domain'] or '', r['ability'] or '')].append(r['id'])
    keys = sorted(strata)
    take = {k: 1 for k in keys}
    left = max(0, n - len(keys))
    spare = {k: len(strata[k]) - 1 for k in keys}
    total = sum(spare.values())
    if left and total:
        quota = {k: left * spare[k] / total for k in keys}
        for k in keys:
            take[k] += min(spare[k], int(quota[k]))
        rest = n - sum(take.values())
        for k in sorted(keys, key=lambda k: (-(quota[k] - int(quota[k])), k)):
            if rest <= 0:
                break
            if take[k] < len(strata[k]):
                take[k] += 1
                rest -= 1
    rng = random.Random(seed)
    picked = {}
    for k in keys:
        for qid in sorted(rng.sample(sorted(strata[k]), take[k])):
            picked[qid] = ('%s × %s × %s' % (k[0], DOMAIN.get(k[1], k[1]), ABILITY.get(k[2], k[2])), len(strata[k]))
    return picked, len(keys)


COLUMNS = ['编号', '题型族', '领域', '能力', '尺度格', '子领域', '标题', '正确答案', '数据来源类型', '文件夹路径',
           '审核结论', '备注']
WIDTH = {'编号': 10, '题型族': 22, '领域': 7, '能力': 7, '尺度格': 11, '子领域': 26, '标题': 50, '正确答案': 40,
         '数据来源类型': 30, '文件夹路径': 12, '审核结论': 11, '备注': 40, '抽样层': 40, '层内题数': 9}


def write_sheet(path, rows, picked, n_strata, papers):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    head = PatternFill('solid', fgColor='DDE6F0')
    fill = PatternFill('solid', fgColor='FFF7D6')
    wb = Workbook()

    def table(ws, columns, values):
        ws.append(columns)
        for c in ws[1]:
            c.font, c.fill = Font(bold=True), head
        for v in values:
            ws.append(v)
        dv = DataValidation(type='list', formula1='"%s"' % ','.join(VERDICTS), allow_blank=True,
                            showErrorMessage=True, errorTitle='审核结论', error='请从下拉框选：' + ' / '.join(VERDICTS))
        ws.add_data_validation(dv)
        vcol = columns.index('审核结论') + 1 if '审核结论' in columns else None
        for r in range(2, ws.max_row + 1):
            for c in ws[r]:
                c.alignment = Alignment(wrap_text=True, vertical='top')
            if vcol:
                dv.add(ws.cell(row=r, column=vcol))
                ws.cell(row=r, column=vcol).fill = fill
                ws.cell(row=r, column=vcol + 1).fill = fill
            link = ws.cell(row=r, column=columns.index('文件夹路径') + 1)
            if link.value:
                link.hyperlink = link.value
                link.font = Font(color='1F5FBF', underline='single')
        for i, h in enumerate(columns, 1):
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = WIDTH.get(h, 16)
        ws.freeze_panes = 'B2'
        ws.auto_filter.ref = ws.dimensions

    def values(r):
        return [r['id'], r['family'], DOMAIN.get(r['domain'], r['domain']), ABILITY.get(r['ability'], r['ability']),
                r['scale'], r['subdomain'], r['title'], r['answer'], '%s（%s）' % (r['origin_label'], r['origin']),
                r['folder'], None, None]

    ws = wb.active
    ws.title = '全部题目'
    table(ws, COLUMNS, [values(r) for r in rows])
    ws2 = wb.create_sheet('建议优先审')
    by_id = {r['id']: r for r in rows}
    table(ws2, COLUMNS + ['抽样层', '层内题数'],
          [values(by_id[q]) + [picked[q][0], picked[q][1]] for q in sorted(picked)])
    ws3 = wb.create_sheet('论文许可')
    cols = ['编号', '论文', '许可', '处理方式', '依据', '链接']
    ws3.append(cols)
    for c in ws3[1]:
        c.font, c.fill = Font(bold=True), head
    for p in papers:
        ws3.append([p['id'], p['paper'], p['license_label'], TREATMENT[p['treatment']],
                    p['basis'], '；'.join(p['links'])])
    for i, w in enumerate((10, 60, 24, 18, 60, 40), 1):
        ws3.column_dimensions[ws3.cell(row=1, column=i).column_letter].width = w
    for row in ws3.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical='top')
    ws4 = wb.create_sheet('填写说明')
    for line in ['每题一行。「审核结论」用下拉框选：通过 / 需修改 / 不通过；「备注」写理由（需修改或不通过时必填：哪里错、应改成什么）。',
                 '「建议优先审」页是按 题型族 × 领域 × 能力 分层抽的 %d 道（共 %d 层，每层至少 1 道，随机种子 %d，可复现）；'
                 '时间有限时先审这一页，结论直接填在这一页即可。' % (len(picked), n_strata, SEED),
                 '「文件夹路径」可点击，打开该题的文件夹（需与本表放在同一目录下）。',
                 '「论文许可」页列出依赖论文的题目，以及论文全文是否随包附带。',
                 '审核要点见 README.md 第 4 节。']:
        ws4.append([line])
    ws4.column_dimensions['A'].width = 120
    wb.save(path)


# ----------------------------------------------------------------------------------------------- docs

FAMILIES = [(r'NC-ND', 'CC BY-NC-ND 4.0（只附摘录）'), (r'BY-SA', 'CC BY-SA 4.0'), (r'CC[- ]BY[- ]3\.0', 'CC BY 3.0'),
            (r'CC[- ]BY[- ]4\.0', 'CC BY 4.0'), (r'CC0|public domain|公共领域|公有领域', 'CC0 / 公有领域'),
            (r'arXiv', 'arXiv 非独占许可（只附摘录）'), (r'author manuscript', 'PMC 作者稿（只附摘录）'),
            (r'all rights reserved', '版权所有（只附摘录）')]


def licence_family(text):
    for pattern, name in FAMILIES:
        if text and re.search(pattern, text, re.I):
            return name
    return '未写明'


def paper_table_md(papers):
    groups = collections.OrderedDict()
    for p in sorted(papers, key=lambda p: (p['treatment'] != 'full_text', p['source'] or '', p['id'])):
        g = groups.setdefault(p['source'] or p['paper'], dict(p, ids=[]))
        g['ids'].append(p['id'])
    lines = ['# 论文许可处理表', '',
             '依赖论文的题目，按论文分组。「全文」= 论文全文随包附带（许可明确允许再分发）；'
             '「摘录」= 不附全文，题目文件夹里放 `source/EXCERPT.md`（逐字摘录 + 位置 + DOI）。'
             '许可依据来自仓库的许可审计（docs/data/license-audit.json，出版方页面原话见 docs/data/license-statements.json）'
             '与论文副本自身的 `<license>` 声明；不明确的一律按不允许处理。', '',
             '| 论文 | 许可 | 依据 | 处理 | 题号 |', '|---|---|---|---|---|']
    for g in groups.values():
        lines.append('| %s | %s | %s | %s | %s |' % (md(g['paper']).replace('|', '/'), md(g['license_label']).replace('|', '/'),
                                                    md(g['basis']).replace('|', '/'),
                                                    TREATMENT[g['treatment']],
                                                    '、'.join(g['ids'])))
    return NL.join(lines) + NL, list(groups.values())


def readme(stats, papers, picked, n_strata, licence_counts):
    full = sum(1 for p in papers if p['treatment'] == 'full_text')
    exc = sum(1 for p in papers if p['treatment'] == 'excerpt')
    yaml = ['---',
            '# 私有数据集：内部审核用，非公开发布（private: true）。请勿公开、转载或用于模型训练。',
            'pretty_name: GeoBench 题目审核包 2026-11（内部审核用，非公开发布）',
            '# 许可汇总：结构数据 RCSB PDB / wwPDB（CC0 1.0）、Crystallography Open Database（CC0 / 公有领域）、',
            '#   QM7-X、SAMPL9、Landscape17（CC BY 4.0）、OE62（CC BY-SA 4.0）；论文全文只附 CC BY 3.0 / 4.0 开放获取文章，',
            '#   其余论文只附逐字摘录（标明位置与 DOI），版权归原出版方；题目文字、答案与代码的许可尚未确定。',
            'license: other',
            'license_name: mixed-internal-review',
            # HuggingFace rejects a non-https license_link (the 2026-11-17 upload failed on a relative path);
            # the per-paper licence table is listed in the README body instead.
            'language:',
            '- zh',
            '- en',
            'tags:',
            '- private',
            '- internal-review',
            '- not-for-training',
            'viewer: false',
            '---', '']
    body = '''# GeoBench 题目审核包（2026-11）

> **内部审核用，非公开发布。** 这是题库的**质量核查副本**：答案、干扰项分析、检查器的计算过程都公开放在里面，
> 方便审核；它**不是**发给被测模型的版本。请不要转发、公开或用于训练任何模型。

## 1. 包里有什么

共 **{n} 道题**，每题一个文件夹（文件夹名就是题号），另有：

| 文件 / 目录 | 作用 |
|---|---|
| `README.md` | 本说明 |
| `审核总表.xlsx` | 一行一道题，填审核结论；「建议优先审」页是分层抽样的 {k} 道 |
| `论文许可处理表.md` | 依赖论文的题目用了哪篇论文、许可是什么、全文附没附 |
| `出题常见错误一览.md` | 出题过程中发现过的错误类型（见第 6 节） |
| `index.json` | 题号、题型族、领域、能力的总目录（机器读） |
| `_toolkit/` | 重算答案用的独立检查器代码和它要核对哈希的附件原件；每道题的 `recompute.py` 都从这里 import |
| `PACKAGE_MANIFEST.json` | 本包的生成记录：来源、题数、论文处理明细 |

题号规则：首字母是领域（B 生物、C 化学、M 材料、Q 物理），第三个字母是能力（P 感知、I 推断、D 设计）。

## 2. 每题文件夹里的文件，以及为什么要有它

判断一道题好不好，标准不是"有没有附证据"，而是**别人能不能照着重做出这道题**：读 `info.json`，
按 `instruction.md` 操作，运行 `recompute.py`，应当得到与 `QA.json` 一样的答案。每个文件都是为这件事服务的。

| 文件 | 内容 | 为什么要有它 |
|---|---|---|
| `QA.json` | 题面、选项、附件清单、正确答案 | 审核的对象本身 |
| `info.json` | 元数据：题型族、领域、能力、数据来源类型、原文位置（`locator`）、每个选项为什么对或错（`evidence.option_audit`）、文件清单 | 一处看清这道题从哪来、怎么判对错 |
| `source/instruction.md` | 从 `source/` 里的文件一步步得到这道题的说明 | 让审核者能复核出题过程，而不是只看结果 |
| `source/data/` | 题目发给考生的附件原样（结构坐标、候选描述、证据条目等） | 题目实际给了什么信息，以此判断题面是否可解 |
| `source/SOURCE.txt` | 引文、数据库链接、许可、附件哈希 | 回到原始数据库或论文核对 |
| `source/recompute.py` | 用独立检查器重算答案（与出题代码分开写的另一套实现） | 答案不是凭空写的，可以机械复算 |
| `source/recompute.out.txt` | 打包前在本机运行 `recompute.py` 的输出 | 不运行也能看到复算结果 |
| 论文全文（`.xml` / `.pdf`） | 只在许可允许再分发时附带 | 直接在原文里核对每条事实 |
| `source/EXCERPT.md` | 许可不允许再分发时代替全文：题目用到的原文句子逐字摘录、页码或小节/表号、DOI | 证明题目内容能在原文里找到 |
| `source/SOURCE_CHECK.txt`、`source/论文核对.html` | 每条事实回原文定位的结果（只在附全文的题里保留） | 快速定位原文出处 |

## 3. 数据来源

- **{struct} 道**来自结构数据库或公开数据集（RCSB PDB、COD、QM7-X、SAMPL9 等），附件坐标取自数据库，许可都允许再分发；
  `info.json` 的 `data_origin.kind` 写明坐标是原样照抄、换格式、对称展开还是约简。
- **{np} 道**依赖论文（`data_origin.kind` 为 `evidence_from_paper_no_coordinates` 或 `measured_values_from_paper_no_coordinates`）：
  其中 {full} 道附论文全文（CC BY 开放获取），{exc} 道因许可不允许再分发只附 `EXCERPT.md`。逐篇见 `论文许可处理表.md`。
- 题干、选项与证据条目的英文措辞由本项目撰写（有 AI 助手参与），尚未经人工审核，这正是本次审核要看的。

## 4. 怎么审

每道题看四件事：

1. **题面是否清楚、无歧义**：只凭题面和 `source/data/` 的附件，能否确定唯一的正确答案？单位、约定、阈值是否写清？
2. **答案是否正确**：对照 `info.json` 的 `evidence.option_audit` 与 `recompute.out.txt`；必要时运行 `recompute.py`（见第 5 节）。
3. **干扰项是否合理**：每个错误选项是否确实错、且错得有道理（`option_audit` 写了每项的设计理由），有没有一眼可排除或也说得通的选项。
4. **证据能否在原文或数据库中找到**：
   - 数据库题：按 `SOURCE.txt` 的链接打开 PDB / COD 等条目，核对附件坐标与条目一致；
   - 文献题：附全文的，打开全文按 `info.json` 的 `locator` 位置核对；只附摘录的，看 `EXCERPT.md`，必要时经 DOI 打开原文。

## 5. 运行 recompute.py

需要 Python 3.9 以上和 numpy（`pip install numpy`）。在包的根目录下：

```
cd BNI044/source
python recompute.py
```

退出码 0、最后一行写"独立检查器通过"即为复算通过；输出应与同目录的 `recompute.out.txt` 一致。
`recompute.py` 只读本包里的文件（题目文件夹和 `_toolkit/`），不联网。

## 6. 出题常见错误一览

见 `出题常见错误一览.md`。

## 7. 怎么记结论

在 `审核总表.xlsx` 里：

- 「审核结论」列用下拉框选 **通过 / 需修改 / 不通过**；
- 「备注」写理由，需修改或不通过时请写清哪里有问题、应改成什么；
- 时间有限时先审「建议优先审」页（按 题型族 × 领域 × 能力 分层抽样，共 {k} 道、{s} 层，每层至少 1 道，随机种子 {seed}，可复现），结论直接填在那一页。

用另一个大模型交叉审核时，可以把单个题目文件夹（`QA.json`、`info.json`、`source/`）整体交给它，
请它按第 4 节的四点逐项判断，并要求它对第 4 点引用原文位置。

## 8. 已知情况

- 本包所有题目的人工审核状态均为待审（`info.json` 的 `review` 字段）；独立检查器只保证指定的量算得对，不保证领域正确性与难度。
- 许可分布：{licences}。
'''.format(n=stats['questions'], k=len(picked), s=n_strata, seed=SEED, struct=stats['questions'] - len(papers),
           np=len(papers), full=full, exc=exc,
           licences='；'.join('%s %d 道' % (k, v) for k, v in licence_counts.most_common()))
    return NL.join(yaml) + body


def upload_md(out, stats, has_errors=False):
    name = out.name
    return '''# 上传审核包到 Hugging Face（私有数据集）

本文件不在上传包里。下面每一步都由你自己执行；脚本没有登录、没有建仓库、没有上传。

- 本地包：`{path}`
- 题数 {n}；文件 {files} 个；总大小 {size}
- 仓库名暂用中性名称 `geobench-review-2026-11`，可以改；下文以 `<你的用户名>/geobench-review-2026-11` 表示。

## 1. 登录（令牌只由你自己输入）

在 https://huggingface.co/settings/tokens 建一个 **write** 权限的令牌，然后：

```bash
huggingface-cli login
```

按提示粘贴令牌。不要把令牌写进任何文件或命令行参数。

## 2. 建私有数据集仓库

```bash
huggingface-cli repo create geobench-review-2026-11 --repo-type dataset --private
```

（也可以在网页 https://huggingface.co/new-dataset 新建，Visibility 选 **Private**。）

## 3. 上传

{errors}

```bash
huggingface-cli upload <你的用户名>/geobench-review-2026-11 "{path}" . --repo-type dataset --private --commit-message "审核包 2026-11"
```

或用 Python：

```python
from huggingface_hub import HfApi
api = HfApi()
api.create_repo("<你的用户名>/geobench-review-2026-11", repo_type="dataset", private=True, exist_ok=True)
api.upload_folder(folder_path=r"{path}", repo_id="<你的用户名>/geobench-review-2026-11",
                  repo_type="dataset", commit_message="审核包 2026-11")
```

文件数较多（{files} 个）。若一次提交超时或中断，改用可续传的：

```bash
huggingface-cli upload-large-folder <你的用户名>/geobench-review-2026-11 "{path}" --repo-type dataset --private
```

## 4. 只邀请导师

私有仓库默认只有你自己能看。个人账号的私有仓库不能单独加协作者，做法二选一：

1. 建一个 Hugging Face 组织（Organization），只邀请导师加入（角色 read），把仓库建在组织下（上面命令里的用户名换成组织名）；
2. 或在仓库 Settings 里开 **gated access**（手动批准），只批准导师的申请。

上传后用未登录的浏览器打开仓库地址，确认看不到内容（404 或要求登录）。

## 5. 数据集卡片

包根目录的 `README.md` 开头已有卡片的 YAML 头：标注私有、`not-for-training`，许可写 `other` 并汇总了各来源许可，
关闭了数据集预览（`viewer: false`）。
'''.format(path=str(out).replace('/', '\\'), n=stats['questions'], files=stats['files'], size=human(stats['bytes']),
           errors=('`%s` 已在包的根目录里。' % ERRORS if has_errors else
                   '上传前把 `%s`（另一个会话产出）复制进包的根目录，README 第 6 节链接到它。' % ERRORS))


def human(n):
    for unit in ('B', 'KB', 'MB', 'GB'):
        if n < 1024 or unit == 'GB':
            return '%.1f %s' % (n, unit) if unit != 'B' else '%d B' % n
        n /= 1024.0


def tree_stats(out):
    files = [p for p in out.rglob('*') if p.is_file()]
    return dict(files=len(files), bytes=sum(p.stat().st_size for p in files))


# ----------------------------------------------------------------------------------------------- main

def question_ids(qa_root):
    """The questions index.json lists. Folders of retired questions can linger in the tree (the exporter leaves
    them for a person to decide), so a folder that is not in the index is never packaged."""
    index = qa_root / 'index.json'
    if index.exists():
        ids = sorted(q['folder'] for q in read_json(index)['questions'])
        missing = [i for i in ids if not (qa_root / i / 'info.json').exists()]
        if missing:
            raise SystemExit('index.json 列出但文件夹缺失：%s' % ', '.join(missing[:20]))
        return ids
    return sorted(p.name for p in qa_root.iterdir()
                  if p.is_dir() and p.name != TOOLKIT and (p / 'info.json').exists())


def build(qa_root, out, papers_root=None, force=False, catalog=None, audit=None, tree='repo', today=None,
          upload_notes=True, sample=SAMPLE, seed=SEED, extras=()):
    qa_root, out = Path(qa_root), Path(out)
    if out.exists():
        if not force:
            raise SystemExit('输出目录已存在：%s（加 --force 重建）' % out)
        if not (out / MARKER).exists():
            raise SystemExit('输出目录存在但不是本脚本生成的（没有 %s），不删：%s' % (MARKER, out))
        shutil.rmtree(out)
    catalog = catalog if catalog is not None else read_json(ROOT / 'docs/data/catalog.json')
    audit = audit if audit is not None else read_json(ROOT / 'docs/data/license-audit.json')
    if tree == 'repo':
        from subdomain_map import Tree, TAXONOMY
        tree = Tree(read_json(ROOT / TAXONOMY))
    ids = question_ids(qa_root)
    out.mkdir(parents=True)
    for qid in ids:
        shutil.copytree(qa_root / qid, out / qid)
    if (qa_root / TOOLKIT).exists():
        shutil.copytree(qa_root / TOOLKIT, out / TOOLKIT)
    for extra in extras:                                  # top-level documents made elsewhere, copied as they are
        shutil.copy2(extra, out / Path(extra).name)
    if (qa_root / 'index.json').exists():
        shutil.copy2(qa_root / 'index.json', out / 'index.json')

    licences = Licences(audit, catalog)
    papers = []
    for qid in ids:
        info = read_json(out / qid / 'info.json')
        rec = handle_papers(qid, out / qid, info, licences, papers_root)
        if rec:
            papers.append(rec)
    leftovers = [str(p.relative_to(out)) for p in out.rglob('*') if p.is_file() and p.suffix.lower() in PAPER_SUFFIX
                 and p.parent.name == 'source' and not any(r['id'] == p.parent.parent.name and r['treatment'] == 'full_text'
                                                            for r in papers)]

    rows = rows_for(out, ids, catalog, tree)
    picked, n_strata = stratified(rows, sample, seed)
    table, groups = paper_table_md(papers)
    write_text(out / '论文许可处理表.md', table)
    write_sheet(out / '审核总表.xlsx', rows, picked, n_strata, papers)
    lic = collections.Counter(licence_family((read_json(out / qid / 'info.json').get('originality') or {}).get('license'))
                              for qid in ids)
    stats = dict(questions=len(ids))
    write_text(out / 'README.md', readme(stats, papers, picked, n_strata, lic))
    manifest = dict(kind='geobench_review_package', generated=today or datetime.date.today().isoformat(),
                    generated_by='tools/build_review_package.py', input=str(qa_root), questions=len(ids),
                    sample=dict(size=len(picked), strata=n_strata, seed=seed, ids=sorted(picked)),
                    papers=papers, paper_groups=[dict(source=g['source'], paper=g['paper'], license=g['license'],
                                                      treatment=g['treatment'], ids=g['ids']) for g in groups],
                    leftover_paper_files=leftovers,
                    extras=[Path(e).name for e in extras],
                    note='质量核查副本，不是发给被测模型的版本；内部审核用，非公开发布。')
    write_json(out / MARKER, manifest)
    stats.update(tree_stats(out))
    manifest['files'], manifest['bytes'] = stats['files'], stats['bytes']
    write_json(out / MARKER, manifest)
    if upload_notes:
        write_text(out.parent / 'UPLOAD.md', upload_md(out, stats, (out / ERRORS).exists()))
    return manifest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split(NL)[0])
    ap.add_argument('--qa', required=True, help='question-folder tree written by tools/export_qa_folders.py (read only)')
    ap.add_argument('--out', required=True, help='package directory to create')
    ap.add_argument('--papers-root', help='checkout whose inputs/ holds paper copies missing from the folders')
    ap.add_argument('--force', action='store_true', help='rebuild an existing package made by this script')
    ap.add_argument('--sample', type=int, default=SAMPLE)
    ap.add_argument('--seed', type=int, default=SEED)
    ap.add_argument('--extra', action='append', default=[], help='a top-level file to copy into the package, e.g. %s' % ERRORS)
    args = ap.parse_args(argv)
    m = build(args.qa, args.out, papers_root=args.papers_root, force=args.force, sample=args.sample, seed=args.seed,
              extras=args.extra)
    treat = collections.Counter(p['treatment'] for p in m['papers'])
    print('questions %d; files %d; %s; papers %s; sample %d in %d strata; leftover paper files %d'
          % (m['questions'], m['files'], human(m['bytes']), dict(treat), m['sample']['size'], m['sample']['strata'],
             len(m['leftover_paper_files'])))
    for p in m['papers']:
        if p['treatment'] == 'excerpt':
            e = p['excerpt']
            print('  excerpt %s: %d/%d facts located%s' % (p['id'], e['located'], e['facts'],
                                                          (' — unlocated ' + ','.join(e['unlocated'])) if e['unlocated'] else ''))


if __name__ == '__main__':
    main()
