"""Seal only this completed batch; screen files and verify every ZIP entry after writing."""
import ast
import hashlib
import json
from pathlib import Path
import re
import shutil
import zipfile
from common import ROOT, now, sha, save, read_rows

ARCHIVE = '主四组复验与交叉对照_证据包.zip'
EXCLUDE = {ARCHIVE, ARCHIVE + '.sha256', 'package_manifest.json',
           'PACKAGE_CONTENT_VALIDATION.json', 'DELIVERY_VALIDATION.json'}
SECRET_PATTERNS = [
    re.compile(rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|hf_[A-Za-z0-9]{30,}|sk-(?:proj-)?[A-Za-z0-9_-]{24,}|AKIA[A-Z0-9]{16})\b'),
    re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
    re.compile(rb'(?i)authorization\s*[:=]\s*[\x22\x27]?Bearer\s+[A-Za-z0-9_.-]{24,}'),
]


def payload_files():
    return sorted(p for p in ROOT.rglob('*') if p.is_file() and
                  not any(part in {'__pycache__', '.DS_Store'} for part in p.relative_to(ROOT).parts) and
                  p.relative_to(ROOT).as_posix() not in EXCLUDE)


def main():
    assert not (ROOT / ARCHIVE).exists(), 'Do not overwrite a sealed package.'
    status = json.loads((ROOT / 'status.json').read_text())
    validation = json.loads((ROOT / 'validation.json').read_text())
    release = json.loads((ROOT / 'INFERENCE_RELEASED.json').read_text())
    assert status['status'] == 'complete' and release['released']
    assert validation['file_and_protocol_consistency'] == 'PASS'
    assert sha(ROOT / 'main_results.jsonl') == status['main_results_sha256']
    freeze = json.loads((ROOT / 'frozen/freeze_manifest.json').read_text())
    for name, info in freeze['files'].items():
        assert sha(ROOT / name) == info['sha256'], name
    assert len(read_rows(ROOT / 'main_results.jsonl')) == 16
    assert len(read_rows(ROOT / 'implementation_checks/results.jsonl')) == 4
    for name in ['主四组复验与交叉对照_报告.md', '完整输入输出.md', '正文候选案例.md', 'README.md', 'README_ZH.md',
                 'run-manifest.json', 'frozen/plan.json', 'frozen/inputs.jsonl', 'frozen/freeze_manifest.json',
                 'semantic_review.json', 'pair_review.json', 'logs/run.log', 'logs/repository_check.json']:
        assert (ROOT / name).is_file(), name
    repo_check = json.loads((ROOT / 'logs/repository_check.json').read_text())
    # Preserve concurrent, unrelated root artifacts rather than moving them to make a global check pass.
    unrelated_layout_error = 'Extra visible root entry; move shared maintenance into .project/: repetition-mechanism.zip'
    assert all(e == unrelated_layout_error for e in repo_check['errors']), repo_check['errors']
    # These are explicitly post-generation code snapshots, not changes to the original freeze.
    snapshot = ROOT / 'analysis_code_snapshot'
    snapshot.mkdir(exist_ok=True)
    for p in (ROOT / 'code').glob('*.py'):
        if p.name not in ['run.py', 'prepare.py', 'common.py']:
            if (snapshot / p.name).exists():
                assert sha(p) == sha(snapshot / p.name)
            else:
                shutil.copyfile(p, snapshot / p.name)
    if (snapshot / 'manifest.json').exists():
        for name, info in json.loads((snapshot / 'manifest.json').read_text())['files'].items():
            assert sha(snapshot / name) == info['sha256']
    else:
        save(snapshot / 'manifest.json', {'captured_utc': now(), 'phase': 'post_generation_analysis_and_delivery',
             'not_preregistered_before_outputs': True,
             'files': {p.name: {'sha256': sha(p), 'bytes': p.stat().st_size} for p in sorted(snapshot.glob('*.py'))}})

    rows = {r['record_id']: r for r in read_rows(ROOT / 'main_results.jsonl')}
    candidates = json.loads((ROOT / 'analysis/article_candidates.json').read_text())
    assert len(candidates) <= 2
    for case in candidates:
        for quote in case['records']:
            r = rows[quote['record_id']]
            assert r[quote['source_field']][quote['start_character_zero_based']:quote['end_character_exclusive']] == quote['quote']
    paths = payload_files()
    files = {}
    for p in paths:
        name = p.relative_to(ROOT).as_posix()
        assert not p.is_symlink(), name
        assert p.suffix.lower() not in {'.safetensors', '.bin', '.pt', '.pth', '.gguf', '.h5', '.onnx', '.pem', '.key', '.pyc', '.zip'}, name
        assert not p.name.startswith('.env'), name
        assert not any(x in {'node_modules', '.venv', '.git'} for x in p.parts), name
        data = p.read_bytes()
        assert not any(pattern.search(data) for pattern in SECRET_PATTERNS), 'Possible credential in ' + name
        if p.suffix == '.py':
            ast.parse(data, filename=name)
        files[name] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    save(ROOT / 'package_manifest.json', {'sealed_utc': now(), 'batch': ROOT.name, 'files': files,
         'additional_archive_files': ['package_manifest.json', 'PACKAGE_CONTENT_VALIDATION.json'],
         'external_seal_files': ['DELIVERY_VALIDATION.json', ARCHIVE + '.sha256'],
         'excluded': ['model weights', 'Python caches', 'archive itself', 'external seal files'],
         'raw_files_transformed': False})
    save(ROOT / 'PACKAGE_CONTENT_VALIDATION.json', {'checked_utc': now(), 'status': 'PASS',
         'planned_main_records': 16, 'present_main_records': 16, 'separate_library_checks': 4,
         'payload_file_count': len(files), 'all_payload_files_present_and_hashed': True,
         'credential_scan': 'No matches for known credential/private-key patterns in payload files.',
         'model_weights_included': False, 'candidate_quotes_exact': True,
         'pre_generation_freeze_validation': validation['file_and_protocol_consistency'],
         'library_check_statuses': validation['library_implementation_statuses'],
         'repository_check': repo_check['status'],
         'repository_check_errors_retained': repo_check['errors'],
         'repository_scope_note': 'A root-level repetition-mechanism.zip outside this batch triggered a layout-only check; it was left untouched. All 719 historical frozen-file checks and this batch validation passed.'})
    all_paths = paths + [ROOT / 'package_manifest.json', ROOT / 'PACKAGE_CONTENT_VALIDATION.json']
    expected = {p.relative_to(ROOT).as_posix(): sha(p) for p in all_paths}
    with zipfile.ZipFile(ROOT / ARCHIVE, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in all_paths:
            z.write(p, p.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(ROOT / ARCHIVE) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(expected) and set(z.namelist()) == set(expected)
        for name, digest in expected.items():
            assert hashlib.sha256(z.read(name)).hexdigest() == digest, name
    digest = sha(ROOT / ARCHIVE)
    (ROOT / (ARCHIVE + '.sha256')).write_text(digest + '  ' + ARCHIVE + '\n')
    save(ROOT / 'DELIVERY_VALIDATION.json', {'checked_utc': now(), 'status': 'PASS',
         'archive': ARCHIVE, 'archive_sha256': digest, 'archive_bytes': (ROOT / ARCHIVE).stat().st_size,
         'zip_entries': len(expected), 'all_zip_entry_bytes_verified': True, 'all_payload_files_present': True,
         'raw_results_sha256': sha(ROOT / 'main_results.jsonl'), 'model_weights_included': False,
         'credential_scan_matches': 0, 'main_records': 16, 'separate_library_checks': 4,
         'repository_check': repo_check['status'], 'repository_check_errors_retained': repo_check['errors'],
         'external_seal_reason': 'This file and ZIP checksum are outside the archive to avoid a self-referential checksum.'})
    print(json.dumps({'status': 'PASS', 'archive': str(ROOT / ARCHIVE), 'bytes': (ROOT / ARCHIVE).stat().st_size,
                      'entries': len(expected), 'sha256': digest}, ensure_ascii=False))


if __name__ == '__main__':
    main()
