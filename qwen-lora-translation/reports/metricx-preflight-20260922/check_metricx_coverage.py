#!/usr/bin/env python3
"""Count full MetricX inputs from training-side references and saved rollouts."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil

os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
from transformers import AutoTokenizer
from sft_support import read_jsonl, sha, write_json


def main():
    root = Path(__file__).resolve().parents[1]
    output = root / 'reports/metricx-preflight-20260922'
    output.mkdir(exist_ok=True)
    if (output / 'coverage.json').exists():
        raise ValueError('Do not overwrite completed coverage audit')
    tokenizer = AutoTokenizer.from_pretrained(str(Path.home() / 'Models/metrics/mt5-xl-tokenizer'), local_files_only=True, use_fast=True)
    rows, files = [], []

    def add(source, reference, hypothesis, provenance):
        text = f'source: {source} candidate: {hypothesis} reference: {reference}'
        ids = tokenizer.encode(text, add_special_tokens=True, truncation=False)
        if not ids or ids[-1] != tokenizer.eos_token_id:
            raise ValueError('Expected the official final EOS before removal')
        rows.append({**provenance, 'formatted_tokens_including_eos': len(ids), 'model_tokens': len(ids)-1, 'overflow': len(ids) > 1536})

    path = root / 'data/prepared/ek2-real-v0.1/canonical/train_grpo.jsonl'
    for row in read_jsonl(path):
        add(row['source'], row['target'], row['target'], {'scope': 'train_reference_as_hypothesis', 'file': str(path.relative_to(root)), 'segment_id': row['segment_id']})
    files.append({'path': str(path.relative_to(root)), 'sha256': sha(path)})
    for path in sorted((root/'runs').glob('*grpo*/outputs/rollouts.local.jsonl')):
        files.append({'path': str(path.relative_to(root)), 'sha256': sha(path)})
        for group in read_jsonl(path):
            for i, candidate in enumerate(group['candidates']):
                add(group['source'], group['reference'], candidate['raw_text'].strip(), {'scope': 'saved_training_candidate', 'file': str(path.relative_to(root)), 'step': group['step'], 'segment_id': group['segment_id'], 'candidate_index': i})
    maximum = max(rows, key=lambda r: r['formatted_tokens_including_eos'])
    counts = {scope: sum(r['scope']==scope for r in rows) for scope in sorted({r['scope'] for r in rows})}
    write_json(output/'coverage-details.json', rows)
    result = {'utc': datetime.now(timezone.utc).isoformat(), 'status': 'PASS_SAVED_INPUTS_ONLY' if not any(r['overflow'] for r in rows) else 'CAPACITY_INSUFFICIENT', 'tokenizer_class': type(tokenizer).__name__, 'tokenizer_receipt_sha256': sha(root/'resources/metricx_tokenizer_20260922.local.json'), 'limit_including_eos': 1536, 'counts': counts, 'overflow_count': sum(r['overflow'] for r in rows), 'maximum': maximum, 'files': files, 'truncation': False, 'test_or_challenge_read': False, 'limitations': ['Original failing step216 candidate was not saved and is not covered', 'Saved candidates include overlap between runs; counts are not independent examples', 'Coverage does not prove correctness of scores or bound all future generated candidates']}
    shutil.copyfile(__file__, output/'check_metricx_coverage.py')
    write_json(output/'coverage.json', result)
    print(json.dumps({k: result[k] for k in ['status','counts','overflow_count','maximum']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
