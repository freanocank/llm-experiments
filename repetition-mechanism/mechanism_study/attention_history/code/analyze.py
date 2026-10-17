"""Validate attention masks and expose the complete local causal comparisons."""
import csv
import json
from pathlib import Path
import sys

STUDY=Path(__file__).resolve().parents[1]
ROOT=STUDY.parent
sys.path.insert(0,str(ROOT/'code'))
from common import digest,load_jsonl,longest_cycle,now,save_json
from routing import GROUPS,SEEDS,blocked_positions
import torch


def csv_write(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def main():
    out=STUDY/'runs'
    manifest=json.loads((out/'run_manifest.json').read_text())
    status=json.loads((out/'status.json').read_text())
    assert status['status']=='complete'
    for name,sha in manifest['frozen_sha256'].items():assert digest(STUDY/'frozen'/name)==sha,name
    for name,sha in manifest['required_parent_sources_sha256'].items():assert digest(ROOT/name)==sha,name
    for name,sha in status['output_sha256'].items():assert digest(out/name)==sha,name
    assert digest(STUDY/'PLAN.md')==manifest['frozen_sha256']['PLAN.md']
    inputs=load_jsonl(STUDY/'frozen/inputs.jsonl')
    by_id={x['record']['record_id']:x for x in inputs}
    cal=load_jsonl(out/'calibrations.jsonl');trials=load_jsonl(out/'trials.jsonl')
    assert len(cal)==12 and len(trials)==116
    assert len({t['trial_id'] for t in trials})==116
    assert len({(t['record_id'],t['mode']) for t in cal})==12
    for row in cal:
        source=by_id[row['record_id']]['record']
        expected=source['generated_token_ids'][row['onset']:row['onset']+48]
        assert row['generated_token_ids']==expected
        if row['mode']=='transparent':assert row['max_abs_logit_error']==0
    summary=[];mask_positions=0
    for row in trials:
        unit=by_id[row['record_id']]['cycle']['unit_token_ids']
        ids=row['generated_token_ids']
        matched=0
        for i,token in enumerate(ids):
            if token!=unit[i%len(unit)]:break
            matched+=1
        assert matched==row['same_cycle_prefix_tokens']
        assert row['deviated']==(matched<len(ids))
        masks=row['routing']['masks']
        calls={int(k):v for k,v in row['routing']['calls'].items()}
        assert sorted(calls)==GROUPS[row['group']]
        assert set(calls.values())=={len(ids)}
        assert len(masks)==len(ids)
        for step,m in enumerate(masks):
            q=row['loop_start']+4*row['period']-1+step
            assert q==m['query_position']
            blocked,kept=blocked_positions(row['mode'],row['loop_start'],row['period'],q,row['seed'])
            assert blocked==m['blocked'] and kept==m['restored']
            assert 0 not in blocked and q not in blocked
            mask_positions+=len(blocked)
        cycle=longest_cycle(ids)
        if cycle:assert all(row['exact_cycle'][k]==v for k,v in cycle.items())
        else:assert row['exact_cycle'] is None
        summary.append({'record_id':row['record_id'],'term':row['term'],'shots':row['shots'],
            'group':row['group'],'mode':row['mode'],'seed':row['seed'],
            'original_cycle_prefix_tokens':matched,'output_tokens':len(ids),
            'eos':row['stop_reason']=='eos','exact_cycle_detected':cycle is not None,
            'detected_period':cycle['period'] if cycle else '',
            'next_original_token_probability':row['trace'][0]['original_cycle_expected_probability'],
            'next_eos_probability':row['next']['eos_probability'],'output':row['gen']})
    csv_write(STUDY/'trial_results.csv',summary)
    comparisons=[]
    for rid in manifest['cases']:
        for group in GROUPS:
            rows=[r for r in summary if r['record_id']==rid and r['group']==group]
            target=next(r for r in rows if r['mode']=='loop')
            before=next(r for r in rows if r['mode']=='prefix_recent')
            controls=sorted([r for r in rows if r['mode']=='prefix_random'],key=lambda r:r['seed'])
            assert [r['seed'] for r in controls]==SEEDS
            selective=target['original_cycle_prefix_tokens']<48 and all(r['original_cycle_prefix_tokens']==48 for r in [before]+controls)
            comparisons.append({'record_id':rid,'group':group,'loop_mask_prefix':target['original_cycle_prefix_tokens'],
                'loop_mask_eos':target['eos'],'loop_mask_next_p':target['next_original_token_probability'],
                'preloop_recent_prefix':before['original_cycle_prefix_tokens'],
                'preloop_random_prefixes':[r['original_cycle_prefix_tokens'] for r in controls],
                'selective_vs_all_four_controls':selective})
    rescue=[]
    for rid in manifest['cases']:
        rows=[r for r in summary if r['record_id']==rid and r['group']=='all']
        target=next(r for r in rows if r['mode']=='loop')
        phase=next(r for r in rows if r['mode']=='restore_phase')
        controls=sorted([r for r in rows if r['mode']=='restore_random'],key=lambda r:r['seed'])
        rescue.append({'record_id':rid,'blocked_prefix':target['original_cycle_prefix_tokens'],
            'restored_phase_prefix':phase['original_cycle_prefix_tokens'],
            'restored_random_prefixes':[r['original_cycle_prefix_tokens'] for r in controls],
            'restored_phase_eos':phase['eos'],
            'full_phase_rescue_vs_all_random':target['original_cycle_prefix_tokens']<48
                and phase['original_cycle_prefix_tokens']==48
                and all(r['original_cycle_prefix_tokens']<48 for r in controls)})
    attention_rows=[]
    for rid in manifest['cases']:
        observations=torch.load(out/(rid+'__attention.pt'),weights_only=False)
        assert len(observations)==28*48
        assert len({(r['block'],r['qpos']) for r in observations})==28*48
        for block in range(1,29):
            rr=[r for r in observations if r['block']==block]
            masses=torch.stack([r['masses'] for r in rr])
            assert masses.shape==(48,28,5) and torch.isfinite(masses).all()
            assert (masses>=0).all() and (masses<=1.000001).all()
            assert torch.allclose(masses[:,:,:3].sum(-1),torch.ones((48,28)),atol=1e-5)
            fractions=torch.tensor([[n/(r['qpos']+1) for n in r['region_sizes']] for r in rr])
            ratio=(masses/fractions[:,None,:].clamp_min(1e-12)).mean(0)
            mean=masses.mean(0)
            for head in range(28):
                attention_rows.append({'record_id':rid,'block':block,'head_zero_based':head,
                    'preloop_mass':float(mean[head,0]),'repeat_mass':float(mean[head,1]),
                    'current_mass':float(mean[head,2]),'phase_next_mass':float(mean[head,3]),
                    'newline_mass':float(mean[head,4]),'phase_vs_uniform_position':float(ratio[head,3]),
                    'newline_vs_uniform_position':float(ratio[head,4])})
    csv_write(STUDY/'attention_by_head.csv',attention_rows)
    csv_write(STUDY/'history_comparisons.csv',comparisons)
    csv_write(STUDY/'position_restoration.csv',rescue)
    validation={'status':'PASS','validated_utc':now(),'cases':4,'trials':116,'calibrations':12,
        'observed_head_positions':4*28*28*48,'blocked_positions_validated':mask_positions,
        'transparent_max_logit_error':max(r['max_abs_logit_error'] for r in cal if r['mode']=='transparent'),
        'zero_mask_max_logit_error':max(r['max_abs_logit_error'] for r in cal if r['mode']=='zero_mask'),
        'all_calibrations_exact_sequence':True,
        'checks':['source/frozen/output hashes','all prescribed conditions present','original cached sequence replay',
            'transparent wrapper logits','zero-mask sequence','block groups and per-token calls',
            'exact mask positions and matched counts','current and first token preserved',
            'cycle scores recomputed','attention mass shape, range and partition']}
    save_json(STUDY/'validation.json',validation)
    save_json(STUDY/'derived_results.json',{'validation':validation,'comparisons':comparisons,
        'restoration':rescue,'trials':summary})
    print(json.dumps(validation,ensure_ascii=False,indent=2))
    print('HISTORY',json.dumps(comparisons,ensure_ascii=False))
    print('RESTORATION',json.dumps(rescue,ensure_ascii=False))


if __name__=='__main__':main()
