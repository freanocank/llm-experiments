"""Independent frozen-source and token readback; does not import the runner."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
from pathlib import Path
import json, hashlib, datetime, re
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/ul-prefix-coverage-20261009'
def load(p): return json.loads(Path(p).read_text())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p, d):
    with Path(p).open('x') as f: f.write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')

def main():
    plan = load(OUT/'plan.json'); result = load(OUT/'result.json'); inputs = load(OUT/'inputs.json')['rows']
    for s in result['sources']:
        assert sha(s['path']) == s['sha256'], s['path']
    raw_pairs = {r['segment_id']: r for r in load(ROOT/'data/prepared/ek2-deployment-errors-round2-v2-20261008/preference-pairs.json')}
    raw_prompts = {r['segment_id']: r for r in map(json.loads, (ROOT/'reports/deployment-error-mining-round2-20261008/generation-prompts.jsonl').read_text().splitlines())}
    raw_generated = {r['segment_id']: r for r in map(json.loads, (ROOT/'reports/error-token-ul-greedy-diagnostic-v9-20261009/generated-candidates.jsonl').read_text().splitlines())}
    raw_masks = {r['segment_id']: r for r in load(ROOT/'reports/error-token-ul-v2-queue-20261009/focus-mask.json')['rows']}
    tokenizer = AutoTokenizer.from_pretrained(plan['base_tokenizer'], local_files_only=True, trust_remote_code=False)
    def text(ids): return tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)
    def prefix_length(a, b): return next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
    def check_span(ids, full, start, end, stored):
        decoded = {n: text(ids[:n]) for n in range(len(ids)+1)}
        valid = {n: s for n,s in decoded.items() if full[:len(s)] == s and '\ufffd' not in s}
        left, right = None, None
        for n in range(len(ids)+1):
            if n not in valid: continue
            if len(valid[n]) <= start: left = n
            if right is None and len(valid[n]) >= end: right = n
        assert left is not None and right is not None and left < right
        checks = {'token_start':left, 'token_end_exclusive':right, 'token_ids':ids[left:right],
            'char_start':len(valid[left]),'char_end_exclusive':len(valid[right]),
            'covered_text':full[len(valid[left]):len(valid[right])],
            'carried_before':full[len(valid[left]):start], 'carried_after':full[end:len(valid[right])],
            'prefix_ids':ids[:left], 'prefix_text':valid[left], 'last32_prefix_ids':ids[max(0,left-32):left],
            'last32_prefix_text':text(ids[max(0,left-32):left]),
            'invalid_incremental_boundaries':[n for n in decoded if n not in valid]}
        for k, v in checks.items(): assert stored[k] == v, (k,stored[k],v)
        return checks
    aggregate = {'rows':0,'literal_present_rows':0,'literal_absent_rows':0,'total_actual_occurrences':0,
        'same_full_prefix_occurrences':0,'different_full_prefix_occurrences':0,
        'same_masked_token_ids_occurrences':0,'same_last32_prefix_occurrences':0}
    reviews = []
    for original, row in zip(inputs, result['rows'], strict=True):
        sid = row['segment_id']; p=raw_pairs[sid]; m=raw_masks[sid]; prompt=raw_prompts[sid]; generated=raw_generated[sid]
        assert original['pair']==p and original['original_mask']==m and original['actual_prompt']==prompt and original['cached_generation']==generated
        assert row['source']==p['source'] and row['project_target']==p['project_target']
        assert row['group_id']==p['group_id']==prompt['group_id']==generated['group_id']
        assert row['original_negative']==p['rejected_candidate'] and row['actual_output']==generated['raw_text']
        fresh_prompt=tokenizer.apply_chat_template(prompt['messages'],tokenize=True,return_dict=False,add_generation_prompt=True,**plan['chat_template_kwargs'])
        assert fresh_prompt==prompt['tokens']==row['prompt_ids']==p['rejected_tokens'][:p['prefix']]
        a=p['negative_generated_token_ids'];b=generated['generated_token_ids'];core=plan['core_text_by_id'][sid]
        assert row['core_text']==core==m['core_text'] and row['prompt_equal'] is True
        assert text(a)==row['original_negative'] and text(b)==row['actual_output']
        assert a==row['original_answer_ids'] and b==row['actual_answer_ids']
        assert p['rejected_tokens'][p['prefix']:p['prefix']+len(a)]==a
        assert row['training_answer_trailing_ids']==p['rejected_tokens'][p['prefix']+len(a):]
        assert generated['stop_reason']=='eos' and generated['output_tokens']==len(b) and not generated['failure_traceback']
        old_starts=[x.start() for x in re.finditer('(?='+re.escape(core)+')',row['original_negative'])]
        new_starts=[x.start() for x in re.finditer('(?='+re.escape(core)+')',row['actual_output'])]
        assert [x['core_char_start'] for x in row['original_all_occurrences']]==old_starts
        assert [x['core_char_start'] for x in row['actual_all_occurrences']]==new_starts
        for i,o in zip(old_starts,row['original_all_occurrences'],strict=True):check_span(a,row['original_negative'],i,i+len(core),o)
        old=row['original_masked_occurrence']
        assert old in row['original_all_occurrences'] and list(range(old['token_start'],old['token_end_exclusive']))==m['mask']
        assert old['token_ids']==m['target_token_ids'] and old['covered_text']==m['actual_overlapping_text']
        assert m['whole_sequence_token_positions']==[p['prefix']+i for i in m['mask']]
        assert text(p['rejected_tokens'])[m['full_char_start']:m['full_char_end']]==core
        assert row['original_complete_prefix_ids']==fresh_prompt+old['prefix_ids']
        for i,n in zip(new_starts,row['actual_all_occurrences'],strict=True):
            check_span(b,row['actual_output'],i,i+len(core),n)
            ap=old['prefix_ids'];bp=n['prefix_ids'];equal=ap==bp
            assert n['core_char_end_exclusive']==i+len(core)
            assert n['answer_prefix_ids_equal']==equal and n['complete_prompt_and_answer_prefix_ids_equal']==equal
            assert n['answer_prefix_text_equal']==(old['prefix_text']==n['prefix_text'])
            assert n['answer_prefix_common_token_count']==prefix_length(ap,bp)
            assert n['answer_prefix_common_character_count']==prefix_length(old['prefix_text'],n['prefix_text'])
            assert n['complete_prefix_ids']==fresh_prompt+bp
            token_equal=old['token_ids']==n['token_ids'];tail_equal=old['last32_prefix_ids']==n['last32_prefix_ids']
            assert n['masked_token_ids_equal']==token_equal and n['last32_prefix_ids_equal']==tail_equal
            aggregate['same_full_prefix_occurrences']+=int(equal);aggregate['different_full_prefix_occurrences']+=int(not equal)
            aggregate['same_masked_token_ids_occurrences']+=int(token_equal);aggregate['same_last32_prefix_occurrences']+=int(tail_equal)
        assert row['full_answer_common_token_count']==prefix_length(a,b)
        assert row['actual_occurrence_count']==len(new_starts) and row['literal_absent']==(not new_starts)
        aggregate['rows']+=1;aggregate['literal_present_rows']+=int(bool(new_starts));aggregate['literal_absent_rows']+=int(not new_starts)
        aggregate['total_actual_occurrences']+=len(new_starts)
        reviews.append({'segment_id':sid,'source':row['source'],'project_reference':row['project_target'],
            'original_negative':row['original_negative'],'actual_output':row['actual_output'],
            'core':core,'old_prefix':old['prefix_text'],'new_occurrences':[{
                k:n[k] for k in ['prefix_text','covered_text','token_start','token_end_exclusive','masked_token_ids_equal',
                    'answer_prefix_ids_equal','answer_prefix_common_token_count','last32_prefix_ids_equal']}
                for n in row['actual_all_occurrences']]})
    assert aggregate==result['summary'];assert aggregate['rows']==4
    assert all(result[k]==0 for k in ['model_loads','GPU','optimizer_updates','new_translations','COMET_calls','API_calls'])
    save(OUT/'independent-audit.json',{'status':'PASS','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'summary_independently_recomputed':aggregate,'all_full_original_tokens_and_prompt_exact':True,
        'all_occurrences_and_safe_incremental_boundaries_checked':True,'all_source_hashes_unchanged':True,
        'result_sha256':sha(OUT/'result.json'),'auditor_sha256':sha(Path(__file__)), 'model_loads':0,'GPU':0,
        'semantic_review':'PENDING_ACTUAL_READING'})
    save(OUT/'full-review.json',reviews)
    print(json.dumps(aggregate))

if __name__=='__main__':main()
