"""Recompute head selection, intervention masks, and every reported comparison."""
import csv
import json
from pathlib import Path
import random
import sys

STUDY=Path(__file__).resolve().parents[1];HISTORY=STUDY.parent;ROOT=HISTORY.parent
sys.path.insert(0,str(ROOT/'code'))
from common import digest,load_jsonl,longest_cycle,now,save_json
import torch


def csv_write(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def main():
    out=STUDY/'runs';manifest=json.loads((out/'run_manifest.json').read_text())
    status=json.loads((out/'status.json').read_text());assert status['status']=='complete'
    assert digest(HISTORY/'runs/run_manifest.json')==manifest['parent_manifest_sha256']
    assert digest(HISTORY/'frozen/inputs.jsonl')==manifest['inputs_sha256']
    for n,h in manifest['frozen_sha256'].items():assert digest(STUDY/'frozen'/n)==h,n
    for n,h in manifest['shared_sha256'].items():assert digest(ROOT/n)==h,n
    for n,h in status['output_sha256'].items():assert digest(out/n)==h,n
    assert digest(STUDY/'PLAN.md')==manifest['frozen_sha256']['PLAN.md']
    source_manifest=json.loads((HISTORY/'runs/run_manifest.json').read_text())
    for n,h in source_manifest['required_parent_sources_sha256'].items():assert digest(ROOT/n)==h,n
    cases=load_jsonl(HISTORY/'frozen/inputs.jsonl');by_id={x['record']['record_id']:x for x in cases}
    probe=json.loads((out/'probe_inputs.json').read_text());pool=probe['pool_token_ids']
    assert len(set(pool))==len(pool) and len(pool)>=50
    assert [r['seed'] for r in probe['probes']]==manifest['probe_seeds']
    for r in probe['probes']:
        assert r['unit_token_ids']==random.Random(r['seed']).sample(pool,50)
        assert len(set(r['unit_token_ids']))==50
        assert r['input_token_ids']==r['unit_token_ids']*4
    scores=torch.load(out/'probe_scores.pt',weights_only=True)
    assert scores.shape==(5,28,28) and torch.isfinite(scores).all()
    assert (scores>=0).all() and (scores<=1).all()
    selections={};head_rows=[]
    for k in [8,24]:
        selection=json.loads((out/f'selection_k{k}.json').read_text())
        vals,flat=scores.mean(0).flatten().topk(k)
        expected=[{'block':int(i)//28+1,'head_zero_based':int(i)%28,'score':float(v)} for i,v in zip(flat,vals)]
        assert selection['candidates']==expected
        heads={}
        for r in expected:heads.setdefault(str(r['block']),[]).append(r['head_zero_based'])
        assert selection['heads']==heads
        for seed in manifest['seeds']:
            random_heads=selection['random_sets'][str(seed)]
            assert set(random_heads)==set(heads)
            for block,target in heads.items():
                available=sorted(set(range(28))-set(target))
                assert random_heads[block]==random.Random(seed+int(block)*100003).sample(available,len(target))
                assert not(set(random_heads[block])&set(target))
        selections[k]=selection
        for rank,r in enumerate(expected,1):head_rows.append({'k':k,'rank':rank,**r})
    trials=load_jsonl(out/'trials.jsonl');assert len(trials)==56
    assert len({r['trial_id'] for r in trials})==56
    assert len({(r['record_id'],r['k'],r['arm'],r['seed']) for r in trials})==56
    summary=[];positions=0
    for r in trials:
        source=by_id[r['record_id']];row=source['record'];unit=source['cycle']['unit_token_ids'];ids=r['generated_token_ids']
        assert r['period']==len(unit) and r['onset']==source['cycle']['start']+4*len(unit)
        assert r['loop_start']==len(row['prompt_token_ids'])+source['cycle']['start']
        sel=selections[r['k']]
        expected_heads=sel['random_sets'][str(r['seed'])] if r['arm']=='random_heads' else sel['heads']
        assert r['heads']==expected_heads
        assert r['mask_counts_checked'] and set(r['calls'])==set(expected_heads)
        assert set(r['calls'].values())=={len(ids)} and len(r['masks'])==len(ids)
        matched=0
        for i,token in enumerate(ids):
            if token!=unit[i%len(unit)]:break
            matched+=1
        assert matched==r['same_cycle_prefix_tokens']
        assert r['deviated']==(matched<len(ids))
        if r['arm']=='sham':assert ids==row['generated_token_ids'][r['onset']:r['onset']+48]
        for step,m in enumerate(r['masks']):
            q=r['loop_start']+4*r['period']-1+step;assert m['query_position']==q
            phase=list(range(q+1-r['period'],r['loop_start']-1,-r['period']))
            if r['mode']=='sham':expected=[]
            elif r['mode']=='loop':expected=list(range(r['loop_start'],q))
            elif r['mode']=='phase':expected=sorted(phase)
            elif r['mode']=='other_phase':
                rng=random.Random(r['seed']);expected=sorted(i+rng.randrange(1,r['period']-1) for i in phase)
                assert not(set(expected)&set(phase)) and len(expected)==len(phase)
            else:raise AssertionError(r['mode'])
            assert m['blocked']==expected
            assert 0 not in expected and q not in expected
            positions+=len(expected)*sum(map(len,r['heads'].values()))
        cycle=longest_cycle(ids)
        if cycle:assert all(r['exact_cycle'][k]==v for k,v in cycle.items())
        else:assert r['exact_cycle'] is None
        summary.append({'record_id':r['record_id'],'k':r['k'],'arm':r['arm'],'seed':r['seed'],
            'original_cycle_prefix_tokens':matched,'eos':r['stop_reason']=='eos',
            'output_tokens':len(ids),'next_original_token_probability':r['trace'][0]['original_cycle_expected_probability'],
            'next_eos_probability':r['trace'][0]['eos_probability'],'detected_period':cycle['period'] if cycle else '',
            'output':r['gen']})
    comparisons=[];phase_comparisons=[]
    for rid in by_id:
        for k in [8,24]:
            rows=[r for r in summary if r['record_id']==rid and r['k']==k]
            sham=next(r for r in rows if r['arm']=='sham')
            target=next(r for r in rows if r['arm']=='target_loop')
            controls=sorted([r for r in rows if r['arm']=='random_heads'],key=lambda r:r['seed'])
            assert [r['seed'] for r in controls]==manifest['seeds']
            comparisons.append({'record_id':rid,'k':k,'sham_prefix':sham['original_cycle_prefix_tokens'],
                'target_prefix':target['original_cycle_prefix_tokens'],'target_eos':target['eos'],
                'random_prefixes':[r['original_cycle_prefix_tokens'] for r in controls],
                'selective_vs_all_three':target['original_cycle_prefix_tokens']<48 and all(r['original_cycle_prefix_tokens']==48 for r in controls)})
        rows=[r for r in summary if r['record_id']==rid and r['k']==24]
        target=next(r for r in rows if r['arm']=='target_phase')
        controls=sorted([r for r in rows if r['arm']=='other_phase'],key=lambda r:r['seed'])
        assert [r['seed'] for r in controls]==manifest['seeds']
        phase_comparisons.append({'record_id':rid,'target_prefix':target['original_cycle_prefix_tokens'],
            'target_eos':target['eos'],'other_phase_prefixes':[r['original_cycle_prefix_tokens'] for r in controls],
            'selective_vs_all_three':target['original_cycle_prefix_tokens']<48 and all(r['original_cycle_prefix_tokens']==48 for r in controls)})
    validation={'status':'PASS','validated_utc':now(),'trials':56,'shams_exact':8,'probe_sequences':5,
        'scored_heads':784,'probe_pool_size':len(pool),'blocked_head_positions_verified':positions,
        'checks':['source/frozen/raw hashes','five probe inputs','score dimensions and range',
            'candidate ranks','layer-matched disjoint random heads','every intervention head and key position',
            'prescribed conditions','all eight sham sequences','original cycle metric and detected periodic spans']}
    save_json(STUDY/'validation.json',validation)
    save_json(STUDY/'derived_results.json',{'validation':validation,'comparisons':comparisons,
        'phase_comparisons':phase_comparisons,'trials':summary})
    csv_write(STUDY/'trial_results.csv',summary);csv_write(STUDY/'selected_heads.csv',head_rows)
    csv_write(STUDY/'head_comparisons.csv',comparisons);csv_write(STUDY/'phase_comparisons.csv',phase_comparisons)
    print(json.dumps({'validation':validation,'comparisons':comparisons,'phase_comparisons':phase_comparisons},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
