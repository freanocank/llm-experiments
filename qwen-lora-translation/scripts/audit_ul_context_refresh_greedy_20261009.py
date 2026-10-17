"""Independent tokenizer readback and full-text review batches; no model load."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
from ul_context_refresh_support_20261009 import *

OUT = ROOT/'reports/ul-context-refresh-greedy-diagnostic-20261009'

def main():
    from transformers import AutoTokenizer
    p = read(OUT/'plan.json')
    verify(p['inputs']); verify(read(OUT/'runtime-inputs.json')['inputs']); check_frozen()
    assert read(OUT/'generation-manifest.json')['status'] == 'complete'
    prompts, rows = read_jsonl(Path(p['prompts'])), read_jsonl(OUT/'generated-candidates.jsonl')
    assert len(prompts) == len(rows) == 27
    tok = AutoTokenizer.from_pretrained(p['base'], local_files_only=True, trust_remote_code=False)
    controls = {}
    for key, folder in [('deployment61_dpo', 'deployment-round2-greedy-diagnostic-v2-20261008'),
                        ('span_anchor61_dpo', 'error-span-anchor-greedy-diagnostic-20261009'),
                        ('error_token_ul61_dpo', 'error-token-ul-greedy-diagnostic-v9-20261009')]:
        controls[key] = {r['segment_id']: r for r in read_jsonl(ROOT/'reports'/folder/'generated-candidates.jsonl')}
    batches = OUT/'full-review-batches'; batches.mkdir(exist_ok=False)
    texts = []
    for i, (prompt, row) in enumerate(zip(prompts, rows), 1):
        assert row['segment_id'] == prompt['segment_id'] and row['group_id'] == prompt['group_id']
        assert row['arm'] == 'ul_context_refresh61_dpo'
        assert tok.apply_chat_template(prompt['messages'], tokenize=True, return_dict=False,
            add_generation_prompt=True, **p['chat_template_kwargs']) == prompt['tokens']
        ids = row['generated_token_ids']
        assert len(ids) == row['output_tokens'] <= 512
        assert tok.decode(ids, skip_special_tokens=False) == row['raw_text']
        assert row['stop_reason'] in ('eos', 'max_tokens', 'exception')
        if row['stop_reason'] == 'eos':
            assert row['stop_token_id'] in p['generation']['eos_ids'] and not row['failure_traceback']
        elif row['stop_reason'] == 'max_tokens':
            assert len(ids) == 512 and row['stop_token_id'] is None
        else:
            assert row['failure_traceback']
        text = [f'CASE {i} {row["segment_id"]} selected={row["segment_id"] in p["selected_new8"]}',
                'SOURCE: '+prompt['source'], 'REFERENCE: '+prompt['project_target']]
        for key, lookup in controls.items():
            text.append(key+': '+lookup[row['segment_id']]['raw_text'])
        text.append('ul_context_refresh61_dpo: '+row['raw_text'])
        texts.append('\n'.join(text))
    for n, start in enumerate(range(0, 27, 3), 1):
        (batches/f'{n:02}.txt').write_text('\n\n'.join(texts[start:start+3])+'\n')
    save(OUT/'independent-token-audit.json', {'status':'PASS','utc':utc(),
        'all27_full_token_decodes_prompts_stops_verified':True,
        'inputs':[item(OUT/f) for f in ['plan.json','runtime-inputs.json','generated-candidates.jsonl']],
        'auditor':item(Path(__file__)), 'new_generation_or_scoring_calls':0,
        'semantic_review':'PENDING_ACTUAL_READING'}, exclusive=True)
    print('ALL27_TOKEN_READBACK_PASS_FULL_REVIEW_PENDING')

if __name__ == '__main__': main()
