#!/usr/bin/env python3
"""Check repository contents without importing experiment code or loading models."""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
# This batch predates its registration here. Pin the separate receipt before
# reading the original inventory or using any of its paths.
PAIRED_DIR = Path('term-sense-interp/results/paired_senses_20261212')
PAIRED_MANIFEST = (PAIRED_DIR / 'run-manifest.json').as_posix()
PAIRED_ID = (PAIRED_DIR.parts[0], PAIRED_DIR.name)
PAIRED_RECEIPT = '.project/evidence/paired-senses-20261212.json'
PAIRED_PIN = {'bytes': 1746, 'sha256': 'd026d2df9ab5a6c3f32acfaa1dfebd3faf95ba4d5cab5e81eeab6ff812b4ea11'}
SECRET_PATTERNS = (
    re.compile(rb"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|hf_[A-Za-z0-9]{30,}|sk-(?:proj-)?[A-Za-z0-9_-]{24,}|AKIA[A-Z0-9]{16})\b"),
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)


def candidate_paths(root):
    result = subprocess.run(
        ["git", "-c", "core.excludesFile=/dev/null", "ls-files", "--cached", "--others",
         "--exclude-standard", "-z"], cwd=root, check=True, capture_output=True)
    return sorted(set(p.decode("utf-8") for p in result.stdout.split(b"\0") if p))


def path_in_repo(root, name):
    path = root / name
    if Path(name).is_absolute() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Path outside repository: {name}")
    return path


REDACTION_LEDGER = '.project/evidence/public-redactions.json'
REDACTION_PIN = {'bytes': 137486, 'sha256': 'b803d0ff92f36aa288386edf2dd9f33e972dab55d27acbabc65a6ed53f4985e0'}


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate field in public redaction ledger')
        result[key] = value
    return result


def valid_fingerprint(record):
    return (isinstance(record, dict) and set(record) == {'sha256', 'bytes'}
            and type(record['bytes']) is int and record['bytes'] >= 0
            and isinstance(record['sha256'], str)
            and re.fullmatch('[0-9a-f]{64}', record['sha256']) is not None)


def read_redactions(root, candidates):
    """Authenticate the ledger before allowing any translation of historical digests."""
    path = path_in_repo(root, REDACTION_LEDGER)
    # Small synthetic repositories used by the model-free tests have no ledger.
    # For the checkout containing this checker, removing it always fails.
    if root.resolve() != ROOT and not path.exists():
        return {}, []
    if REDACTION_LEDGER not in candidates or not path.is_file() or path.is_symlink():
        return {}, ['Missing public redaction ledger in Git contents']
    raw = path.read_bytes()
    if len(raw) != REDACTION_PIN['bytes'] or hashlib.sha256(raw).hexdigest() != REDACTION_PIN['sha256']:
        return {}, ['Changed public redaction ledger']
    try:
        ledger = json.loads(raw, object_pairs_hook=unique_fields)
    except (ValueError, UnicodeError):
        return {}, ['Invalid JSON or duplicate keys in public redaction ledger']
    if (not isinstance(ledger, dict) or type(ledger.get('schema_version')) is not int
            or ledger['schema_version'] != 1 or not isinstance(ledger.get('files'), dict)
            or not ledger['files']):
        return {}, ['Invalid public redaction ledger schema']
    forbidden = {REDACTION_LEDGER, '.project/scripts/check_repo.py',
                 '.project/tests/test_public_redactions.py', PAIRED_RECEIPT, PAIRED_MANIFEST}
    # These separate records have fully relinked public manifests. Check their
    # published bytes here, and their manifest references independently below.
    relinked = ledger.get('relinked_files', {})
    if not isinstance(relinked, dict) or set(relinked).intersection(ledger['files']):
        return {}, ['Invalid or overlapping public receipt entries']
    combined = {**ledger['files'], **relinked}
    for name, entry in combined.items():
        if (not name or name in forbidden or name not in candidates
                or Path(name).is_absolute() or '..' in Path(name).parts
                or Path(name).as_posix() != name or chr(92) in name
                or not isinstance(entry, dict) or set(entry) != {'original', 'public'}
                or not all(valid_fingerprint(value) for value in entry.values())
                or entry['original']['sha256'] == entry['public']['sha256']):
            return {}, ['Invalid public redaction entry or excluded file']
    # This also checks files that have no historical run manifest or frozen inventory.
    public = {name: entry['public'] for name, entry in combined.items()}
    return ledger['files'], verify_hashes(root, public, candidates)


def verify_hashes(root, records, candidates=None, *, redactions=None):
    errors = []
    for name, record in records.items():
        if redactions and name in redactions:
            entry = redactions[name]
            # Both halves are mandatory. The historical manifest keeps its original
            # digest. Only the published file is checked against the public digest.
            original = entry['original']
            if (record['sha256'] != original['sha256'] or type(record['bytes']) is not int
                    or record['bytes'] != original['bytes']):
                errors.append(f'Original evidence differs from redaction ledger: {name}')
            record = entry['public']
        path = path_in_repo(root, name)
        if candidates is not None and name not in candidates:
            errors.append(f"Frozen evidence excluded from Git: {name}")
        if not path.is_file():
            errors.append(f"Missing evidence: {name}")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            errors.append(f"Changed evidence: {name}")
        elif path.stat().st_size != record["bytes"]:
            errors.append(f"Changed evidence size: {name}")
    return errors


def verify_paired_run(folder, model, run, manifest):
    """Check the historical runner's input-to-output keys without importing it."""
    directory = run['directory']
    settings = json.loads((folder / directory / 'settings.json').read_bytes())
    finished = json.loads((folder / directory / 'finished.json').read_bytes())
    checks = json.loads((folder / directory / 'checks.json').read_bytes())
    recorded = manifest['runs'][model]
    if (settings != recorded['settings'] or settings['model'][0] != run['model']
            or settings['freeze'] != manifest['sha256']['freeze.json']
            or finished != recorded['finished'] or not finished.get('end')
            or finished['sha256'] != manifest['sha256'][f'{directory}/records.jsonl']):
        return [f'Inconsistent paired run identity or completion: {directory}']

    inputs = (folder / f'{model}_inputs.jsonl').read_bytes().splitlines()
    outputs = (folder / directory / 'records.jsonl').read_bytes().splitlines()
    if (len(inputs) != run['inputs']
            or not (len(outputs) == run['records'] == finished['records'] == checks['verified_records'])):
        return [f'Inconsistent paired run counts: {directory}']
    conditions = ('clean', 'reference', 'mask', 'cue', 'control', 'noise', 'self')
    expected = {(r['id'], r['task'], r['pack'], r['kind'], condition)
                for r in map(json.loads, inputs)
                for condition in (conditions if r['probe'] else ('clean',))}
    actual = {(r['id'], r['task'], r['pack'], r['arm'], r['condition'])
              for r in map(json.loads, outputs)}
    if len(actual) != len(outputs) or actual != expected:
        return [f'Duplicate or mismatched paired record keys: {directory}']
    return []


def verify_paired_inventory(root, names, ids):
    errors = verify_hashes(root, {PAIRED_RECEIPT: PAIRED_PIN}, names)
    if errors:
        return errors
    receipt = json.loads((root / PAIRED_RECEIPT).read_bytes())
    if ((receipt['experiment_id'], receipt['run_id']) != PAIRED_ID
            or receipt['experiment_id'] not in ids or receipt['status'] != 'complete'
            or receipt['manifest']['path'] != PAIRED_MANIFEST):
        return [f'Invalid historical receipt identity or status: {PAIRED_RECEIPT}']
    errors = verify_hashes(root, {PAIRED_MANIFEST: receipt['manifest']}, names)
    if errors:
        return errors
    manifest = json.loads((root / PAIRED_MANIFEST).read_bytes())
    hashes = manifest['sha256']
    runs = receipt['runs']
    if (len(hashes) != 32 or hashes.keys() != receipt['file_bytes'].keys()
            or manifest['runs'].keys() != runs.keys() or set(runs) != {'qwen', 'yi'}
            or manifest['rows'] != sum(run['records'] for run in runs.values())):
        return [f'Inconsistent paired inventory: {PAIRED_MANIFEST}']
    records = {(PAIRED_DIR / name).as_posix(): {'sha256': digest, 'bytes': receipt['file_bytes'][name]}
               for name, digest in hashes.items()}
    errors = verify_hashes(root, records, names)
    if errors:
        return errors
    folder = root / PAIRED_DIR
    freeze = json.loads((folder / 'freeze.json').read_bytes())
    if (freeze['locked_utc'] != manifest['locked_utc'] or len(freeze['files']) != manifest['inputs_locked']
            or any(hashes.get(name) != digest for name, digest in freeze['files'].items())):
        errors.append(f'Inconsistent paired input lock: {PAIRED_DIR}/freeze.json')
    for model, run in runs.items():
        errors.extend(verify_paired_run(folder, model, run, manifest))
    return errors


def check_links(root, name, candidates, artifacts):
    errors = []
    content = (root / name).read_text(encoding="utf-8")
    content = re.sub(r"```.*?```", "", content, flags=re.S)
    # Root maintenance docs use inline Markdown links; historical docs are indexed,
    # not silently rewritten or claimed to have passed this limited link check.
    for match in re.finditer(r"\[[^\]\n]*\]\((<[^>]+>|[^)\n]+)\)", content):
        target = match.group(1).strip().strip("<>")
        parsed = urlsplit(target)
        if parsed.scheme or not parsed.path:
            continue
        path = ((root / name).parent / unquote(parsed.path)).resolve()
        if not path.is_relative_to(root.resolve()):
            errors.append(f"Nonportable link: {name} -> {target}")
            continue
        rel = path.relative_to(root.resolve()).as_posix()
        if rel in artifacts:
            continue  # Explicitly indexed local-only attachment, possibly absent in a clone.
        if rel not in candidates and not any(p.startswith(rel.rstrip('/') + '/') for p in candidates):
            errors.append(f"Link absent from Git contents: {name} -> {target}")
    return errors


def check(root, local_artifacts=False):
    errors, warnings = [], []
    paths = candidate_paths(root)
    names = set(paths)
    redactions, ledger_errors = read_redactions(root, names)
    errors.extend(ledger_errors)
    artifacts = json.loads((root / '.project/artifacts/local-artifacts.json').read_text(encoding='utf-8'))
    local_files = {x['path']: x for x in artifacts['files']}
    legacy_path = root / '.project/evidence/legacy-run-manifests.json'
    legacy_files = json.loads(legacy_path.read_text(encoding='utf-8'))['files'] if legacy_path.exists() else {}
    total = 0
    syntax_count = 0
    for name in paths:
        try:
            path = path_in_repo(root, name)
        except ValueError:
            errors.append(f"Path/symlink points outside repository: {name}")
            continue
        if path.is_symlink():
            errors.append(f"Symlink needs explicit portability review: {name}")
            continue
        if not path.is_file():
            errors.append(f"Tracked path missing from working tree: {name}")
            continue
        size = path.stat().st_size
        relative_parts = Path(name).parts
        total += size
        if size > 50 * 1024 * 1024:
            errors.append(f"File exceeds repository's 50 MiB policy: {name}")
            continue
        # Frozen model metadata is evidence; a folder name alone does not make it weights.
        frozen_model_metadata = (
            Path(name).parts[-4:-2] == ('frozen', 'models')
            and path.parent.name in {'base', 'instruct'}
            and path.name in {'identity.json', 'config.json', 'generation_config.json',
                              'tokenizer_config.json', 'model.safetensors.index.json'}
        )
        if path.suffix in {".pt", ".safetensors", ".gguf", ".pem", ".key"} or any(
            x in relative_parts for x in (".venv", "node_modules", "__pycache__", ".organization")
        ) or ('models' in relative_parts and not frozen_model_metadata) or (
            path.name.startswith('.env') and path.name != '.env.example'
        ):
            errors.append(f"Local-only file included in Git contents: {name}")
        data = path.read_bytes()
        # Never print matching credentials. Filename only, even on failure.
        if any(pattern.search(data) for pattern in SECRET_PATTERNS):
            errors.append(f"Possible credential/private key; inspect locally: {name}")
        if path.suffix == ".py":
            try:
                ast.parse(data, filename=name)
                syntax_count += 1
            except (SyntaxError, UnicodeError) as error:
                errors.append(f"Python syntax: {name}:{getattr(error, 'lineno', '?')}")

    registry = json.loads((root / '.project/experiments.json').read_text(encoding='utf-8'))
    ids = [x['id'] for x in registry['experiments']]
    visible_root = sorted(p.name for p in root.iterdir() if not p.name.startswith('.'))
    allowed_root = {'README.md', 'LICENSE', *(Path(x['path']).parts[0] for x in registry['experiments'])}
    for name in sorted(set(visible_root) - allowed_root):
        errors.append(f"Extra visible root entry; move shared maintenance into .project/: {name}")
    if len(ids) != len(set(ids)):
        errors.append('Duplicate experiment IDs')
    for item in registry['experiments']:
        for name in [item['readme'], item['report'], *item['status_sources']]:
            if name not in names:
                errors.append(f"Experiment index target missing from Git contents: {name}")

    # New runs use the new schema; legacy schemas and record IDs remain untouched.
    run_ids = set()
    paired_verified = False
    if PAIRED_MANIFEST not in names and (PAIRED_RECEIPT in names or (root / PAIRED_DIR).exists()):
        errors.append(f'Historical inventory missing from Git contents: {PAIRED_MANIFEST}')
    required = set(json.loads((root / '.project/templates/run-manifest.json').read_text(encoding='utf-8')))
    for name in paths:
        if name == '.project/templates/run-manifest.json' or not name.endswith('/run-manifest.json'):
            continue
        if name == PAIRED_MANIFEST:
            issues = verify_paired_inventory(root, names, ids)
            errors.extend(issues)
            paired_verified = not issues
            continue
        row = json.loads((root / name).read_text(encoding='utf-8'))
        if name in legacy_files:
            # Explicit, hash-pinned pre-existing runtime receipts use their own
            # format. Unknown/new malformed manifests still fail below.
            errors.extend(verify_hashes(root, {name: legacy_files[name]}, names, redactions=redactions))
            if row.get('schema_version') is not None or not isinstance(row.get('status'), str):
                errors.append(f'Unexpected legacy receipt schema: {name}')
            continue
        key = (row.get('experiment_id'), row.get('run_id'))
        if not required.issubset(row):
            errors.append(f"Missing run manifest fields: {name}")
        if key in run_ids or (PAIRED_MANIFEST in names and key == PAIRED_ID):
            errors.append(f"Duplicate run ID: {name}")
        run_ids.add(key)
        if key[0] not in ids or not key[1] or key[1] != Path(name).parent.name:
            errors.append(f"Invalid run identity: {name}")
        if row.get('status') not in {'planned', 'running', 'complete', 'failed', 'interrupted'}:
            errors.append(f"Invalid run status: {name}")
        if row.get('status') == 'complete' and not row.get('outputs'):
            errors.append(f"Completed run has no output inventory: {name}")
        for group in ('inputs', 'outputs'):
            records = {}
            for record in row.get(group, []):
                if not {'path', 'bytes', 'sha256'}.issubset(record):
                    errors.append(f"Incomplete {group} record: {name}")
                    continue
                indexed = local_files.get(record['path'])
                if indexed and not local_artifacts and not path_in_repo(root, record['path']).exists():
                    if (indexed['sha256'], indexed['bytes']) != (record['sha256'], record['bytes']):
                        errors.append(f"Run artifact differs from attachment index: {name}")
                    continue  # A normal clone intentionally omits indexed local attachments.
                records[record['path']] = record
            errors.extend(verify_hashes(root, records, redactions=redactions))

    frozen = json.loads((root / '.project/evidence/frozen-files.json').read_text(encoding='utf-8'))
    errors.extend(verify_hashes(root, frozen['files'], names, redactions=redactions))
    if local_artifacts:
        errors.extend(verify_hashes(root, local_files))
    else:
        warnings.append('Indexed local-only attachments (including private run files) are not checked unless --local-artifacts is supplied. A normal clone intentionally omits them.')
    if legacy_files:
        warnings.append(f'{len(legacy_files)} historical runtime receipts are checked against original fingerprints and any pinned public redactions; their format is not the new run-manifest schema. This does not validate their scientific results.')
    maintained_readmes = ['README.md', '.project/README_ZH.md', '.project/artifacts/README.md']
    maintained_readmes += [str(Path(item['readme']).with_name(name)) for item in registry['experiments']
                          for name in ('README.md', 'README_ZH.md')]
    maintained_readmes += [p for p in paths if Path(p).name in ('README.md', 'README_ZH.md')
                          and '<!-- directory-readme: v1 -->' in (root / p).read_text(encoding='utf-8')]
    docs = sorted(set([p for p in maintained_readmes if p in names] +
                      [p for p in paths if p.startswith('.project/docs/') and p.endswith('.md')]))
    for name in docs:
        errors.extend(check_links(root, name, names, local_files))
    return {
        'checked_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'FAIL' if errors else 'PASS',
        'scope': 'Current working tree: tracked plus untracked files admitted by project ignore rules. No model execution; no scientific or human-semantic validation.',
        'candidate_files': len(paths), 'candidate_bytes': total, 'python_syntax_files': syntax_count,
        'visible_root_entries': visible_root,
        'frozen_files_checked': len(frozen['files']), 'new_run_manifests': len(run_ids),
        'legacy_run_receipts_checked': len(legacy_files),
        'public_redactions_checked': len(redactions),
        'public_receipt_files_checked': len(json.loads((root / REDACTION_LEDGER).read_bytes()).get(
            'relinked_files', {})) if redactions and not ledger_errors else 0,
        'paired_senses_inventory_verified': paired_verified,
        'navigation_documents_checked': len(docs),
        'local_artifacts_checked': len(local_files) if local_artifacts else 0,
        'errors': errors, 'notes': warnings,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local-artifacts', action='store_true')
    parser.add_argument('--output', type=Path, help='Optional JSON audit output; use .organization/.')
    args = parser.parse_args()
    try:
        report = check(ROOT, args.local_artifacts)
    except (KeyError, ValueError, OSError, subprocess.CalledProcessError) as error:
        # Avoid echoing file contents that could contain sensitive values.
        raise SystemExit(f'Repository check could not complete: {type(error).__name__}') from None
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(bool(report['errors']))


if __name__ == '__main__':
    main()
