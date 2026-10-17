"""Model-free checks for overwrite protection, provenance and artifact integrity."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '.project/scripts'))
from new_run import prepare_run
from check_repo import candidate_paths, verify_hashes, check_links, check
from inventory_artifacts import collect


class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        subprocess.run(['git', 'init', '-q', '-b', 'main', str(self.root)], check=True)
        (self.root / '.project/templates').mkdir(parents=True)
        shutil.copy2(ROOT / '.project/templates/run-manifest.json', self.root / '.project/templates/run-manifest.json')
        (self.root / '.project/experiments.json').write_text(json.dumps({'experiments': [{'id': 'demo', 'path': 'demo'}]}))

    def test_run_creation_cannot_overwrite_or_escape(self):
        folder = prepare_run(self.root, 'demo', '2026-09-20_01', 'Example question')
        data = (folder / 'run-manifest.json').read_bytes()
        row = json.loads(data)
        self.assertEqual(row['status'], 'planned')
        self.assertIsNone(row['code']['commit'])
        self.assertTrue(row['code']['dirty'])
        with self.assertRaises(FileExistsError):
            prepare_run(self.root, 'demo', '2026-09-20_01')
        self.assertEqual(data, (folder / 'run-manifest.json').read_bytes())
        with self.assertRaises(ValueError):
            prepare_run(self.root, 'demo', '../escape')
        with self.assertRaises(ValueError):
            prepare_run(self.root, 'unknown', 'run-01')

    def test_nested_experiment_paths_and_registered_readme_are_checked(self):
        registry = {'experiments': [{'id': 'behavior', 'path': 'research/experiment',
                    'readme': 'research/docs/README.md', 'report': 'README.md', 'status_sources': []}]}
        (self.root / '.project/experiments.json').write_text(json.dumps(registry))
        (self.root / 'README.md').write_text('Root overview\n')
        (self.root / 'research/docs').mkdir(parents=True)
        readme = self.root / 'research/docs/README.md'
        readme.write_text('[root](../../README.md)\n')
        for name, contents in [('.project/evidence/frozen-files.json', {'files': {}}),
                               ('.project/artifacts/local-artifacts.json', {'files': []})]:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(contents))
        folder = prepare_run(self.root, 'behavior', 'nested-01')
        self.assertEqual(folder, self.root / 'research/experiment/runs/nested-01')
        self.assertEqual(check(self.root)['status'], 'PASS')
        readme.write_text('[missing](missing.md)\n')
        self.assertTrue(any('missing.md' in error for error in check(self.root)['errors']))

    def test_evidence_drift_and_ignored_evidence_are_detected(self):
        path = self.root / 'raw.txt'
        path.write_bytes(b'original\r\n')
        record = {'raw.txt': {'bytes': 10, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}}
        self.assertEqual(verify_hashes(self.root, record, {'raw.txt'}), [])
        path.write_bytes(b'changed\n')
        self.assertIn('Changed evidence', verify_hashes(self.root, record)[0])
        self.assertIn('excluded from Git', verify_hashes(self.root, record, set())[0])

    def test_ignore_rules_keep_text_evidence_and_dependency_locks(self):
        shutil.copy2(ROOT / '.gitignore', self.root / '.gitignore')
        for name in ['term-sense-interp/results/logs/failure.log', 'term-sense-interp/results/patching/batches_1/raw.jsonl',
                     'uv.lock', 'tensor.pt', '.env', 'term-sense-interp/results/queue.lock']:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('example')
        paths = candidate_paths(self.root)
        self.assertIn('term-sense-interp/results/logs/failure.log', paths)
        self.assertIn('term-sense-interp/results/patching/batches_1/raw.jsonl', paths)
        self.assertIn('uv.lock', paths)
        self.assertNotIn('tensor.pt', paths)
        self.assertNotIn('.env', paths)
        self.assertNotIn('term-sense-interp/results/queue.lock', paths)

    def test_local_artifact_is_explicit_and_running_data_is_skipped(self):
        (self.root / '.gitignore').write_text('*.pt\n*.npz\n*.npy\nprivate.xlsx\n')
        (self.root / 'tensor.pt').write_bytes(b'not a real tensor; do not load')
        (self.root / 'probabilities.npz').write_bytes(b'not loaded')
        (self.root / 'private.xlsx').write_bytes(b'not loaded')
        (self.root / 'public.xlsx').write_bytes(b'public attachment')
        (self.root / 'active').mkdir()
        (self.root / 'active/tensor.pt').write_bytes(b'active')
        (self.root / '.venv-eval').mkdir()
        (self.root / '.venv-eval/tensor.pt').write_bytes(b'runtime test fixture')
        report = collect(self.root, ['active'])
        self.assertEqual([x['path'] for x in report['files']], ['private.xlsx', 'probabilities.npz', 'tensor.pt'])
        self.assertIsNone(report['files'][0]['download_url'])
        (self.root / 'README.md').write_text('[local](tensor.pt)\n[missing](missing.md)\n')
        errors = check_links(self.root, 'README.md', {'README.md'}, {'tensor.pt'})
        self.assertEqual(len(errors), 1)
        self.assertIn('missing.md', errors[0])

    def test_template_is_not_an_actual_run(self):
        (self.root / 'README.md').write_text('Example repository\n')
        (self.root / '.project/experiments.json').write_text(json.dumps({'experiments': [{
            'id': 'demo', 'path': 'demo', 'readme': 'README.md',
            'report': 'README.md', 'status_sources': []}]}))
        for name, contents in [('.project/evidence/frozen-files.json', {'files': {}}),
                               ('.project/artifacts/local-artifacts.json', {'files': []})]:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(contents))
        self.assertEqual(check(self.root)['new_run_manifests'], 0)
        prepare_run(self.root, 'demo', 'test-01')
        result = check(self.root)
        self.assertEqual(result['status'], 'PASS', result['errors'])
        self.assertEqual(result['new_run_manifests'], 1)
        manifest = self.root / 'demo/runs/test-01/run-manifest.json'
        row = json.loads(manifest.read_text())
        record = {'path': 'demo/runs/test-01/outputs/vector.pt', 'bytes': 1,
                  'sha256': hashlib.sha256(b'x').hexdigest()}
        row.update(status='complete', outputs=[record])
        manifest.write_text(json.dumps(row))
        (self.root / '.project/artifacts/local-artifacts.json').write_text(json.dumps({'files': [record]}))
        # A clone need not contain excluded tensors, but must preserve their declared identity.
        self.assertEqual(check(self.root)['status'], 'PASS')
        self.assertEqual(check(self.root, local_artifacts=True)['status'], 'FAIL')
        row['outputs'][0]['bytes'] = 2
        manifest.write_text(json.dumps(row))
        self.assertEqual(check(self.root)['status'], 'FAIL')
        (self.root / 'maintenance-notes.txt').write_text('Keep this out of the visible root.')
        self.assertTrue(any('Extra visible root entry' in error for error in check(self.root)['errors']))

    def test_excluded_manifest_reference_is_indexed_and_drift_rejected(self):
        (self.root / '.gitignore').write_text('*.local.json\n')
        private = self.root / 'private.local.json'
        private.write_bytes(b'private fixture')
        run = self.root / 'demo/runs/example'
        run.mkdir(parents=True)
        record = {'path': 'private.local.json', 'bytes': private.stat().st_size,
                  'sha256': hashlib.sha256(private.read_bytes()).hexdigest()}
        (run / 'run-manifest.json').write_text(json.dumps({'schema_version': 1, 'inputs': [record], 'outputs': []}))
        indexed = collect(self.root, [])['files']
        self.assertEqual(len(indexed), 1)
        self.assertEqual(indexed[0]['sha256'], record['sha256'])
        self.assertEqual(indexed[0]['kind'], 'excluded_run_file')
        private.write_bytes(b'changed fixture')
        with self.assertRaises(RuntimeError):
            collect(self.root, [])

    def test_repository_parent_directory_is_not_part_of_file_policy(self):
        nested = self.root / '.organization/clone'
        nested.mkdir(parents=True)
        subprocess.run(['git', 'init', '-q', '-b', 'main', str(nested)], check=True)
        shutil.copytree(self.root / '.project', nested / '.project')
        (nested / 'README.md').write_text('Portable checkout\n')
        (nested / '.project/experiments.json').write_text(json.dumps({'experiments': []}))
        for name in ['evidence/frozen-files.json', 'artifacts/local-artifacts.json']:
            path = nested / '.project' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({'files': {} if name.startswith('evidence') else []}))
        self.assertEqual(check(nested)['status'], 'PASS')

    def test_legacy_receipts_require_explicit_hash_and_do_not_hide_new_errors(self):
        (self.root / 'README.md').write_text('Example repository\n')
        (self.root / '.project/experiments.json').write_text(json.dumps({'experiments': [{
            'id': 'demo', 'path': 'demo', 'readme': 'README.md', 'report': 'README.md', 'status_sources': []}]}))
        for name, contents in [('.project/evidence/frozen-files.json', {'files': {}}),
                               ('.project/artifacts/local-artifacts.json', {'files': []})]:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(contents))
        legacy = self.root / 'demo/runs/old/run-manifest.json'
        legacy.parent.mkdir(parents=True)
        legacy.write_text(json.dumps({'status': 'complete', 'files': []}))
        original = legacy.read_bytes()
        self.assertEqual(check(self.root)['status'], 'FAIL')
        record = {'bytes': len(original), 'sha256': hashlib.sha256(original).hexdigest()}
        (self.root / '.project/evidence/legacy-run-manifests.json').write_text(json.dumps({
            'files': {'demo/runs/old/run-manifest.json': record}}))
        self.assertEqual(check(self.root)['status'], 'PASS')
        legacy.write_text(json.dumps({'status': 'complete', 'files': ['changed']}))
        self.assertTrue(any('Changed evidence' in error for error in check(self.root)['errors']))
        legacy.write_bytes(original)
        unknown = self.root / 'demo/runs/new/run-manifest.json'
        unknown.parent.mkdir(parents=True)
        unknown.write_bytes(original)
        self.assertEqual(check(self.root)['status'], 'FAIL')


if __name__ == '__main__':
    unittest.main()
