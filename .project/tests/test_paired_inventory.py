"""Check the historical inventory on isolated copies of the pinned files only."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '.project/scripts'))
from check_repo import (PAIRED_DIR, PAIRED_MANIFEST, PAIRED_RECEIPT, check,
                        verify_paired_run)


class PairedInventoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        subprocess.run(['git', 'init', '-q', '-b', 'main', str(self.root)], check=True)
        (self.root / 'README.md').write_text('Test inventory\n')
        experiment = {'id': 'term-sense-interp', 'path': 'term-sense-interp',
                      'readme': 'README.md', 'report': 'README.md', 'status_sources': []}
        for name, contents in [('.project/experiments.json', {'experiments': [experiment]}),
                               ('.project/evidence/frozen-files.json', {'files': {}}),
                               ('.project/artifacts/local-artifacts.json', {'files': []})]:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(contents))
        self.folder = self.root / PAIRED_DIR
        self.receipt = json.loads((ROOT / PAIRED_RECEIPT).read_bytes())
        self.manifest = json.loads((ROOT / PAIRED_MANIFEST).read_bytes())
        files = [PAIRED_DIR / name for name in self.manifest['sha256']]
        for name in [PAIRED_RECEIPT, PAIRED_MANIFEST, '.project/templates/run-manifest.json', *files]:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)

    def test_only_exact_inventory_is_accepted(self):
        result = check(self.root)
        self.assertEqual(result['status'], 'PASS', result['errors'])
        self.assertTrue(result['paired_senses_inventory_verified'])
        self.assertEqual(result['new_run_manifests'], 0)
        other = self.folder.parent / 'new' / 'run-manifest.json'
        other.parent.mkdir()
        shutil.copyfile(self.root / PAIRED_MANIFEST, other)
        errors = check(self.root)['errors']
        for error in ('Missing run manifest fields', 'Invalid run identity', 'Invalid run status'):
            self.assertTrue(any(error in line and '/new/' in line for line in errors))
        other.unlink()
        duplicate = self.folder.parent / 'other' / self.folder.name / 'run-manifest.json'
        duplicate.parent.mkdir(parents=True)
        row = json.loads((self.root / '.project/templates/run-manifest.json').read_bytes())
        row.update(experiment_id='term-sense-interp', run_id=self.folder.name)
        duplicate.write_text(json.dumps(row))
        self.assertTrue(any('Duplicate run ID' in line for line in check(self.root)['errors']))

    def test_both_receipts_are_pinned_and_required(self):
        for name in (PAIRED_MANIFEST, PAIRED_RECEIPT):
            with self.subTest(name=name):
                path = self.root / name
                original = path.read_bytes()
                path.write_bytes(original + b' ')
                self.assertIn(f'Changed evidence: {name}', check(self.root)['errors'])
                path.unlink()
                self.assertTrue(any(name in line for line in check(self.root)['errors']))
                path.write_bytes(original)

    def test_all_files_are_checked_including_ignored_evidence(self):
        self.assertEqual(len(self.manifest['sha256']), 32)
        for name in self.manifest['sha256']:
            with (self.folder / name).open('ab') as output:
                output.write(b' ')
        (self.root / '.gitignore').write_text('pilot.log\n')
        result = check(self.root)
        self.assertFalse(result['paired_senses_inventory_verified'])
        for name in self.manifest['sha256']:
            self.assertIn(f'Changed evidence: {PAIRED_DIR}/{name}', result['errors'])
        self.assertIn(f'Frozen evidence excluded from Git: {PAIRED_DIR}/pilot.log', result['errors'])

    def test_run_cross_checks_are_independent_of_file_hashes(self):
        for model, run in self.receipt['runs'].items():
            with self.subTest(model=model):
                def verify():
                    return verify_paired_run(self.folder, model, run, self.manifest)

                self.assertEqual(verify(), [])
                directory = self.folder / run['directory']
                records = directory / 'records.jsonl'
                lines = records.read_bytes().splitlines(keepends=True)
                self.assertEqual(len(lines), 1120)
                records.write_bytes(b''.join(lines[:-1]))
                self.assertIn('counts', verify()[0])
                records.write_bytes(b''.join(lines[:-1] + [lines[0]]))
                self.assertIn('record keys', verify()[0])
                records.write_bytes(b''.join(lines))
                finished = directory / 'finished.json'
                entry = json.loads(finished.read_bytes())
                entry.pop('end')
                finished.write_text(json.dumps(entry))
                self.assertIn('identity or completion', verify()[0])


if __name__ == '__main__':
    unittest.main()
