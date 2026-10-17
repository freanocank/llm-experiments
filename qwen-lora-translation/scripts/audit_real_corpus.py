#!/usr/bin/env python3
"""Verify a prepared EK2 data package, optionally seal a new pending package.

Checks data integrity and split/export contracts. Does not score translation
quality, load model weights, call APIs, or run training.
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import zipfile

from corpus_rules import family_text, normalized


SPLITS = ('train_sft', 'train_grpo', 'valid', 'test', 'challenge')


def read_jsonl(path):
    return [json.loads(line) for line in path.open(encoding='utf-8')]


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def run(args):
    root = args.package
    summary = json.loads((root/'summary.json').read_text())
    manifest = json.loads((root/'manifest.json').read_text())
    if args.freeze and manifest['status'] != 'PREPARED_PENDING_FINAL_AUDIT':
        raise ValueError('Only a new pending package can be sealed; never rewrite sealed evidence.')
    checks = {}
    errors = []

    def check(name, ok):
        checks[name] = bool(ok)
        if not ok:
            errors.append(name)

    entries = manifest['files']
    check('manifest_paths_unique', len({e['path'] for e in entries}) == len(entries))
    check('manifest_exact_file_inventory', {e['path'] for e in entries} == {
        p.relative_to(root).as_posix() for p in root.rglob('*')
        if p.is_file() and p.name != 'manifest.json'})
    check('manifest_hashes', all((root/e['path']).is_file()
          and (root/e['path']).stat().st_size == e['bytes']
          and sha(root/e['path']) == e['sha256'] for e in entries))
    candidate = read_jsonl(args.input)
    original = {r['segment_id']: r for r in candidate}
    rows = read_jsonl(root/'annotations.jsonl')
    by_id = {r['segment_id']: r for r in rows}
    check('input_hash_matches_preparation', sha(args.input) == summary['source_assets'][0]['sha256'])
    check('all_original_ids_once', len(original) == len(candidate) == len(rows) == len(by_id)
          and set(original) == set(by_id))
    check('original_fields_preserved_except_assigned_context_and_split', all(
        all(by_id[sid].get(k) == v for k, v in row.items() if k not in ('context', 'split'))
        for sid, row in original.items()))
    check('all_real_data', all(r['synthetic'] is False for r in rows))
    check('no_independent_review_claim', all(r['independent_human_review'] is False for r in rows))
    splits = {name: read_jsonl(root/f'canonical/{name}.jsonl') for name in SPLITS}
    active = [r for name in SPLITS for r in splits[name]]
    active_ids = [r['segment_id'] for r in active]
    check('active_ids_disjoint', len(active_ids) == len(set(active_ids)))
    check('row_conservation', len(rows) == len(active) + summary['hold_pairs'] + summary['reserve_pairs'])
    check('all_decisions_accounted_for', Counter(r['split'] for r in rows) ==
          Counter({**{k: len(v) for k, v in splits.items()},
                   'hold': summary['hold_pairs'], 'reserve': summary['reserve_pairs']}))
    group_splits, exact_splits, family_splits = defaultdict(set), defaultdict(set), defaultdict(set)
    partitions = defaultdict(set)
    for r in rows:
        partitions[r['leakage_group_id']].add(r['group_partition'])
    for name, selected in splits.items():
        check(name+'_canonical_identity', all(r == by_id[r['segment_id']] and r['split'] == name for r in selected))
        check(name+'_no_hold_rows', all(not r['selection_reasons'] for r in selected))
        check(name+'_counts_match', len(selected) == summary['splits'][name]['rows'])
        check(name+'_ids_export', read_jsonl(root/f'ids/{name}.jsonl') == [
            {'segment_id': r['segment_id'], 'leakage_group_id': r['leakage_group_id']} for r in selected])
        for r in selected:
            group_splits[r['leakage_group_id']].add(name)
            exact_splits[normalized(r['source'])].add(name)
            family_splits[family_text(r['source'])].add(name)
    check('groups_disjoint', all(len(v) == 1 for v in group_splits.values()))
    check('whole_eligible_group_assignment', all(len(v) == 1 for v in partitions.values()) and all(
        r['split'] == ('hold' if r['selection_reasons'] else r['group_partition']) for r in rows))
    check('exact_sources_disjoint', all(len(v) == 1 for v in exact_splits.values()))
    check('masked_templates_disjoint', all(len(v) == 1 for k, v in family_splits.items() if k))
    edges = read_jsonl(root/'group_edges.jsonl')
    check('all_recorded_edges_within_groups', all(
        by_id[e['a']]['leakage_group_id'] == by_id[e['b']]['leakage_group_id'] for e in edges))
    check('test_and_valid_at_least_twenty_groups', all(summary['splits'][s]['groups'] >= 20 for s in ('test', 'valid')))
    check('test_and_valid_have_each_stratum', all(all(summary['splits'][s]['strata'].get(k, 0) > 0
        for k in summary['selection']['stratum_target']) for s in ('test', 'valid')))
    script_entries = json.loads((root/'source_script_manifest.json').read_text())
    with zipfile.ZipFile(root/'source_scripts.zip') as z:
        check('script_snapshot_inventory', len(z.namelist()) == len(script_entries)
              and set(z.namelist()) == {e['path'] for e in script_entries})
        check('script_snapshot_hashes', all(hashlib.sha256(z.read(e['path'])).hexdigest() == e['sha256'] for e in script_entries))
    template = json.loads((root/'prompt.json').read_text())

    def expected_messages(r):
        values = {'module': r['module'], 'context': r['context'], 'source': r['source']}
        body = re.sub(r'\$\{(module|context|source)\}', lambda m: values[m[1]], template['user_template'])
        return [{'role': 'system', 'content': template['system']}, {'role': 'user', 'content': body}]

    for export_name, split in [('train', 'train_sft'), ('valid', 'valid')]:
        actual = read_jsonl(root/f'training/sft/{export_name}.jsonl')
        expected = [{'messages': expected_messages(r)+[{'role': 'assistant', 'content': r['target']}]} for r in splits[split]]
        check('sft_'+export_name+'_messages_contract', actual == expected)
    for export_name, split in [('train', 'train_grpo'), ('valid', 'valid')]:
        actual = read_jsonl(root/f'training/grpo/{export_name}.jsonl')
        expected = [{'segment_id': r['segment_id'], 'source': r['source'], 'prompt': expected_messages(r), 'reference': r['target']} for r in splits[split]]
        check('grpo_'+export_name+'_reward_reference_separate', actual == expected)
    for split in ('test', 'challenge'):
        inputs = read_jsonl(root/f'evaluation/{split}.inputs.jsonl')
        references = read_jsonl(root/f'evaluation/{split}.references.jsonl')
        check(split+'_paired_ids', [r['segment_id'] for r in inputs] ==
              [r['segment_id'] for r in references] == [r['segment_id'] for r in splits[split]])
        check(split+'_input_contract_no_reference_fields', all(set(r) == {
              'segment_id','leakage_group_id','source','module','context','messages'} for r in inputs))
        check(split+'_source_only_prompt', all(r['messages'] == expected_messages(by_id[r['segment_id']]) for r in inputs))
        check(split+'_reference_preserved', all(r['reference'] == by_id[r['segment_id']]['target'] for r in references))
    check('no_chinese_added_context', all(not re.search(r'[\u3400-\u4dbf\u4e00-\u9fff]', r['context']) for r in active))
    check('complete_sequences_fit_without_truncation', all(
        r['tokens']['prefix_matches'] and 0 < r['tokens']['supervised'] and
        r['tokens']['complete'] <= summary['tokenizer']['complete_length_limit'] for r in active))
    check('references_fit_512_output_token_proposal', all(r['tokens']['supervised'] <= 512 for r in active))
    check('tokenizer_files_unchanged', sha(args.tokenizer/'tokenizer.json') == summary['tokenizer']['tokenizer_sha256']
          and sha(args.tokenizer/'tokenizer_config.json') == summary['tokenizer']['config_sha256'])
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(str(args.tokenizer), local_files_only=True, trust_remote_code=False)
    samples = [r for name in SPLITS for r in sorted(splits[name], key=lambda r: sha_text(r['segment_id']))[:3]]
    for r in samples:
        messages = expected_messages(r)
        prefix = tokenizer.apply_chat_template(messages, tokenize=True, return_dict=False, add_generation_prompt=True, **template['chat_template_kwargs'])
        complete = tokenizer.apply_chat_template(messages+[{'role':'assistant','content':r['target']}], tokenize=True, return_dict=False, add_generation_prompt=False, **template['chat_template_kwargs'])
        check('retokenize_'+r['segment_id'], r['tokens'] == {
            'prefix': len(prefix), 'complete': len(complete), 'supervised': len(complete)-len(prefix),
            'prefix_matches': complete[:len(prefix)] == prefix})
    result = {'status': 'PASS' if not errors else 'FAIL', 'created_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
              'dataset_version': summary['dataset_version'], 'checks': checks, 'errors': errors,
              'all_input_pairs_checked': len(rows), 'selected_pairs_checked': len(active),
              'tokenizer_rows_recomputed': len(samples), 'auditor_sha256': sha(Path(__file__)),
              'scope': 'Data integrity, recorded grouping and serialization only. Semantic correctness, all possible leakage, trainer loss masking and model performance are not certified.'}
    if args.freeze and not errors:
        if (root/'audit.json').exists():
            raise ValueError('Audit already exists; refusing to overwrite evidence.')
        write_json(root/'audit.json', result)
        manifest['status'] = 'FROZEN_AUTOMATIC_CURATION_AUDIT_PASS'
        manifest['files'].append({'path':'audit.json','bytes':(root/'audit.json').stat().st_size,'sha256':sha(root/'audit.json')})
        manifest['files'].sort(key=lambda r: r['path'])
        write_json(root/'manifest.json', manifest)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)


def sha_text(value):
    return hashlib.sha256(value.encode()).hexdigest()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--input', type=Path, required=True)
    p.add_argument('--tokenizer', type=Path, required=True)
    p.add_argument('--freeze', action='store_true')
    run(p.parse_args())
