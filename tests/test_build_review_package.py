"""Review package: licence routing of paper full texts and the excerpts that replace them (synthetic folders)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import build_review_package as pkg  # noqa: E402

CC_BY = ('<license xlink:href="https://creativecommons.org/licenses/by/4.0/"><license-p>This article is licensed '
         'under a Creative Commons Attribution 4.0 International License.</license-p></license>')
MANUSCRIPT = '<license><license-p>Users may view, print, copy, and download text for research only.</license-p></license>'
BODY = ('<body><sec><title>Results</title><p>The mouth of the pore is wide. Below it, a ring of seven Phe427 residues '
        'leaves a 6-&#x000c5; hole, the narrowest point of the channel. Unrelated sentence about buffers follows.</p>'
        '</sec></body>')


def xml(licence):
    return '<article><front><permissions>%s</permissions></front>%s</article>' % (licence, BODY)


def make_question(root, qid, paper_file, paper_text, licence_text):
    folder = root / qid
    (folder / 'source' / 'data').mkdir(parents=True)
    (folder / 'source' / paper_file).write_text(paper_text, encoding='utf-8')
    (folder / 'source' / '论文核对.html').write_text('<html>rendered full text</html>', encoding='utf-8')
    (folder / 'source' / 'data' / 'evidence.txt').write_text(
        'E1. A ring of seven Phe427 side chains leaves a hole of only 6 A.\n', encoding='utf-8')
    (folder / 'source' / 'instruction.md').write_text(
        '# %s\n\n| 文件 | 作用 |\n|---|---|\n| `%s` | 论文全文（本地副本，不得再分发） |\n'
        '| `论文核对.html` | 可读版 |\n\n- 论文全文就在本目录：`%s`\n' % (qid, paper_file, paper_file), encoding='utf-8')
    (folder / 'source' / 'SOURCE.txt').write_text('引文：Someone 2015\n', encoding='utf-8')
    info = dict(id=qid, title='Synthetic ' + qid,
                files=[dict(path='QA.json', role='题目与答案'), dict(path='source/' + paper_file, role='论文全文（本地副本，不得再分发）'),
                       dict(path='source/论文核对.html', role='可读版')],
                data_origin=dict(kind='evidence_from_paper_no_coordinates', what_it_is='论文里的事实'),
                classification=dict(domain='biology', ability='inference', subdomain='B1a'),
                how_to_extract=dict(family='evidence_elimination'),
                originality=dict(license=licence_text, citation='Someone et al. 2015',
                                 links=['https://doi.org/10.1/x', 'https://europepmc.org/article/PMC/PMC1']),
                locator=dict(paper='Someone et al., Nature (2015), doi:10.1/x', facts=dict(E1='Main text; Fig. 3a'),
                             paper_conclusion_locator='Main text: the clamp'))
    (folder / 'info.json').write_text(json.dumps(info, ensure_ascii=False), encoding='utf-8')
    (folder / 'QA.json').write_text(json.dumps(dict(family='evidence_elimination', answer=dict(label='A', text='A · x'))),
                                    encoding='utf-8')


class ReviewPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = Path(cls.tmp.name)
        qa = base / 'qa'
        make_question(qa, 'BNI901', 'PMC1.xml', xml(CC_BY), 'CC BY 4.0')                  # open access: keep
        make_question(qa, 'BNI902', 'PMC2.xml', xml(MANUSCRIPT), 'PMC author manuscript')  # not CC: excerpt
        make_question(qa, 'BNI903', 'PMC3.xml', xml(MANUSCRIPT), 'CC BY 4.0')              # audit says CC BY, copy silent
        make_question(qa, 'BNI999', 'PMC9.xml', xml(MANUSCRIPT), 'CC BY 4.0')              # retired: not in the index
        (qa / 'index.json').write_text(json.dumps(dict(questions=[dict(id=i, folder=i) for i in
                                                                 ('BNI901', 'BNI902', 'BNI903')])), encoding='utf-8')
        catalog = dict(questions=[dict(id='BNI901', paper='p-open', reasoningSizeNm=2.0),
                                  dict(id='BNI902', paper='p-ms', reasoningSizeNm=2.0),
                                  dict(id='BNI903', paper='p-silent', reasoningSizeNm=2.0)])
        row = lambda s, lic: dict(source=s, license=lic, license_label=lic, confirmation='publisher_copy', verdict='clear')
        audit = dict(rows=[row('p-open', 'CC-BY-4.0'), row('p-ms', 'author-manuscript'), row('p-silent', 'CC-BY-4.0')])
        cls.out = base / 'pkg' / 'GeoBench-review-test'
        errors = base / pkg.ERRORS
        errors.write_text('# 错误类型\n', encoding='utf-8')
        cls.manifest = pkg.build(qa, cls.out, catalog=catalog, audit=audit, tree=None, today='2026-11-17', sample=2,
                                 extras=[errors])
        cls.qa = qa

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def paper(self, qid):
        return next(p for p in self.manifest['papers'] if p['id'] == qid)

    def test_open_access_keeps_full_text(self):
        src = self.out / 'BNI901' / 'source'
        self.assertEqual(self.paper('BNI901')['treatment'], 'full_text')
        self.assertTrue((src / 'PMC1.xml').exists())
        self.assertTrue((src / '论文核对.html').exists())
        self.assertFalse((src / 'EXCERPT.md').exists())
        info = json.loads((self.out / 'BNI901' / 'info.json').read_text(encoding='utf-8'))
        self.assertIn('允许再分发', next(f['role'] for f in info['files'] if f['path'] == 'source/PMC1.xml'))

    def test_manuscript_is_replaced_by_excerpt(self):
        src = self.out / 'BNI902' / 'source'
        self.assertEqual(self.paper('BNI902')['treatment'], 'excerpt')
        self.assertFalse((src / 'PMC2.xml').exists())
        self.assertFalse((src / '论文核对.html').exists())
        text = (src / 'EXCERPT.md').read_text(encoding='utf-8')
        self.assertIn('a ring of seven Phe427 residues leaves a 6-Å hole, the narrowest point of the channel.', text)
        self.assertNotIn('buffers', text)                    # only the sentence that carries the fact
        self.assertIn('https://doi.org/10.1/x', text)
        self.assertIn('小节「Results」', text)
        self.assertEqual(self.paper('BNI902')['excerpt']['located'], 1)
        info = json.loads((self.out / 'BNI902' / 'info.json').read_text(encoding='utf-8'))
        paths = [f['path'] for f in info['files']]
        self.assertIn('source/EXCERPT.md', paths)
        self.assertNotIn('source/PMC2.xml', paths)
        self.assertEqual(info['review_package']['treatment'], 'excerpt')
        ins = (src / 'instruction.md').read_text(encoding='utf-8')
        self.assertNotIn('`PMC2.xml` |', ins)
        self.assertIn('`EXCERPT.md`', ins)

    def test_licence_not_stated_in_copy_counts_as_unclear(self):
        self.assertEqual(self.paper('BNI903')['treatment'], 'excerpt')
        self.assertIn('不明确', self.paper('BNI903')['basis'])
        self.assertFalse((self.out / 'BNI903' / 'source' / 'PMC3.xml').exists())

    def test_folders_outside_index_are_left_out(self):
        self.assertEqual(self.manifest['questions'], 3)
        self.assertFalse((self.out / 'BNI999').exists())
        self.assertTrue((self.qa / 'BNI999').exists())

    def test_input_tree_untouched(self):
        for qid, name in (('BNI901', 'PMC1.xml'), ('BNI902', 'PMC2.xml'), ('BNI903', 'PMC3.xml')):
            self.assertTrue((self.qa / qid / 'source' / name).exists())
            self.assertFalse((self.qa / qid / 'source' / 'EXCERPT.md').exists())

    def test_top_level_files(self):
        for name in ('README.md', '审核总表.xlsx', '论文许可处理表.md', pkg.MARKER, pkg.ERRORS):
            self.assertTrue((self.out / name).exists(), name)
        upload = (self.out.parent / 'UPLOAD.md').read_text(encoding='utf-8')
        self.assertIn('private', upload)
        self.assertIn('已在包的根目录里', upload)
        readme = (self.out / 'README.md').read_text(encoding='utf-8')
        self.assertTrue(readme.startswith('---\n'))
        self.assertIn('非公开发布', readme)
        self.assertIn('出题常见错误一览.md', readme)
        for path in self.out.rglob('*.md'):              # no control characters from mangled escapes
            body = path.read_text(encoding='utf-8')
            self.assertFalse(any(ord(c) < 32 and c not in '\n\t' for c in body), path)

    def test_sheet_and_sample(self):
        from openpyxl import load_workbook
        wb = load_workbook(self.out / '审核总表.xlsx')
        self.assertEqual(wb['全部题目'].max_row, 4)
        self.assertEqual(wb['全部题目'].cell(row=1, column=11).value, '审核结论')
        self.assertEqual(wb['建议优先审'].max_row, 3)       # one stratum of 3, sample of 2
        again, _ = pkg.stratified([dict(id='X%d' % i, family='f%d' % (i % 3), domain='d', ability='a') for i in range(30)], 6)
        self.assertEqual(len(again), 6)
        self.assertEqual(again, pkg.stratified([dict(id='X%d' % i, family='f%d' % (i % 3), domain='d', ability='a')
                                                for i in range(30)], 6)[0])
        self.assertEqual({again[k][0] for k in again}, {'f0 × d × a', 'f1 × d × a', 'f2 × d × a'})

    def test_refuses_to_overwrite_foreign_directory(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit):
                pkg.build(self.qa, Path(d), catalog=dict(questions=[]), audit=dict(rows=[]), tree=None, force=True)


if __name__ == '__main__':
    unittest.main()
