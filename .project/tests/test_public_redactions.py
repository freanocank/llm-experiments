"""Strictly verify the published files and the original fingerprints separately."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '.project/scripts'))
import check_repo as checker


def pin(raw):
    return {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


class PublicRedactionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.name = 'study/raw.log'
        self.path = self.root / self.name
        self.path.parent.mkdir()
        self.path.write_bytes(b'portable')
        self.ledger = self.root / checker.REDACTION_LEDGER
        self.ledger.parent.mkdir(parents=True)
        self.entry = {'original': pin(b'personal path'), 'public': pin(b'portable')}
        self.body = {'schema_version': 1, 'files': {self.name: self.entry}}
        self.names = {checker.REDACTION_LEDGER, self.name}
        self.use(json.dumps(self.body).encode())

    def use(self, raw):
        self.ledger.write_bytes(raw)
        self.fingerprint = pin(raw)

    def load(self):
        with patch.object(checker, 'ROOT', self.root), patch.object(checker, 'REDACTION_PIN', self.fingerprint):
            return checker.read_redactions(self.root, self.names)

    def test_requires_both_historical_and_public_fingerprints(self):
        rows, errors = self.load()
        self.assertEqual(errors, [])
        def verify(old):
            return checker.verify_hashes(self.root, {self.name: old}, self.names, redactions=rows)
        self.assertEqual(verify(self.entry['original']), [])
        for bad in [self.entry['public'], dict(self.entry['original'], bytes=2),
                    dict(self.entry['original'], sha256='0'*64)]:
            self.assertIn('Original evidence differs', verify(bad)[0])
        for bad in [b'personal path', b'portablE', b'portable\n']:
            self.path.write_bytes(bad)
            self.assertIn('Changed evidence', verify(self.entry['original'])[0])
            self.assertTrue(self.load()[1])
        self.path.unlink()
        self.assertTrue(self.load()[1])

    def test_ledger_cannot_be_edited_deleted_or_ignored(self):
        self.ledger.write_bytes(self.ledger.read_bytes() + b' ')
        self.assertTrue(self.load()[1])
        self.ledger.unlink()
        self.assertTrue(self.load()[1])
        self.use(json.dumps(self.body).encode())
        self.names.remove(checker.REDACTION_LEDGER)
        self.assertTrue(self.load()[1])
        self.names = {checker.REDACTION_LEDGER}
        self.assertTrue(self.load()[1])

    def test_duplicate_keys_paths_and_invalid_fingerprints_are_rejected(self):
        self.use(b'{"schema_version":1,"files":{},' + json.dumps(self.body).encode()[1:])
        self.assertIn('duplicate keys', self.load()[1][0])
        for name in ['../outside', '/absolute', 'study/../study/raw.log', checker.PAIRED_RECEIPT,
                     checker.PAIRED_MANIFEST, checker.REDACTION_LEDGER, '.project/scripts/check_repo.py']:
            self.names.add(name)
            self.use(json.dumps(dict(self.body, files={name: self.entry})).encode())
            self.assertIn('Invalid public redaction entry', self.load()[1][0])
        for invalid in [self.entry['public'], dict(self.entry['original'], bytes=True),
                        dict(self.entry['original'], bytes=-1), dict(self.entry['original'], sha256='oops')]:
            self.entry['original'] = invalid
            self.use(json.dumps(self.body).encode())
            self.assertIn('Invalid public redaction entry', self.load()[1][0])

    def test_relinked_receipts_have_independent_public_checks(self):
        rel = 'study/settings.json'
        other = self.root / rel
        other.write_bytes(self.path.read_bytes())
        self.names.add(rel)
        self.use(json.dumps(dict(self.body, relinked_files={rel: self.entry})).encode())
        rows, errors = self.load()
        self.assertEqual(errors, [])
        self.assertNotIn(rel, rows)
        other.write_bytes(b'changed')
        self.assertIn('Changed evidence', self.load()[1][0])
        self.use(json.dumps(dict(self.body, relinked_files={self.name: self.entry})).encode())
        self.assertIn('overlapping', self.load()[1][0])

    def test_unlisted_evidence_keeps_strict_original_check(self):
        rows, errors = self.load()
        self.assertEqual(errors, [])
        other = self.root / 'study/unlisted.log'
        other.write_bytes(self.path.read_bytes())
        result = checker.verify_hashes(self.root, {'study/unlisted.log': self.entry['original']}, redactions=rows)
        self.assertIn('Changed evidence', result[0])


if __name__ == '__main__':
    unittest.main()
