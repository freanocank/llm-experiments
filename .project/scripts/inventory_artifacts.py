#!/usr/bin/env python3
"""Create a new hash index of excluded research attachments; never overwrite."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {'.git', '.organization', '.venv', 'venv', 'models', 'node_modules', '__pycache__',
             'evidence_package_unpacked_20260919', 'validation-libs'}
KINDS = {'.pt': 'tensor', '.npz': 'numpy_tensor', '.npy': 'numpy_tensor',
         '.zip': 'archive', '.safetensors': 'adapter_weights', '.xlsx': 'workbook'}


def excluded_manifest_files(root, admitted, skip_prefixes, known):
    """Index exact excluded references without exposing their private contents."""
    additions = {}
    for name in sorted(admitted):
        if not name.endswith('/run-manifest.json') or any(name.startswith(p.rstrip('/') + '/') for p in skip_prefixes):
            continue
        manifest = json.loads((root / name).read_text(encoding='utf-8'))
        if manifest.get('schema_version') != 1:
            continue
        for item in manifest.get('inputs', []) + manifest.get('outputs', []):
            if not isinstance(item, dict) or not {'path', 'bytes', 'sha256'}.issubset(item):
                continue
            rel = item['path']
            if rel in admitted or any(rel == p.rstrip('/') or rel.startswith(p.rstrip('/') + '/') for p in skip_prefixes):
                continue
            existing = known.get(rel) or additions.get(rel)
            if existing:
                if (existing['bytes'], existing['sha256']) != (item['bytes'], item['sha256']):
                    raise RuntimeError(f'Conflicting attachment identity in manifest: {rel}')
                continue
            path = root / rel
            if Path(rel).is_absolute() or not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
                raise RuntimeError(f'Excluded reference is not a local repository file: {rel}')
            digest = hashlib.sha256()
            before = path.stat()
            with path.open('rb') as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(chunk)
            after = path.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise RuntimeError(f'Excluded reference changed while hashing: {rel}')
            if (before.st_size, digest.hexdigest()) != (item['bytes'], item['sha256']):
                raise RuntimeError(f'Excluded reference differs from frozen manifest: {rel}')
            additions[rel] = {'path': rel, 'bytes': before.st_size, 'sha256': digest.hexdigest(),
                              'kind': 'excluded_run_file', 'availability': 'local_only',
                              'download_url': None, 'provenance_manifest': name}
    return list(additions.values())


def collect(root, skip_prefixes):
    result = subprocess.run(['git', '-c', 'core.excludesFile=/dev/null', 'ls-files',
                             '--cached', '--others', '--exclude-standard', '-z'],
                            cwd=root, check=True, capture_output=True)
    admitted = {x.decode() for x in result.stdout.split(b'\0') if x}
    rows = []
    for parent, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith('.venv-')
                   and not (Path(parent) / d).is_symlink()]
        for name in sorted(names):
            path = Path(parent) / name
            rel = path.relative_to(root).as_posix()
            if path.suffix not in KINDS or path.is_symlink() or rel in admitted:
                continue
            if path.suffix == '.safetensors' and 'adapters' not in path.relative_to(root).parts:
                continue
            if any(rel == p.rstrip('/') or rel.startswith(p.rstrip('/') + '/') for p in skip_prefixes):
                continue
            before = path.stat()
            digest = hashlib.sha256()
            with path.open('rb') as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b''):
                    digest.update(chunk)
            after = path.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise RuntimeError(f'Artifact changed during hashing; exclude running batch: {rel}')
            kind = 'optimizer_tensor' if path.name == 'optimizer.safetensors' else KINDS[path.suffix]
            rows.append({'path': rel, 'bytes': before.st_size, 'sha256': digest.hexdigest(),
                         'kind': kind,
                         'availability': 'local_only', 'download_url': None})
    rows += excluded_manifest_files(root, admitted, skip_prefixes, {r['path']: r for r in rows})
    return {'schema_version': 1, 'captured_utc': datetime.now(timezone.utc).isoformat(),
            'scope': 'Git-excluded tensors, ZIPs, adapter weights, private review workbooks and exact excluded run-manifest references. Base model weights outside the repository, duplicate unpacked packages and caches are not indexed. No download is implied.',
            'excluded_running_prefixes': skip_prefixes,
            'files': sorted(rows, key=lambda x: x['path'])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='Use a new filename for each snapshot.')
    parser.add_argument('--skip-prefix', action='append', default=[], help='Repo-relative directory still being written.')
    args = parser.parse_args()
    if args.output.exists():
        parser.exit(2, 'Refusing to overwrite an existing artifact index.\n')
    report = collect(ROOT, args.skip_prefix)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    print(json.dumps({'files': len(report['files']), 'bytes': sum(x['bytes'] for x in report['files']),
                      'output': str(args.output)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
