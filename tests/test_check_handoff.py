"""tools/check_handoff.py: the merge gate for a batch handed over by the structure line (HANDOFF_2026-11-11 section 5).

Every check has a counter-example that must turn it red, and the real runs/family-pilot-v57 -> v58 (the batch that
retired 55 paper-parameter-model questions through retire_family) is the positive case for checks 2, 3 and 4.
Repository files are read from git HEAD, not the working tree, so another session's unfinished edits cannot turn
these red.
"""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
import check_handoff as ch  # noqa: E402

RULES = json.loads((ROOT / ch.WHITELIST).read_text(encoding='utf-8'))['rules']
# The v57 -> v58 handoff is a fixed piece of history, so its files are read from the last commit that describes
# exactly that state (fd658d5, 2026-11-11, where v58 was admitted), not from a HEAD that later batches move on (S8 took it to v66).
HEAD = ch.GitRef(ROOT, 'fd658d59abe85195ec23924af4cebd883c06a2cb')
OLD_RUN, NEW_RUN = ROOT / 'runs/family-pilot-v57', ROOT / 'runs/family-pilot-v58'
HAVE_RUNS = OLD_RUN.is_dir() and NEW_RUN.is_dir() and HEAD.blob('templates/admission-map.json') is not None


def codes(findings, level='FAIL'):
    return {f['code'] for f in findings if f['level'] == level}


def head_json(rel):
    return json.loads(HEAD.blob(rel).decode('utf-8'))


class RulesFileTests(unittest.TestCase):
    def test_every_rule_has_a_known_mode_and_the_modes_are_described(self):
        data = json.loads((ROOT / ch.WHITELIST).read_text(encoding='utf-8'))
        for rule in data['rules']:
            self.assertIn(rule['mode'], data['modes'], rule['pattern'])
            self.assertTrue(rule.get('why'), rule['pattern'])

    def test_what_the_structure_line_must_not_touch_is_not_listed(self):
        for path in ('tests/test_x.py', 'task_families/crystal.py', 'checkers/families.py', 'enumerators.py', 'tools/select_batch.py',
                     'RUNBOOK.md', 'docs/system.js', 'docs/index.html', 'templates/registry.json', 'templates/handoff-whitelist.json'):
            self.assertIsNone(ch.rule_for(path, RULES), path)

    def test_the_selection_rule_is_denied_even_though_a_neighbouring_rule_would_match(self):
        self.assertEqual(ch.rule_for('templates/batch-selection-rule.json', RULES)['mode'], 'deny')
        self.assertEqual(ch.rule_for('templates/batch-selection-2026-11-12.json', RULES)['mode'], 'new_only')

    def test_glob_star_stays_in_its_directory_and_double_star_does_not(self):
        self.assertTrue(ch.glob_regex('docs/data/*').match('docs/data/catalog.json'))
        self.assertFalse(ch.glob_regex('docs/data/*').match('docs/data/sub/catalog.json'))
        self.assertTrue(ch.glob_regex('docs/assets/**').match('docs/assets/families/instances/BND004/input.txt'))
        self.assertTrue(ch.glob_regex('docs/assets/**/sources*.json').match('docs/assets/bio/sources-a1-2026-11-07.json'))
        self.assertFalse(ch.glob_regex('docs/assets/**/sources*.json').match('docs/assets/bio/1UBQ.pdb'))


class WhitelistTests(unittest.TestCase):
    NONE = staticmethod(lambda path: None)

    def run_check(self, changes, old=None, new=None):
        return ch.check_whitelist(changes, RULES, old or self.NONE, new or self.NONE)

    def test_what_a_real_batch_wrote_is_accepted(self):
        # 9edb9a4 is the real 871 -> 988 expansion. Everything it put under docs/, templates/ or reviews/ that is not
        # judged by content (structures.json, PROJECT_STATUS.md, subdomain-draft.json) must pass.
        done = subprocess.run(['git', '-c', 'safe.directory=%s' % ROOT, '-C', str(ROOT), 'show', '9edb9a4', '--name-status',
                               '--no-renames', '--format=', '-z'], capture_output=True)
        if done.returncode:
            self.skipTest('history does not contain 9edb9a4')
        parts = done.stdout.decode('utf-8').split('\0')
        changes = [(parts[i][0], parts[i + 1]) for i in range(0, len(parts) - 1, 2)]
        mine = [c for c in changes if c[1].split('/')[0] in ('docs', 'templates', 'reviews')
                and (ch.rule_for(c[1], RULES) or {}).get('mode') not in ('append_only_lists', 'json_keys', 'prepend_only')]
        self.assertGreater(len(mine), 100)
        self.assertEqual(self.run_check(mine), [])

    def test_code_tests_and_documents_are_refused(self):
        found = self.run_check([('M', 'task_families/crystal.py'), ('A', 'tests/test_new.py'), ('M', 'RUNBOOK.md'),
                                ('M', 'enumerators.py'), ('M', 'docs/system.js')])
        self.assertEqual(len(found), 5)
        self.assertEqual(codes(found), {'not_whitelisted'})

    def test_deleting_a_tracked_file_is_refused(self):
        self.assertIn('deleted', codes(self.run_check([('D', 'docs/data/catalog.json')])))

    def test_a_published_attachment_may_be_added_but_not_changed(self):
        self.assertEqual(self.run_check([('A', 'docs/assets/materials/1234567.cif')]), [])
        self.assertIn('modified_existing', codes(self.run_check([('M', 'docs/assets/materials/9008678.cif')])))
        self.assertEqual(self.run_check([('M', 'docs/assets/bio/sources-a1-2026-11-07.json')]), [])

    def test_a_history_record_may_be_added_but_not_rewritten(self):
        self.assertEqual(self.run_check([('A', 'templates/batch-selection-2026-11-12.json')]), [])
        self.assertIn('modified_existing', codes(self.run_check([('M', 'templates/batch-selection-2026-11-08.json')])))
        self.assertIn('denied', codes(self.run_check([('M', 'templates/batch-selection-rule.json')])))

    def test_the_selection_rule_cannot_be_smuggled_in_as_new(self):
        self.assertIn('denied', codes(self.run_check([('A', 'templates/batch-selection-rule.json')])))

    def blobs(self, old, new):
        return (lambda p: json.dumps(old).encode()), (lambda p: json.dumps(new).encode())

    def test_structures_may_grow_at_the_end(self):
        old = dict(kind='x', crystals=[dict(cod='1'), dict(cod='2')], structures=[], molecules=[], assemblies=[])
        new = dict(old, crystals=old['crystals'] + [dict(cod='3')])
        self.assertEqual(self.run_check([('M', 'templates/structures.json')], *self.blobs(old, new)), [])

    def test_structures_may_not_change_an_old_entry_reorder_or_lose_one(self):
        old = dict(kind='x', crystals=[dict(cod='1', a=5.0), dict(cod='2')], structures=[], molecules=[], assemblies=[])
        for label, crystals in (('edit', [dict(cod='1', a=5.1), dict(cod='2')]), ('reorder', [dict(cod='2'), dict(cod='1', a=5.0)]),
                                ('delete', [dict(cod='1', a=5.0)]), ('insert before', [dict(cod='0')] + old['crystals'])):
            found = self.run_check([('M', 'templates/structures.json')], *self.blobs(old, dict(old, crystals=crystals)))
            self.assertIn('not_append_only', codes(found), label)

    def test_the_subdomain_tree_is_frozen_except_the_assignment(self):
        old = dict(version='0.2.5', domains=[1], assignment=dict(pdb={}))
        self.assertEqual(self.run_check([('M', 'templates/subdomain-draft.json')], *self.blobs(old, dict(old, assignment=dict(pdb={'1ABC': 'B1a'})))), [])
        self.assertIn('frozen_key_changed', codes(self.run_check([('M', 'templates/subdomain-draft.json')],
                                                                 *self.blobs(old, dict(old, domains=[1, 2])))))

    def test_project_status_takes_a_new_section_on_top_and_leaves_the_old_ones_alone(self):
        old = '# 状态\n\n## 旧一段\n内容\n\n## 更早一段\n内容\n'.encode()
        grown = '# 状态\n\n## 新的一段\n内容\n\n## 旧一段\n内容\n\n## 更早一段\n内容\n'.encode()
        edited = '# 状态\n\n## 新的一段\n内容\n\n## 旧一段\n内容被改了\n\n## 更早一段\n内容\n'.encode()
        run = lambda new: self.run_check([('M', 'PROJECT_STATUS.md')], lambda p: old, lambda p: new)
        self.assertEqual(run(grown), [])
        self.assertIn('sections_edited', codes(run(edited)))
        removed = '# 状态\n\n## 新的一段\n内容\n\n## 旧一段\n内容\n'.encode()       # the oldest section deleted
        self.assertIn('sections_edited', codes(run(removed)))


class ChangedFilesTests(unittest.TestCase):
    def test_added_modified_and_deleted_are_told_apart(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = lambda *a: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-C', tmp, *a], check=True, capture_output=True)
            run('init', '-q')
            for name in ('kept.txt', 'edited.txt', 'gone.txt'):
                (Path(tmp) / name).write_text('x\n')
            run('add', '.')
            run('commit', '-q', '-m', 'base')
            (Path(tmp) / 'edited.txt').write_text('y\n')
            (Path(tmp) / 'gone.txt').unlink()
            (Path(tmp) / 'new.txt').write_text('z\n')
            self.assertEqual(ch.changed_files(tmp), [('M', 'edited.txt'), ('D', 'gone.txt'), ('A', 'new.txt')])

    def test_the_command_line_exits_1_on_a_change_outside_the_list_and_0_otherwise(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = lambda *a: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-C', tmp, *a], check=True, capture_output=True)
            run('init', '-q')
            (Path(tmp) / 'a.txt').write_text('x\n')
            run('add', '.')
            run('commit', '-q', '-m', 'base')
            cli = lambda: subprocess.run([sys.executable, str(ROOT / 'tools/check_handoff.py'), '--root', tmp, '--only', '1,5'],
                                         capture_output=True, text=True, encoding='utf-8')
            (Path(tmp) / 'docs/data').mkdir(parents=True)
            (Path(tmp) / 'docs/data/catalog.json').write_text('{}\n')
            self.assertEqual(cli().returncode, 0)
            (Path(tmp) / 'tests').mkdir()
            (Path(tmp) / 'tests/test_x.py').write_text('x = 1\n')
            done = cli()
            self.assertEqual(done.returncode, 1)
            self.assertIn('tests/test_x.py', done.stdout)


class ByteIdenticalTests(unittest.TestCase):
    def make(self, root, ids, answer='A'):
        root.mkdir(parents=True, exist_ok=True)
        data = {'student-packets.json': [dict(id=i, question='q ' + i) for i in ids],
                'private-answers.json': [dict(id=i, correct_label=answer) for i in ids],
                'numeric-student-packets.json': [dict(id='N-' + i, question='n ' + i) for i in ids[:2]],      # N- + instance, as family_engine names them
                'stage-records.json': [dict(id=i, define='d') for i in ids]}
        for name, rows in data.items():
            (root / name).write_text(json.dumps(rows, ensure_ascii=False), encoding='utf-8')
        return root

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.old = self.make(self.dir / 'old', ['A1', 'A2', 'A3'])

    def test_the_same_questions_and_new_ones_besides_pass(self):
        new = self.make(self.dir / 'new', ['A1', 'A2', 'A3', 'A4'])
        found, stats = ch.compare_runs(self.old, new, set())
        self.assertEqual(found, [])
        self.assertEqual(stats['identical'], 3 + 3 + 2 + 3)

    def test_key_order_in_the_file_is_not_a_change_but_a_value_is(self):
        new = self.make(self.dir / 'new', ['A1', 'A2', 'A3'])
        rows = json.loads((new / 'private-answers.json').read_text(encoding='utf-8'))
        rows[1]['correct_label'] = 'B'
        (new / 'private-answers.json').write_text(json.dumps(rows), encoding='utf-8')
        found, _ = ch.compare_runs(self.old, new, set())
        self.assertEqual(codes(found), {'changed'})
        self.assertIn('A2', found[0]['message'])

    def test_one_changed_word_in_a_student_packet_is_caught(self):
        new = self.make(self.dir / 'new', ['A1', 'A2', 'A3'])
        rows = json.loads((new / 'student-packets.json').read_text(encoding='utf-8'))
        rows[0]['question'] += '.'
        (new / 'student-packets.json').write_text(json.dumps(rows), encoding='utf-8')
        self.assertIn('changed', codes(ch.compare_runs(self.old, new, set())[0]))

    def test_an_instance_that_vanished_without_a_retirement_is_caught(self):
        new = self.make(self.dir / 'new', ['A1', 'A3'])
        found, _ = ch.compare_runs(self.old, new, set())
        self.assertEqual(codes(found), {'vanished'})
        self.assertTrue(all('A2' in f['message'] for f in found))

    def test_a_retired_instance_may_vanish(self):
        new = self.make(self.dir / 'new', ['A1', 'A3'])
        found, stats = ch.compare_runs(self.old, new, {'A2'})
        self.assertEqual(found, [])
        self.assertEqual(stats['retired'], 4)          # A2 in student, private, numeric (as N-A2) and stage files

    def test_a_file_missing_from_the_new_run_is_caught(self):
        new = self.make(self.dir / 'new', ['A1', 'A2', 'A3'])
        (new / 'stage-records.json').unlink()
        self.assertIn('file_missing', codes(ch.compare_runs(self.old, new, set())[0]))

    @unittest.skipUnless(HAVE_RUNS, 'runs/family-pilot-v57 and v58 are needed')
    def test_the_real_v57_to_v58_passes_because_the_55_are_retired(self):
        retired = {e['instance'] for e in head_json('templates/admission-map.json')['retire_family']}
        self.assertEqual(len(retired), 55)
        found, stats = ch.compare_runs(OLD_RUN, NEW_RUN, retired)
        self.assertEqual(found, [])
        self.assertEqual(stats['identical'], 946 + 946 + 514 + 946)
        self.assertGreaterEqual(stats['retired'], 55 * 3)

    @unittest.skipUnless(HAVE_RUNS, 'runs/family-pilot-v57 and v58 are needed')
    def test_the_real_v57_to_v58_fails_if_the_retirement_was_never_recorded(self):
        found, _ = ch.compare_runs(OLD_RUN, NEW_RUN, set())
        self.assertEqual(codes(found), {'vanished'})
        self.assertEqual(len({f['message'].split('：')[0].removeprefix('N-') for f in found}), 55)


@unittest.skipUnless(HAVE_RUNS, 'runs/family-pilot-v58 is needed')
class IndependentCheckTests(unittest.TestCase):
    """verify_all is re-run, not trusted. A four-instance copy of the real run keeps this to seconds."""

    @classmethod
    def setUpClass(cls):
        import verify_all
        cls.tmp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.tmp.name)
        packets = json.loads((NEW_RUN / 'student-packets.json').read_text(encoding='utf-8'))[:4]
        keep = {p['id'] for p in packets}
        cls.sample_dir = cls.base / 'run'
        cls.sample_dir.mkdir()
        (cls.sample_dir / 'student-packets.json').write_text(json.dumps(packets), encoding='utf-8')
        answers = [a for a in json.loads((NEW_RUN / 'private-answers.json').read_text(encoding='utf-8')) if a['id'] in keep]
        (cls.sample_dir / 'private-answers.json').write_text(json.dumps(answers), encoding='utf-8')
        cls.work = ch.WorkTree(ROOT)
        pk, keys, origin = verify_all.load(run=cls.sample_dir)
        cls.saved = verify_all.verify(pk, keys, origin)
        assert cls.saved['passed'] == cls.saved['checked'] == 4

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(dir=self.base))
        self.run_dir = self.dir / 'run'
        self.run_dir.mkdir()
        for name in ('student-packets.json', 'private-answers.json'):
            (self.run_dir / name).write_bytes((self.base / 'run' / name).read_bytes())
        self.saved_path = self.dir / 'saved.json'
        self.write_saved(self.saved)

    def write_saved(self, saved):
        self.saved_path.write_text(json.dumps(saved), encoding='utf-8')

    def check(self, **kw):
        return ch.check_independent(self.run_dir, self.saved_path, self.work, **kw)[0]

    def test_an_honest_run_with_an_honest_saved_file_passes(self):
        self.assertEqual(self.check(), [])

    def test_a_saved_file_that_says_everything_passed_does_not_fool_it(self):
        # the saved file stays green, but one reference answer in the run was changed after it was made
        answers = json.loads((self.run_dir / 'private-answers.json').read_text(encoding='utf-8'))
        other = next(x for x in 'ABCD' if x != answers[0]['correct_label'])
        answers[0]['correct_label'] = other
        (self.run_dir / 'private-answers.json').write_text(json.dumps(answers), encoding='utf-8')
        found = self.check()
        self.assertIn('reverify_failed', codes(found))
        self.assertEqual(self.check(reverify=False), [])      # which is exactly what trusting the file would miss

    def test_a_saved_file_that_records_a_failure_is_not_green(self):
        self.write_saved(dict(self.saved, passed=3, failed=[dict(id='x', problem='p')]))
        self.assertIn('independent_not_green', codes(self.check(reverify=False)))

    def test_a_saved_file_made_for_another_batch_is_caught(self):
        results = copy.deepcopy(self.saved['results'])
        results[0]['id'] = 'SOMEONE-ELSE'
        self.write_saved(dict(self.saved, results=results))
        self.assertIn('independent_other_ids', codes(self.check(reverify=False)))

    def test_a_missing_saved_file_is_caught(self):
        self.saved_path.unlink()
        self.assertIn('independent_missing', codes(self.check(reverify=False)))

    def test_checker_code_that_changed_after_the_check_is_caught(self):
        hashes = dict(self.saved['checker_sha256'])
        first = sorted(hashes)[0]
        hashes[first] = hashlib.sha256(b'an older version').hexdigest()
        self.write_saved(dict(self.saved, checker_sha256=hashes))
        found = self.check(reverify=False)
        self.assertIn('checker_stale', codes(found))
        self.assertIn(first, found[0]['message'])

    def test_a_checker_file_the_saved_check_never_saw_is_caught(self):
        hashes = {k: v for k, v in self.saved['checker_sha256'].items() if k != sorted(self.saved['checker_sha256'])[1]}
        self.write_saved(dict(self.saved, checker_sha256=hashes))
        self.assertIn('checker_stale', codes(self.check(reverify=False)))

    def test_a_missing_answer_key_is_caught(self):
        answers = json.loads((self.run_dir / 'private-answers.json').read_text(encoding='utf-8'))[1:]
        (self.run_dir / 'private-answers.json').write_text(json.dumps(answers), encoding='utf-8')
        self.assertIn('packets_vs_keys', codes(self.check(reverify=False)))

    def test_the_real_saved_file_for_v58_is_green_and_current_at_head(self):
        saved = NEW_RUN.parent / 'family-pilot-v58-independent-check.json'
        found, stats = ch.check_independent(NEW_RUN, saved, HEAD, reverify=True, sample=12)
        self.assertEqual(found, [])
        self.assertEqual(stats, dict(instances=946, reverified=12))


@unittest.skipUnless(HAVE_RUNS, 'runs/family-pilot-v58 is needed')
class CountsTests(unittest.TestCase):
    """The real v58 state at HEAD must agree with itself; then each file is broken in turn."""

    @classmethod
    def setUpClass(cls):
        cls.files = dict(catalog=head_json('docs/data/catalog.json'), admission=head_json('templates/admission-map.json'),
                         manifest=head_json('templates/family-manifest.json'), workbench=head_json('docs/data/family-workbench.json'),
                         capacity=head_json('docs/data/enumeration-capacity.json'), pruned=head_json('templates/pruned-instances.json'))
        cls.plan = head_json('docs/data/batch-plan.json')
        # batch_plan.plan() reads the working tree, which later batches move past the pinned v58 commit; re-running it
        # there would compare today's plan with v58's. For the pinned state the committed plan stands in for the re-run.
        cls.plan_now = cls.plan

    def check(self, repo=HEAD, plan_now=None, **broken):
        files = {k: copy.deepcopy(v) for k, v in self.files.items()}
        for key, mutate in broken.items():
            mutate(files[key])
        return ch.check_counts(NEW_RUN, repo, files['catalog'], files['admission'], files['manifest'], files['workbench'],
                               files['capacity'], files['pruned'], plan_now if plan_now is not None else self.plan_now, self.plan)

    def test_the_real_v58_state_agrees_with_itself(self):
        self.assertEqual(self.check(), [])

    def test_a_manifest_that_lost_or_gained_an_instance_is_caught(self):
        self.assertIn('attempted_vs_manifest', codes(self.check(manifest=lambda m: m['items'].pop())))
        self.assertIn('manifest_duplicates', codes(self.check(manifest=lambda m: m['items'].append(copy.deepcopy(m['items'][0])))))

    def test_a_manifest_edited_after_the_run_is_caught_by_its_hash(self):
        class Edited:
            def blob(self, rel):
                data = HEAD.blob(rel)
                return data + b' ' if rel == 'templates/family-manifest.json' else data
        self.assertIn('manifest_hash', codes(self.check(repo=Edited())))

    def test_a_registry_edited_after_the_run_is_caught_by_its_hash(self):
        class Edited:
            def blob(self, rel):
                data = HEAD.blob(rel)
                return data + b' ' if rel == 'templates/registry.json' else data
        self.assertIn('registry_hash', codes(self.check(repo=Edited())))

    def test_a_workbench_from_another_run_is_caught(self):
        self.assertIn('workbench', codes(self.check(workbench=lambda w: w.update(run='family-pilot-v57'))))
        self.assertIn('workbench', codes(self.check(workbench=lambda w: w['student_packets'].pop())))

    def test_a_catalog_that_dropped_an_admitted_question_is_caught(self):
        def archive_one(c):
            next(q for q in c['questions'] if q.get('lifecycle') == 'active' and q.get('familyInstance'))['lifecycle'] = 'archived'
        self.assertIn('catalog_vs_run', codes(self.check(catalog=archive_one)))

    def test_an_admission_map_missing_an_instance_is_caught(self):
        self.assertIn('admission_vs_run', codes(self.check(admission=lambda a: a['instances'].pop())))

    def test_a_retirement_that_the_catalog_does_not_show_is_caught(self):
        def unarchive(c):
            next(q for q in c['questions'] if q['lifecycle'] == 'archived' and q.get('familyInstance', '').startswith('FA-CH-DES')).update(lifecycle='active')
        self.assertIn('retire_family', codes(self.check(catalog=unarchive)))

    def test_a_retired_instance_that_is_still_in_the_run_is_caught(self):
        packets = json.loads((NEW_RUN / 'student-packets.json').read_text(encoding='utf-8'))
        self.assertIn('retire_family', codes(self.check(
            admission=lambda a: a['retire_family'][0].update(instance=packets[0]['id']))))

    def test_a_pruned_instance_that_came_back_into_the_manifest_is_caught(self):
        pruned_id = next(iter(next(b for b in self.files['pruned']['batches'].values() if b.get('ids'))['ids']))
        found = self.check(manifest=lambda m: m['items'].append(dict(id=pruned_id, family='x')))
        self.assertIn('pruned_in_manifest', codes(found))

    def test_a_capacity_file_that_does_not_add_up_is_caught(self):
        self.assertIn('capacity_totals', codes(self.check(capacity=lambda c: c['totals'].update(accepted=c['totals']['accepted'] + 1))))
        self.assertIn('capacity_cells', codes(self.check(capacity=lambda c: c['rows'][0].update(accepted=c['rows'][0]['accepted'] + 1))))

    def test_a_stale_gap_analysis_is_caught(self):
        stale = copy.deepcopy(self.plan_now)
        stale['summary']['max_selectable'] += 1      # a field the v58-era plan has (it predates 'held')
        self.assertIn('batch_plan', codes(self.check(plan_now=stale)))


class LineEndingTests(unittest.TestCase):
    LF = b'one\ntwo\nthree\nfour\n'
    CRLF = b'one\r\ntwo\r\nthree\r\nfour\r\n'

    def test_a_whole_file_flipped_to_crlf_is_caught(self):
        self.assertIn('line_endings_flipped', codes(ch.line_ending_flip('a.md', self.LF, self.CRLF)))

    def test_a_whole_file_flipped_to_lf_is_caught(self):
        self.assertIn('line_endings_flipped', codes(ch.line_ending_flip('a.md', self.CRLF, self.LF)))

    def test_a_flip_plus_a_real_edit_is_still_caught(self):
        self.assertIn('line_endings_flipped', codes(ch.line_ending_flip('a.md', self.LF, self.CRLF.replace(b'two', b'2'))))

    def test_appending_in_the_files_own_style_is_fine(self):
        self.assertEqual(ch.line_ending_flip('a.md', self.LF, self.LF + b'five\n'), [])
        self.assertEqual(ch.line_ending_flip('a.md', self.CRLF, self.CRLF + b'five\r\n'), [])

    def test_editing_a_line_in_place_is_fine(self):
        self.assertEqual(ch.line_ending_flip('a.md', self.LF, self.LF.replace(b'two', b'2')), [])
        self.assertEqual(ch.line_ending_flip('a.md', self.CRLF, self.CRLF.replace(b'two', b'2')), [])

    def test_a_mixed_file_may_grow(self):
        mixed = b'one\r\ntwo\nthree\r\n'
        self.assertEqual(ch.line_ending_flip('a.md', mixed, mixed + b'four\n'), [])

    def test_a_real_file_with_crlf_flipped_is_caught(self):
        blob = HEAD.blob('task_families/__init__.py')
        if blob is None or b'\r\n' not in blob:
            self.skipTest('no CRLF file at HEAD to use')
        self.assertEqual(ch.line_ending_flip('task_families/__init__.py', blob, blob), [])
        self.assertIn('line_endings_flipped', codes(ch.line_ending_flip('task_families/__init__.py', blob, blob.replace(b'\r\n', b'\n'))))

    def test_only_text_files_that_changed_are_looked_at(self):
        old, new = {'a.md': self.LF, 'b.png': self.LF, 'c.json': self.LF}, {'a.md': self.CRLF, 'b.png': self.CRLF, 'c.json': self.LF}
        found = ch.check_line_endings([('M', 'a.md'), ('M', 'b.png'), ('M', 'c.json')], old.get, new.get)
        self.assertEqual([f['message'].split('：')[0] for f in found], ['a.md'])

    def test_a_new_file_that_mixes_styles_is_a_warning_not_a_failure(self):
        found = ch.check_line_endings([('A', 'new.md')], lambda p: None, lambda p: b'one\r\ntwo\nthree\n')
        self.assertEqual(codes(found, 'WARN'), {'mixed_endings'})
        self.assertEqual(codes(found), set())


if __name__ == '__main__':
    unittest.main()
