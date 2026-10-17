#!/usr/bin/env python3
"""Fetch only pinned MetricX resources, with explicit token/weight stages."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import urllib.request

from huggingface_hub import HfApi, hf_hub_download

MODEL_REV = 'febb720e29a059df2e8af3ffd71dcdc9e0a24910'
TOKENIZER_REV = '63fc6450d80515b48e026b69ef2fbbd426433e84'
CODE_REV = 'fc4978eb064670f7cc33e93ea4f52d38396b8ae6'


def digest(path, kind='sha256'):
    h = hashlib.new(kind)
    if kind == 'sha1':
        h.update(f'blob {path.stat().st_size}\0'.encode())
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=['tokenizer', 'weights'], required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    model_root = Path(os.environ.get('LOCAL_MODEL_ROOT', Path.home() / 'Models')) / 'metrics'
    receipt = root / f'resources/metricx_{args.stage}_20260922.local.json'
    if receipt.exists():
        raise ValueError('Receipt already exists; retain the completed download evidence')
    if args.stage == 'weights':
        coverage = json.loads((root / 'reports/metricx-preflight-20260922/coverage.json').read_text())
        if coverage['overflow_count']:
            raise ValueError('Known inputs exceed MetricX capacity; review before downloading weights')
        repo, revision, folder, names = 'google/metricx-24-hybrid-large-v2p6-bfloat16', MODEL_REV, 'metricx-24-large-bf16', {'config.json', 'pytorch_model.bin', 'README.md'}
    else:
        repo, revision, folder, names = 'google/mt5-xl', TOKENIZER_REV, 'mt5-xl-tokenizer', {'config.json', 'special_tokens_map.json', 'spiece.model', 'tokenizer_config.json'}
    api = HfApi()
    info = api.model_info(repo, revision=revision, files_metadata=True, token=False)
    records = []
    for item in info.siblings:
        if item.rfilename not in names:
            continue
        print(json.dumps({'download': item.rfilename, 'bytes': item.size, 'revision': info.sha}), flush=True)
        p = Path(hf_hub_download(repo, item.rfilename, revision=revision, local_dir=model_root / folder, token=False))
        expected = item.lfs.sha256 if item.lfs else item.blob_id
        if digest(p, 'sha256' if item.lfs else 'sha1') != expected or p.stat().st_size != item.size:
            raise ValueError('Download integrity failed: ' + item.rfilename)
        records.append({'repo': repo, 'revision': revision, 'file': item.rfilename, 'path': str(p), 'bytes': item.size, 'sha256': digest(p), 'verified_remote_digest': expected})
    if args.stage == 'tokenizer':
        destination = model_root / 'metricx-code' / CODE_REV
        destination.mkdir(parents=True, exist_ok=True)
        for name in ['metricx24/models.py', 'metricx24/predict.py', 'LICENSE', 'README.md', 'requirements.txt']:
            p = destination / name
            p.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(f'https://raw.githubusercontent.com/google-research/metricx/{CODE_REV}/{name}', timeout=60) as response:
                data = response.read()
            if p.exists() and p.read_bytes() != data:
                raise ValueError('Pinned source changed locally')
            p.write_bytes(data)
            records.append({'repo': 'google-research/metricx', 'revision': CODE_REV, 'file': name, 'path': str(p), 'bytes': len(data), 'sha256': digest(p)})
    receipt.write_text(json.dumps({'utc': datetime.now(timezone.utc).isoformat(), 'stage': args.stage, 'files': records, 'total_bytes': sum(r['bytes'] for r in records), 'mt5_initial_weights': 'NOT_DOWNLOADED'}, indent=2) + '\n')
    print(json.dumps({'status': 'HASH_VERIFIED', 'receipt': str(receipt), 'total_bytes': sum(r['bytes'] for r in records)}), flush=True)


if __name__ == '__main__':
    main()
