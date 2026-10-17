"""Read-only raw-token and hash verification, independent of decoding/scoring."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
import hashlib
import json
from deployment_priority_support_20261009 import *
from transformers import AutoTokenizer
from sft_support import serialize_data

cfg = read(PROTOCOL)
check_frozen()
run = ROOT/cfg['arms']['dpo']['run']
manifest = read(run/'run-manifest.json')
assert manifest['status'] == 'complete' and manifest['training_updates'] == 44
verify(manifest['files'])
for cp in read(run/'outputs/result.json')['checkpoints']:
    verify(cp['files'])
audit = read(REPORT/'independent-audit.json')
assert audit['status'] == 'PASS'
verify([audit['summary']])
tok = AutoTokenizer.from_pretrained(cfg['base_model'], local_files_only=True, trust_remote_code=False)
gen = ROOT/cfg['generation_run']
checks = []
for split, n in [('dev200', 200), ('regression300', 300)]:
    if split == 'dev200':
        valid = serialize_data(PACKAGE, tok, 'valid')
        prompts = [{'segment_id':r['segment_id'], 'group_id':r['group_id'], 'tokens':r['tokens'][:r['prefix']]} for r in valid]
    else:
        prompts = read_jsonl(ROOT/cfg['regression_prompts'])
    metadata = read(gen/f'inputs/{split}__dpo_044.json')
    assert hashlib.sha256(json.dumps(prompts, sort_keys=True).encode()).hexdigest() == metadata['prompts_sha256']
    p = generation_path('dpo', 44, split)
    verify(read(p.with_suffix('.complete.json'))['files'])
    verify(read(REPORT/f'{split}.analysis-manifest.json')['files'])
    raw, comparison = read_jsonl(p), read(REPORT/f'{split}.comparison.json')
    scores = read(REPORT/f'{split}__priority61_dpo.scores.json')
    assert len(raw) == len(comparison) == len(scores) == len(prompts) == n
    for x, row, score, prompt in zip(raw, comparison, scores, prompts):
        assert x['segment_id'] == row['segment_id'] == score['segment_id'] == prompt['segment_id']
        assert x['group_id'] == row['group_id'] == prompt['group_id']
        assert tok.decode(x['generated_token_ids'], skip_special_tokens=False) == x['raw_text']
        assert x['raw_text'].strip() == row['translations']['priority61_dpo']
        assert x['output_tokens'] == len(x['generated_token_ids']) <= 512
        assert x['stop_reason'] == 'eos' and x['stop_token_id'] in [248044,248046]
        assert not x['failure_traceback'] and x['raw_text'].strip()
        assert score['COMET'] == row['COMET']['priority61_dpo']
    checks.append({'split':split, 'rows':n, 'raw':item(p), 'full_token_decoding_prompt_hash_stop_and_score_links':'PASS'})
save(REPORT/'raw-token-readback.json', {'status':'PASS', 'utc':utc(), 'checks':checks, 'actual_token_decodings':500, 'new_scoring_or_generation_calls':0, 'generator':item(Path(__file__))}, exclusive=True)

diag = ROOT/'reports/deployment-priority-greedy-diagnostic-20261009'
plan, complete = read(diag/'plan.json'), read(diag/'generation-complete.json')
verify(plan['inputs']);verify(complete['files'])
raw, prompts = read_jsonl(diag/'generated-candidates.jsonl'), read_jsonl(Path(plan['prompts']))
assert len(raw) == len(prompts) == 27
for x, p in zip(raw, prompts):
    assert x['segment_id'] == p['segment_id'] and x['group_id'] == p['group_id']
    assert tok.apply_chat_template(p['messages'], tokenize=True, return_dict=False, add_generation_prompt=True, **plan['chat_template_kwargs']) == p['tokens']
    assert tok.decode(x['generated_token_ids'], skip_special_tokens=False) == x['raw_text']
    assert x['output_tokens'] == len(x['generated_token_ids']) <= 512
    assert x['stop_reason'] == 'eos' and x['stop_token_id'] in [248044,248046] and not x['failure_traceback']
save(diag/'independent-token-audit.json', {'status':'PASS', 'utc':utc(), 'all27_raw_tokens_prompts_stops_exact':True, 'inputs_verified':len(plan['inputs']), 'files':[item(diag/'generated-candidates.jsonl'),item(diag/'plan.json')], 'new_scoring_or_generation_calls':0}, exclusive=True)
print('PASS_500_EVALUATION_AND27_DIAGNOSTIC_FULL_TOKEN_READBACK')
