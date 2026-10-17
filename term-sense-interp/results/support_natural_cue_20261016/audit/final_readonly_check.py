"""Read-only closeout of the four completed batches; never rerun inference/receipts."""
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
TAGS = {
    'support_input_paths_20261016': (245, 3480),
    'support_sentence_mediation_20261016': (191, 6716),
    'support_cue_mediation_20261016': (219, 7115),
    'support_natural_cue_20261016': (200, 2857),
}
OUTPUT = HERE / 'evidence/final_audit.json'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for data in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            h.update(data)
    return h.hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def main():
    checks, batches, source_receipts, pids, all_rows = [], [], {}, [], {}

    def check(name, passed, **extra):
        checks.append(dict(check=name, passed=bool(passed), **extra))

    for tag, (expected, expected_checks) in TAGS.items():
        folder = ROOT / 'results' / tag
        run = folder / 'runs/qwen7b_base_plain'
        design = json.loads((folder / 'frozen/design.json').read_text())
        frozen = read(folder / 'frozen/records.jsonl')
        rows = read(run / 'records.jsonl')
        indexed = {r['record_id']: r for r in rows}
        all_rows[tag] = indexed
        manifest = json.loads((run / 'records.run.json').read_text())
        ident = manifest['identity']
        status = json.loads((folder / 'status.json').read_text())
        receipt = json.loads((folder / 'evidence/independent_verification.json').read_text())
        summary = json.loads((folder / 'analysis/summary.json').read_text())
        pids.append(status['pid'])
        check(tag + ':complete', status['status'] == manifest['status'] == 'complete'
              and status['completed_units'] == manifest['completed_units'] == expected
              and status['expected_units'] == manifest['expected_units'] == expected)
        check(tag + ':exact_keys', len(rows) == len(indexed) == len(frozen) == expected
              and set(indexed) == {r['record_id'] for r in frozen}
              == {r[0] for r in ident['expected_keys']})
        check(tag + ':manifest_signature', digest(ident) == manifest['signature'])
        check(tag + ':frozen_digest', digest(frozen) == ident['records_sha256'])
        check(tag + ':design_binding', ident['settings']['design_sha256'] == sha(folder / 'frozen/design.json'))
        check(tag + ':existing_verification', receipt['status'] == 'passed'
              and receipt['passed'] == receipt['total'] == expected_checks
              and len(receipt['checks']) == expected_checks
              and all(r['passed'] for r in receipt['checks']))
        check(tag + ':summary_binding', summary['raw_records_sha256'] == sha(run / 'records.jsonl')
              and summary['generations'] == expected and summary['verification']['status'] == 'passed')
        for category, base in [('source', ROOT), ('data', folder / 'frozen'), ('code', folder / 'code')]:
            for name, expected_sha in design[category + '_sha256'].items():
                check(tag + ':' + category + ':' + name, sha(base / name) == expected_sha)
        for name, expected_sha in ident['sources_sha256'].items():
            check(tag + ':manifest_code:' + name, sha(folder / 'code' / name) == expected_sha)
        for name, expected_sha in ident['settings'].get('helper_sha256', {}).items():
            check(tag + ':helper:' + name, sha(ROOT / 'scripts' / name) == expected_sha)
        for name, expected_sha in ident['settings'].get('implementation_sha256', {}).items():
            check(tag + ':implementation:' + name, sha(name) == expected_sha)
        model = Path(ident['model_path'])
        for name, expected_sha in ident['model_config_tokenizer_sha256'].items():
            check(tag + ':model_small:' + name, sha(model / name) == expected_sha)
        for name, expected_stat in ident['weight_file_stats'].items():
            file = model / name
            st = file.stat()
            check(tag + ':weight_identity:' + name,
                  [str(file.resolve()), st.st_size, st.st_mtime_ns] == expected_stat)
        for spec in frozen:
            row = indexed[spec['record_id']]
            check(tag + ':row:' + spec['record_id'], all(row[k] == v for k, v in spec.items())
                  and sha(run / 'tensors' / (row['record_id'] + '.pt')) == row['tensor_sha256']
                  and 1 <= len(row['generated_token_ids']) <= 8
                  and row['generated_token_ids'][0] == row['first']['selected_token_id']
                  and row['first']['margin'] == row['first']['gaming_logit'] - row['first']['everyday_logit'])
        source_receipts[tag] = sha(folder / 'evidence/independent_verification.json')
        batches.append(dict(tag=tag, generations=len(rows), prior_program_checks=expected_checks,
                            raw_records_sha256=sha(run / 'records.jsonl'),
                            design_sha256=sha(folder / 'frozen/design.json'),
                            manifest_sha256=sha(run / 'records.run.json')))

    natural = all_rows['support_natural_cue_20261016']
    reverse = [natural[f'natural_b{i:02d}_reverse'] for i in range(1, 29)]
    flipped = [r['block'] for r in reverse if r['first']['selected_token'] == '支持']
    random = [natural[f'natural_b{i:02d}_random{j}'] for i in range(1, 29) for j in range(4)]
    check('report:reverse_13_layers', flipped == list(range(6, 18)) + [19])
    check('report:random_counts', sum(r['first']['selected_token'] == '支持' for r in random) == 1
          and sum(r['first']['selected_token'] == '辅助' for r in random) == 111)
    check('report:reverse_below_all_four', all(natural[f'natural_b{i:02d}_reverse']['first']['margin']
          < min(natural[f'natural_b{i:02d}_random{j}']['first']['margin'] for j in range(4)) for i in flipped))
    check('report:ties', natural['natural_b06_reverse']['first']['margin'] == 0
          and natural['natural_b11_random2']['first']['margin'] == 0)
    check('report:forward_no_aux', all(natural[f'natural_b{i:02d}_forward']['first']['selected_token'] != '辅助'
          for i in range(1, 29)) and natural['natural_b13_forward']['first']['selected_token'] == '支援')
    cue = all_rows['support_cue_mediation_20261016']
    successful = {r['group_mask'] for r in cue.values() if r['mode'] == 'replay'
                  and r['kind'] == 'rescue_B' and r['first']['selected_token'] == '辅助'}
    check('report:two_word_combinations', successful == {'1101', '1111'})
    check('report:generation_count', sum(b['generations'] for b in batches) == 855)
    check('report:prior_program_check_count', sum(b['prior_program_checks'] for b in batches) == 20168)

    cache_folder = ROOT / 'results/support_sentence_mediation_20261016/audit'
    cache_rows = read(cache_folder / 'cache_prefills.jsonl')
    cache_manifest = json.loads((cache_folder / 'cache_prefills.run.json').read_text())
    cache_status = json.loads((cache_folder / 'cache_status.json').read_text())
    cache_receipt_path = cache_folder.parent / 'evidence/prefill_cache_audit.json'
    cache_receipt = json.loads(cache_receipt_path.read_text())
    ci = cache_manifest['identity']
    check('cache:complete', cache_manifest['status'] == cache_status['status'] == 'complete'
          and cache_manifest['completed_units'] == cache_manifest['expected_units'] == 5
          and len(cache_rows) == 5 and cache_status['generated_tokens'] == 0
          and cache_receipt['status'] == 'passed')
    check('cache:identity', digest(ci) == cache_manifest['signature']
          and {r['record_id'] for r in cache_rows} == {k[0] for k in ci['expected_keys']})
    check('cache:raw_binding', sha(cache_folder / 'cache_prefills.jsonl') == cache_receipt['raw_records_sha256'])
    for name, expected_sha in ci['sources_sha256'].items():
        check('cache:code:' + name, sha(cache_folder / name) == expected_sha)
    check('cache:source_design', ci['settings']['frozen_design_sha256']
          == sha(cache_folder.parent / 'frozen/design.json'))
    check('cache:source_records', ci['settings']['main_records_sha256']
          == sha(cache_folder.parent / 'runs/qwen7b_base_plain/records.jsonl'))
    for name, expected_sha in ci['settings']['source_tensor_sha256'].items():
        source_path = cache_folder.parent / 'runs/qwen7b_base_plain/tensors' / ('baseline_' + name + '.pt')
        check('cache:source_tensor:' + name, sha(source_path) == expected_sha)
    cache_bank = {}
    for row in cache_rows:
        name = row['record_id']
        path = cache_folder / (name + '.pt')
        check('cache:tensor:' + name, sha(path) == row['capture_sha256']
              and row['generated_tokens'] == 0 and row['cache_layers'] == 28
              and row['cache_lengths'] == [177] * 28)
        cache_bank[name] = torch.load(path, weights_only=True, map_location='cpu')
        check('cache:shape:' + name, set(cache_bank[name]['cache']) == set(range(1, 29))
              and all(t.shape[-2] == 177 for layer in cache_bank[name]['cache'].values() for t in layer.values()))
    for left, right in [('span28_forward', 'native_A'), ('span28_reverse', 'native_B'), ('full_B_restore', 'native_B')]:
        a, b = cache_bank[left], cache_bank[right]
        check('cache:equal:' + left, torch.equal(a['final_norm'], b['final_norm'])
              and all(torch.equal(a['cache'][i][k], b['cache'][i][k])
                      for i in range(1, 29) for k in ['key', 'value']))

    documents = [HERE / 'REPORT.md'] + [ROOT / 'results' / tag / 'README.md' for tag in TAGS]
    for document in documents:
        for link in re.findall(r'\]\(([^)]+)\)', document.read_text()):
            if '://' in link or link.startswith('#'):
                continue
            target = (document.parent / link.split('#')[0]).resolve()
            check('link:' + str(document.relative_to(ROOT)) + ':' + link,
                  target.exists() or target == OUTPUT.resolve())
    for file in [HERE / 'REPORT.md', HERE / 'analysis/causal_path_overview.png',
                 HERE / 'analysis/causal_path_overview.svg']:
        check('artifact:' + file.name, file.is_file() and file.stat().st_size > 100)
    process = subprocess.run(['ps', '-p', ','.join(map(str, pids)), '-o', 'pid=,command='],
                             capture_output=True, text=True, check=False)
    active = [line for line in process.stdout.splitlines()
              if 'support_' in line and ('run.py' in line or 'cache_check.py' in line)]
    check('no_active_owned_inference', not active, observed_processes=process.stdout.strip())

    # Existing evidence is only read. This check writes one new, separate receipt.
    check('existing_receipts_unchanged', all(sha(ROOT / 'results' / tag / 'evidence/independent_verification.json')
          == expected for tag, expected in source_receipts.items()))
    result = dict(status='passed' if all(c['passed'] for c in checks) else 'failed',
                  checked_utc=datetime.now(timezone.utc).isoformat(),
                  scope='Read-only files/identities/results/cache check; no model inference or old receipt rewrite.',
                  generation_units=855, technical_prefills=5, technical_generated_tokens=0,
                  prior_program_checks=20168, passed=sum(c['passed'] for c in checks), total=len(checks),
                  batches=batches, checks=checks,
                  artifacts={str(p.relative_to(HERE)): sha(p) for p in
                             [HERE / 'REPORT.md', HERE / 'analysis/causal_path_overview.png',
                              HERE / 'analysis/causal_path_overview.svg']},
                  audit_script_sha256=sha(Path(__file__)))
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ['status', 'generation_units', 'technical_prefills', 'passed', 'total']}))
    if result['status'] != 'passed':
        print(json.dumps([c for c in checks if not c['passed']], ensure_ascii=False))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
