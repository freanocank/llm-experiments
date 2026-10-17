"""Independent tokenizer and identity audit. No model import, GPU or training."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
import hashlib
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/generation-precision-path-20261009'
def read(p): return json.loads(Path(p).read_text())
def lines(p): return [json.loads(x) for x in Path(p).read_text().splitlines()]
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def norm(s): return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', s)).strip().casefold()
def main():
    plan, data = read(OUT/'plan.json'), read(OUT/'inputs.json')
    assert all(sha(s['path']) == s['sha256'] for s in plan['sources'])
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(plan['base'], local_files_only=True, trust_remote_code=False)
    eval_paths = [ROOT/f'reports/ul-context-refresh-20261009/{s}.comparison.json' for s in ['dev200','regression300']]
    ev = [r for p in eval_paths for r in read(p)]
    ids, groups, srcs = {r['segment_id'] for r in ev}, {r['group_id'] for r in ev}, {norm(r['source']) for r in ev}
    challenge_path = ROOT/'data/prepared/ek2-real-v0.1/ids/challenge.jsonl'
    ch = lines(challenge_path)
    assert len(ch) == 100 and all(set(r) == {'segment_id', 'leakage_group_id'} for r in ch)
    ci, cg = {r['segment_id'] for r in ch}, {r['leakage_group_id'] for r in ch}
    pairs_path = ROOT/'data/prepared/ek2-deployment-errors-round2-v2-20261008/preference-pairs.json'
    pairs = {r['segment_id']: r for r in read(pairs_path)}
    results=[]
    assert [r['segment_id'] for r in data['rows']] == plan['segment_ids']
    for r in data['rows']:
        p,c,pair = r['prompt'],r['cached_generation'],pairs[r['segment_id']]
        assert r['source'] == pair['source'] == p['source']
        assert r['project_target'] == pair['project_target'] == p['project_target']
        assert r['group_id'] == pair['group_id'] == p['group_id'] == c['group_id']
        assert r['segment_id'] == p['segment_id'] == c['segment_id']
        assert tok.apply_chat_template(p['messages'], tokenize=True, return_dict=False, add_generation_prompt=True, **plan['chat_template_kwargs']) == p['tokens'] == pair['chosen_tokens'][:pair['prefix']]
        assert tok.decode(c['generated_token_ids'], skip_special_tokens=False) == c['raw_text']
        assert c['stop_reason']=='eos' and c['stop_token_id'] in [248044,248046]
        assert r['fixed_teacher_forced_tokens'] == c['generated_token_ids']+[c['stop_token_id']]
        assert c['output_tokens']==len(c['generated_token_ids'])<=512
        assert r['segment_id'] not in ids|ci and r['group_id'] not in groups|cg and norm(r['source']) not in srcs
        results.append(dict(segment_id=r['segment_id'], full_text_and_tokens_exact=True, original_project_reference_exact=True,
                            isolation='PASS_DEV_REG_ID_GROUP_NFKC_AND_CHALLENGE_ID_GROUP', forced_tokens=len(r['fixed_teacher_forced_tokens'])))
    assert len(results)==8 and sum(r['forced_tokens'] for r in results)==874==plan['fixed_tokens_with_EOS_per_condition']
    assert all(sha(s['path'])==s['sha256'] for s in plan['sources'])
    result=dict(status='PASS_CPU_ONLY_GPU_NOT_RUN', utc=datetime.now(timezone.utc).isoformat(), rows=results,
                sources_rehashed=len(plan['sources']), plan_sha256=sha(OUT/'plan.json'), inputs_sha256=sha(OUT/'inputs.json'),
                audit_inputs=[dict(path=str(p), sha256=sha(p)) for p in eval_paths+[challenge_path,pairs_path,Path(__file__)]],
                challenge_body_opened=False, GPU_sequences=0, optimizer_updates=0, new_translations=0,
                native_argmax_and_numeric_formula_checks='NOT_RUN')
    with (OUT/'cpu-independent-audit.json').open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    state=read(OUT/'state.json');state.update(status='CPU_VERIFIED_RUNNER_NOT_IMPLEMENTED',utc=result['utc'])
    (OUT/'state.json').write_text(json.dumps(state,indent=2)+'\n')
    print(json.dumps(dict(status=result['status'],rows=8,sources=len(plan['sources']),fixed_tokens_per_condition=874)))
if __name__=='__main__': main()
