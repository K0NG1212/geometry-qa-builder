"""Independent check of the structures in templates/structures.json -- the gate for the structure line.

A weak model (or anyone) downloads structures, registers them and writes the source records. Everything it writes
about itself can be wrong together: an id typed wrongly, a file replaced and its record updated to match. So this
tool does not trust the records. It asks three questions of every structure it did not find in the baseline:

  真实存在  the file is what the id says it is (header names the id, method is experimental, resolution and cell
            agree with the record); with --online it re-downloads the entry from RCSB / COD itself and compares
  符合需求  the readers accept it, it has a licence and a source link, it is assigned to a leaf of the subdomain
            tree (so it lands in a reporting cell), it is not a duplicate of another entry
  能用      --stage probed: the capacity probe produced at least one accepted question for it;
            --stage used: it also appears in the manifest and in at least one active catalog question

    python tools/check_structures.py                          # offline, new = not in git HEAD's registry
    python tools/check_structures.py --online                 # also re-download the new ones from RCSB / COD
    python tools/check_structures.py --stage used --json report.json
    python tools/check_structures.py --online-all --ids 3C02,1AON,9011580   # spot-check old entries

Entries already in the baseline keep their old standing: what cannot be verified for them (no source record, no
header) is INFO, not FAIL, so the 27 older entries that were never recorded do not drown a real problem. A new entry
gets no such allowance. Exit status 1 if any FAIL.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
import review_system as rs  # noqa: E402
import subdomain_map  # noqa: E402
from batch_plan import canonical_source, normalise_structure  # noqa: E402
from validate_a1 import check_crystal, check_structure  # noqa: E402

REGISTRY = 'templates/structures.json'
SECTIONS = (('structures', 'pdb'), ('crystals', 'cod'), ('assemblies', 'pdb'))
STAGES = ('registered', 'probed', 'used')
RCSB_FILE = 'https://files.rcsb.org/download/%s.pdb'
RCSB_API = 'https://data.rcsb.org/rest/v1/core/entry/%s'
COD_FILE = 'https://www.crystallography.net/cod/%s.cif'
COD_FILE_PLAIN = 'http://www.crystallography.net/cod/%s.cif'      # the https endpoint drops connections now and then
RESOLUTION_TOL = 0.05          # angstrom: the file and the archive's API round differently


class Finding(OrderedDict):
    def __init__(self, level, code, section, key, message):
        super().__init__(level=level, code=code, section=section, id=key, message=message)


def sev(new, strict='FAIL', lenient='INFO'):
    return strict if new else lenient


# ---------------------------------------------------------------- reading the registry and its records

def read(rel):
    return json.loads((ROOT / rel).read_text(encoding='utf-8'), object_pairs_hook=OrderedDict)


def baseline_registry(ref):
    """The registry to compare against: a file path, or a git ref (default HEAD)."""
    if Path(ref).is_file():
        return json.loads(Path(ref).read_text(encoding='utf-8'))
    done = subprocess.run(['git', '-c', 'safe.directory=%s' % ROOT, '-C', str(ROOT), 'show', '%s:%s' % (ref, REGISTRY)],
                          capture_output=True)
    if done.returncode:
        raise SystemExit('读不到基线 %s:%s（%s）；用 --baseline 给一个注册表文件' %
                         (ref, REGISTRY, done.stderr.decode('utf-8', 'replace').strip()[:120]))
    return json.loads(done.stdout.decode('utf-8'))


def entries(registry):
    """(section, key, item): key is the PDB or COD id, upper case."""
    for section, field in SECTIONS:
        for item in registry.get(section, []):
            yield section, str(item[field]).upper(), item


def load_records():
    """{asset file name: [(record path, entry)]} from every sources*.json that lists files."""
    found = {}
    for path in sorted((ROOT / 'docs/assets').rglob('*.json')):
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and isinstance(data.get('files'), dict):
            for name, entry in data['files'].items():
                if isinstance(entry, dict):
                    found.setdefault(name, []).append((path.relative_to(ROOT).as_posix(), entry))
    return found


def record_for(records, item, key, actual_sha):
    """The record entry for an asset: the one naming the same id, preferring the one whose hash matches the file."""
    name = item['asset'].rsplit('/', 1)[-1]
    mine = [(p, e) for p, e in records.get(name, []) if str(e.get('id') or e.get('pdb') or '').upper() == key]
    for p, e in mine:
        if actual_sha in (e.get('asset_sha256'), e.get('sha256')):
            return p, e
    return mine[0] if mine else (None, None)


# ---------------------------------------------------------------- header checks (pure functions of the file text)

def method_class(text):
    t = (text or '').upper()
    if 'THEORETICAL' in t or t.strip() in ('MODEL', 'PREDICTED'):
        return 'theoretical'
    if 'ELECTRON' in t or t.strip() == 'EM':
        return 'em'
    if 'X-RAY' in t or 'XRAY' in t:
        return 'xray'
    if 'NMR' in t:
        return 'nmr'
    if 'NEUTRON' in t:
        return 'neutron'
    return t.strip().lower() or 'unknown'


def pdb_header(text):
    """(id, EXPDTA, resolution) from a PDB file's header; each is None when the file does not carry it."""
    ident = method = resolution = None
    for line in text.splitlines():
        if line.startswith('HEADER') and ident is None:
            ident = line[62:66].strip().upper() or None
        elif line.startswith('EXPDTA') and method is None:
            method = line[6:].strip().rstrip(';')
        elif line.startswith('REMARK   2 RESOLUTION.') and resolution is None:
            m = re.search(r'([0-9.]+)\s+ANGSTROMS', line)
            resolution = float(m.group(1)) if m else None
        elif line.startswith('ATOM  '):
            break
    return ident, method, resolution


def check_pdb_text(text, key, record, new, section='structures'):
    out, (ident, method, resolution) = [], pdb_header(text)
    if ident is None:
        out.append(Finding(sev(new), 'no_header', section, key, '文件没有 HEADER 行，认不出它是哪个条目'))
    elif ident != key:
        out.append(Finding('FAIL', 'id_in_file', section, key, 'HEADER 写的是 %s，登记的是 %s' % (ident, key)))
    if method is None:
        out.append(Finding(sev(new), 'no_method', section, key, '文件没有 EXPDTA 行，看不出是不是实验结构'))
    elif method_class(method) == 'theoretical':
        out.append(Finding('FAIL', 'not_experimental', section, key, 'EXPDTA 是 %s：本库只收实测结构' % method))
    if record:
        if method and record.get('method') and method_class(method) != method_class(record['method']):
            out.append(Finding('FAIL', 'method', section, key, '文件 EXPDTA %s，记录写的是 %s' % (method, record['method'])))
        if resolution is not None and record.get('resolution_A') is not None \
                and abs(resolution - float(record['resolution_A'])) > RESOLUTION_TOL:
            out.append(Finding('FAIL', 'resolution', section, key, '文件分辨率 %.2f Å，记录写的是 %s Å' % (resolution, record['resolution_A'])))
    return out


def cif_fields(text):
    def first(pattern):
        m = re.search(pattern, text, re.M)
        return m
    formula = first(r"^_chemical_formula_sum\s+(?:'([^']*)'|\"([^\"]*)\"|(\S+))")
    cell = {}
    for axis in 'abc':
        m = first(r'^_cell_length_%s\s+([0-9.]+)' % axis)
        cell[axis] = float(m.group(1)) if m else None
    data = first(r'^data_(\S+)')
    return dict(data=data.group(1) if data else None,
                formula=' '.join(next(g for g in formula.groups() if g).split()) if formula else None, cell=cell)


def check_cod_text(text, key, record, new, section='crystals'):
    out, f = [], cif_fields(text)
    if f['data'] != key:
        out.append(Finding('FAIL', 'id_in_file', section, key, 'CIF 的 data_ 块是 %s，登记的是 %s' % (f['data'], key)))
    if record:
        if record.get('formula') and f['formula'] and ' '.join(record['formula'].split()) != f['formula']:
            out.append(Finding('FAIL', 'formula', section, key, '文件化学式 %s，记录写的是 %s' % (f['formula'], record['formula'])))
        for axis in 'abc':
            try:
                want = float(record[axis])
            except (KeyError, TypeError, ValueError):
                continue
            if f['cell'][axis] is not None and abs(f['cell'][axis] - want) > 1e-3:
                out.append(Finding('FAIL', 'cell', section, key, '文件晶胞 %s = %s，记录写的是 %s' % (axis, f['cell'][axis], want)))
    return out


def url_names_id(url, key):
    return bool(re.search(r'(?<![0-9A-Za-z])%s(?![0-9A-Za-z])' % re.escape(key), url or '', re.I))


# ---------------------------------------------------------------- whole-registry checks

def find_duplicates(registry):
    out, seen, by_sha = [], {}, {}
    for section, key, item in entries(registry):
        ident = (section, item['asset'])
        if ident in seen:
            out.append(Finding('FAIL', 'duplicate', section, key, '资产 %s 在注册表里登记了两次' % item['asset']))
        seen[ident] = key
        path = ROOT / 'docs' / item['asset']
        if section != 'assemblies' and path.is_file():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest in by_sha and by_sha[digest] != key:
                out.append(Finding('FAIL', 'duplicate', section, key, '与 %s 是逐字节相同的文件' % by_sha[digest]))
            by_sha.setdefault(digest, key)
    return out


def points_in_xyz(text):
    """Coordinate rows of an assembly asset: 'C x y z', 'CP D.01 x y z' or 'scaffold AA.0001 x y z'.

    The first line is free text; a row is any later line of two to four tokens whose last three are decimals.
    """
    count = 0
    for line in text.splitlines()[1:]:
        tokens = line.split()
        if 4 <= len(tokens) <= 5 and all(re.fullmatch(r'-?\d+\.\d+', x) for x in tokens[-3:]):
            count += 1
    return count


def check_entry(section, key, item, new, records, tree):
    """Offline findings for one registry entry."""
    out = []
    path = ROOT / 'docs' / item['asset']
    if not path.is_file():
        return [Finding('FAIL', 'asset_missing', section, key, '资产文件不存在：%s' % item['asset'])]
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    rec_path, record = record_for(records, item, key, digest)
    if 'CC0' not in (item.get('license') or ''):
        out.append(Finding(sev(new), 'license', section, key, '登记的许可里没有 CC0：%r' % item.get('license')))
    if not url_names_id(item.get('source'), key) and not (record and url_names_id(record.get('url') or record.get('source'), key)):
        out.append(Finding('FAIL', 'source_url', section, key, '来源链接 %r 里找不到 %s' % (item.get('source'), key)))
    if record is None:
        out.append(Finding(sev(new), 'record_missing', section, key, '没有来源记录（下载日期、网址、哈希）'))
    else:
        expected = record.get('asset_sha256') or record.get('sha256')
        if expected and expected != digest:
            out.append(Finding('FAIL', 'hash', section, key, '文件哈希与来源记录 %s 不符' % rec_path))
        if not (record.get('url') or record.get('source')):
            out.append(Finding(sev(new), 'record_no_url', section, key, '来源记录里没有下载网址'))
    text = data.decode('utf-8', 'replace')
    derived = section == 'crystals' and not item['asset'].endswith('.cif')
    if derived:
        out.append(Finding(sev(new), 'derived_asset', section, key,
                           '资产 %s 不是 COD 的原始 CIF，没法直接与 COD 核对（新结构要登记原始 CIF）' % item['asset']))
    elif section == 'structures':
        out += check_pdb_text(text, key, record, new, section)
    elif section == 'crystals':
        out += check_cod_text(text, key, record, new, section)
    elif record and record.get('points') is not None and points_in_xyz(text) != record['points']:
        out.append(Finding('FAIL', 'points', section, key, '文件里有 %d 个坐标点，记录写的是 %s' % (points_in_xyz(text), record['points'])))
    try:
        if derived:
            pass
        elif section == 'crystals':
            check_crystal(item['asset'])
        elif section == 'structures':
            check_structure(item['asset'], item['chain'], item.get('kind', 'protein'))
    except Exception as exc:        # a reader refusing the file is exactly what this is looking for
        out.append(Finding('FAIL', 'reader', section, key, '%s: %s' % (type(exc).__name__, str(exc)[:120])))
    table = tree.cod if section == 'crystals' else tree.pdb
    if key not in table:
        out.append(Finding(sev(new), 'unassigned', section, key, '子领域树里没有它的归属，进不了任何报告格子'))
    return out


# ---------------------------------------------------------------- online: ask the archive itself

def fetch(url, tries=3, timeout=90):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            if attempt == tries - 1:
                raise
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
            if attempt == tries - 1:
                raise
        time.sleep(3)


def check_online(section, key, item, new, records):
    """Re-download the entry from the archive and compare it with what is registered."""
    out = []
    path = ROOT / 'docs' / item['asset']
    digest = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    _, record = record_for(records, item, key, digest)
    try:
        if section == 'crystals':
            try:
                blob = fetch(COD_FILE % key, tries=2)
            except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
                blob = fetch(COD_FILE_PLAIN % key)
            if blob is None:
                return [Finding('FAIL', 'online_missing', section, key, 'COD 上没有 %s' % key)]
            if hashlib.sha256(blob).hexdigest() != digest:
                f_new, f_old = cif_fields(blob.decode('utf-8', 'replace')), cif_fields(path.read_text(encoding='utf-8', errors='replace'))
                same = f_new['formula'] == f_old['formula'] and f_new['cell'] == f_old['cell']
                out.append(Finding(sev(new, 'FAIL', 'WARN') if not same else 'WARN', 'online_hash', section, key,
                                   'COD 现在给的文件与登记的不是同一字节（化学式与晶胞%s）' % ('相同，只是文件有更新' if same else '也不同')))
            return out
        if section == 'structures':
            blob = fetch(RCSB_FILE % key)
            if blob is None:
                out.append(Finding('FAIL', 'online_missing', section, key, 'RCSB 上没有 %s（已撤销？）' % key))
            elif hashlib.sha256(blob).hexdigest() != digest:
                out.append(Finding(sev(new, 'FAIL', 'WARN'), 'online_hash', section, key, 'RCSB 现在给的文件与登记的不是同一字节'))
        else:
            url = (record or {}).get('source') or RCSB_FILE % key
            blob = fetch(url)
            want = (record or {}).get('sha256')
            if blob is None:
                out.append(Finding('FAIL', 'online_missing', section, key, '%s 取不到' % url))
            elif want and hashlib.sha256(blob).hexdigest() != want and \
                    hashlib.sha256(blob).hexdigest() != (record or {}).get('decompressed_sha256'):
                out.append(Finding(sev(new, 'FAIL', 'WARN'), 'online_hash', section, key, '重新下载的 %s 与来源记录的哈希不符' % url))
        meta = fetch(RCSB_API % key)
        if meta is None:
            out.append(Finding('FAIL', 'online_missing', section, key, 'RCSB 条目接口查不到 %s' % key))
            return out
        info = json.loads(meta.decode('utf-8'))
        method = (info.get('exptl') or [{}])[0].get('method', '')
        if method_class(method) == 'theoretical':
            out.append(Finding('FAIL', 'not_experimental', section, key, 'RCSB 登记的方法是 %s' % method))
        if record and record.get('method') and method and method_class(method) != method_class(record['method']):
            out.append(Finding('FAIL', 'online_meta', section, key, 'RCSB 方法 %s，记录写的是 %s' % (method, record['method'])))
        res = ((info.get('rcsb_entry_info') or {}).get('resolution_combined') or [None])[0]
        if res is not None and record and record.get('resolution_A') is not None \
                and abs(res - float(record['resolution_A'])) > RESOLUTION_TOL:
            out.append(Finding('FAIL', 'online_meta', section, key, 'RCSB 分辨率 %.2f Å，记录写的是 %s Å' % (res, record['resolution_A'])))
    except (urllib.error.URLError, ConnectionError, TimeoutError, OSError, ValueError) as exc:
        out.append(Finding('WARN', 'online_error', section, key, '联网核对失败：%s' % str(exc)[:100]))
    time.sleep(0.2)
    return out


# ---------------------------------------------------------------- can it be used

def usage():
    """{key: dict(accepted, manifest, questions)} for the structure keys the caps count."""
    use = {}
    def slot(k):
        return use.setdefault(k, dict(accepted=0, manifest=0, questions=0))
    for row in read('docs/data/enumeration-capacity.json')['rows']:
        slot(normalise_structure(row['structure']).upper())['accepted'] += row.get('accepted', 0)
    manifest = {i['id']: i for i in read('templates/family-manifest.json')['items']}
    for item in manifest.values():
        slot(str(canonical_source(item)).upper())['manifest'] += 1
    for q in read('docs/data/catalog.json')['questions']:
        if q.get('lifecycle') != 'active':
            continue
        spec = manifest.get(rs.review_form(q)['instance'])
        if spec:
            slot(str(canonical_source(spec, q)).upper())['questions'] += 1
    return use


def check_stage(section, key, new, stage, use):
    if stage == 'registered':
        return []
    u = use.get(key)
    if u is None:
        return [Finding(sev(new), 'not_probed', section, key, '容量探针里没有它（要重跑 tools/enumerate_instances.py）')]
    if u['accepted'] == 0:
        return [Finding(sev(new), 'unproductive', section, key, '容量探针里一道都出不了')]
    if stage == 'used' and (u['manifest'] == 0 or u['questions'] == 0):
        return [Finding(sev(new), 'unused', section, key, '探针能出题，但清单里 %d 条、已入库的题 %d 道' % (u['manifest'], u['questions']))]
    return []


# ---------------------------------------------------------------- driver

def run(baseline='HEAD', stage='registered', online=False, online_all=False, ids=None, registry=None, base=None,
        records=None, tree=None):
    registry = registry or read(REGISTRY)
    base = base if base is not None else baseline_registry(baseline)
    old = {(s, str(i['asset'])) for s, _, i in entries(base)}
    ids = {x.upper() for x in ids} if ids else None
    tree = tree or subdomain_map.Tree(subdomain_map.read(subdomain_map.TAXONOMY))
    records = records if records is not None else load_records()
    use = usage() if stage != 'registered' else {}
    findings, checked, report = find_duplicates(registry), Counter(), []
    seen_online = set()
    for section, key, item in entries(registry):
        new = (section, str(item['asset'])) not in old
        if ids and key not in ids:
            continue
        checked['new' if new else 'old'] += 1
        mine = check_entry(section, key, item, new, records, tree)
        mine += check_stage(section, key, new, stage, use)
        if (online and new or online_all) and (section, key) not in seen_online and (ROOT / 'docs' / item['asset']).is_file():
            seen_online.add((section, key))
            mine += check_online(section, key, item, new, records)
        findings += mine
        if new:
            leaf = (tree.cod if section == 'crystals' else tree.pdb).get(key)
            report.append(OrderedDict(section=section, id=key, asset=item['asset'], leaf=leaf,
                                      domain=tree.leaf[leaf]['domain'] if leaf in tree.leaf else None,
                                      **use.get(key, {}), problems=[f['code'] for f in mine if f['level'] == 'FAIL']))
    return findings, checked, report


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--baseline', default='HEAD', help='git 引用或注册表文件；不在基线里的就是「新」结构（默认 HEAD）')
    parser.add_argument('--stage', choices=STAGES, default='registered',
                        help='registered 只验登记；probed 还要容量探针出得了题；used 还要已入库的题')
    parser.add_argument('--online', action='store_true', help='新结构自己去 RCSB / COD 重新下载核对')
    parser.add_argument('--online-all', action='store_true', help='连旧结构也联网核对（慢，配合 --ids）')
    parser.add_argument('--ids', help='只查这些 id（逗号分隔）')
    parser.add_argument('--json', help='把结果写成 JSON')
    args = parser.parse_args()
    findings, checked, report = run(args.baseline, args.stage, args.online, args.online_all,
                                    args.ids.split(',') if args.ids else None)
    counts = Counter(f['level'] for f in findings)
    print('检查 %d 条登记（新 %d，旧 %d），阶段 %s%s' % (checked['new'] + checked['old'], checked['new'], checked['old'], args.stage,
                                                       '，联网' if args.online or args.online_all else ''))
    for level in ('FAIL', 'WARN'):
        for f in (x for x in findings if x['level'] == level):
            print('%-4s %-14s %-10s %-9s %s' % (level, f['code'], f['section'], f['id'], f['message']))
    info = Counter(f['code'] for f in findings if f['level'] == 'INFO')
    if info:
        print('INFO（旧结构上无法核对的，不算失败）：' + '，'.join('%s %d' % kv for kv in sorted(info.items())))
    if report:
        print('\n新结构 %d 个，归到：%s' % (len(report), '，'.join('%s %d' % kv for kv in sorted(Counter(r['domain'] for r in report).items(), key=lambda x: str(x[0])))))
    print('\n%s：FAIL %d，WARN %d，INFO %d' % ('不通过' if counts['FAIL'] else '通过', counts['FAIL'], counts['WARN'], counts['INFO']))
    if args.json:
        Path(args.json).write_bytes((json.dumps(OrderedDict(
            baseline=args.baseline, stage=args.stage, online=bool(args.online or args.online_all), checked=dict(checked),
            counts=dict(counts), new=report, findings=findings), ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    sys.exit(1 if counts['FAIL'] else 0)


if __name__ == '__main__':
    main()
