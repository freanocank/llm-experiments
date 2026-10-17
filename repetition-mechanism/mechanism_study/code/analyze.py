"""Independent count/hash/control validation and inspectable derived tables."""
from __future__ import annotations

import csv
import json
import math
from collections import Counter,defaultdict

from common import ROOT,digest,load_jsonl,now,save_json


def csv_file(name,rows):
    if not rows:
        return
    fields=list(dict.fromkeys(k for r in rows for k in r))
    (ROOT/'analysis').mkdir(exist_ok=True)
    with (ROOT/'analysis'/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields)
        w.writeheader();w.writerows(rows)


def main():
    import torch
    manifest=json.loads((ROOT/'source_manifest.json').read_text())
    for name,info in manifest['files'].items():
        assert digest(ROOT/'frozen'/name)==info['sha256'],name
    specs=load_jsonl(ROOT/'frozen/probes.jsonl')
    behavior=load_jsonl(ROOT/'frozen/behavior_observations.jsonl')
    audit=load_jsonl(ROOT/'behavior_audit.jsonl')
    observations=[];patches=[];baselines=[];loops=[];design=[];vectors={}
    families={}
    for family in ['base','instruct']:
        run=ROOT/'runs'/family
        status=json.loads((run/'status.json').read_text())
        assert status['status']=='complete',f'{family} not complete'
        for name,sha in status['output_sha256'].items():
            assert digest(run/name)==sha,name
        vm=json.loads((run/'vector_manifest.json').read_text())
        assert digest(run/'vector_manifest.json')==status['vector_manifest_sha256']
        for name,sha in vm.items():
            path=run/'vectors'/name
            assert digest(path)==sha
            value=torch.load(path,map_location='cpu',weights_only=True)
            assert value['residual'].shape==(28,3584)
            assert value['final_normalized'].shape==(3584,)
            assert all(torch.isfinite(v).all() for v in value.values())
            vectors[str(path.relative_to(ROOT))]=value['residual'].float()
        mapping=[('observations.jsonl',observations),('patches.jsonl',patches),
            ('patch_baselines.jsonl',baselines),('loop_history.jsonl',loops),('patch_design.jsonl',design)]
        for filename,dest in mapping:
            if (run/filename).exists():
                dest.extend(load_jsonl(run/filename))
        families[family]={'elapsed_seconds':status['elapsed_seconds'],'vectors':len(vm)}
    assert len(observations)==len(specs)==72
    assert len({r['probe_id'] for r in observations})==72
    valid=[r for r in observations if 'skip' not in r]
    assert all(r['natural_replay_next_matches'] for r in valid if 'natural_replay_next_matches' in r)
    assert all(len(r['layer_readouts'])==28 for r in valid)
    assert all(r['patch_calls']==0 for r in valid)
    assert all(r['patch_calls']==1 for r in patches)
    assert len({r['patch_id'] for r in patches})==len(patches)
    eligible=[a for a in audit if a['loop_probe_eligible']]
    loop_patched=[a for a in eligible if a['variant']=='qwen7b_instruct_plain' and a['term']=='craft']
    expected_patches=sum(4*(6 if d['same_class_donor'] else 5) for d in design)+48*len(loop_patched)
    assert len(patches)==expected_patches
    assert len(loops)==6*len(eligible)
    assert len({r['probe_id'] for r in loops})==len(loops)
    assert len(baselines)==len(design)+2*len(loop_patched)
    base_map={(r['pair_id'],r['target']):r for r in baselines}
    self_patches=[r for r in patches if r['arm']=='self']
    assert all(r['self_max_abs_logit_error']==0 for r in self_patches)
    assert all(r['generated_token_ids']==base_map[(r['pair_id'],r['target'])]['generated_token_ids'] for r in self_patches)
    assert all(r['intervention_distance']==0 for r in self_patches)
    random_patches=[r for r in patches if r['arm'].startswith('random_')]
    assert all(abs(r['intervention_distance']-r['source_distance'])/max(r['source_distance'],1e-12)<=.02 for r in random_patches)

    # Recompute the complete-cycle metrics from saved per-token measurements.
    for r in loops:
        score=r['continuation_score']; ts=score['token_scores']
        assert len(ts)==r['period']
        assert abs(sum(t['logprob'] for t in ts)-score['total_logprob'])<1e-9
        assert abs(sum(math.exp(t['logprob']) for t in ts)/len(ts)-score['mean_token_probability'])<1e-9
        assert abs(sum(t['greedy_matches'] for t in ts)/len(ts)-score['token_winner_rate'])<1e-9
        unit=[t['id'] for t in ts]
        n=0
        for i,t in enumerate(r['generated_token_ids']):
            if t!=unit[i%len(unit)]:break
            n+=1
        assert n==r['same_cycle_prefix_tokens']

    fixed=[r for r in valid if r['kind']=='fixed_answer']
    csv_file('fixed_answer_readouts.csv',[dict(record_id=r['record_id'],family=r['family'],
        style=r['prompt_style'],term=r['term'],shots=r['shots'],fixed_answer=r['fixed_answer'],
        naturally_generated_prefix=r['naturally_generated_this_prefix'],
        eos_probability=r['next']['eos_probability'],eos_vs_best_non_eos=r['next']['eos_vs_best_non_eos'],
        eos_vs_newline=r['next']['eos_vs_newline'],top_token=r['next']['top_token'],top_is_eos=r['next']['top_is_eos']) for r in fixed])
    csv_file('natural_readouts.csv',[dict(record_id=r['record_id'],kind=r['kind'],
        first_line=r.get('natural_first_line',''),eos_probability=r['next']['eos_probability'],
        top_token=r['next']['top_token'],top_is_eos=r['next']['top_is_eos']) for r in valid if r['kind']!='fixed_answer'])
    csv_file('patch_results.csv',[dict(patch_id=r['patch_id'],pair_id=r['pair_id'],
        target=r['target'],source=r['source'],block=r['block'],arm=r['arm'],
        baseline_eos_probability=r['baseline_next']['eos_probability'],eos_probability=r['next']['eos_probability'],
        delta_eos_margin=r['next']['eos_vs_best_non_eos']-r['baseline_next']['eos_vs_best_non_eos'],
        top_token=r['next']['top_token'],top_is_eos=r['next']['top_is_eos'],
        generated_tokens=len(r['generated_token_ids']),stop_reason=r['stop_reason'],
        same_cycle_prefix_tokens=r.get('same_cycle_prefix_tokens'),
        intervention_distance=r['intervention_distance']) for r in patches])
    dose=[]
    for r in loops:
        scores=r['continuation_score']
        dose.append(dict(record_id=r['record_id'],variant=r['variant'],term=r['term'],shots=r['shots'],
            copies=r['copies'],history_control=r['history_control'],period=r['period'],
            mean_token_probability=scores['mean_token_probability'],winner_rate=scores['token_winner_rate'],
            mean_logprob=scores['mean_logprob'],geometric_mean_probability=math.exp(scores['mean_logprob']),
            eos_probability=r['next']['eos_probability'],same_cycle_prefix_tokens=r['same_cycle_prefix_tokens'],
            stop_reason=r['stop_reason'],observed_natural_prefix=r['equals_observed_natural_prefix']))
    csv_file('loop_history_results.csv',dose)
    by_case=defaultdict(list)
    for r in loops:
        if r['history_control']=='repeat':by_case[r['record_id']].append(r)
    trends=[]
    for case,rr in by_case.items():
        rr.sort(key=lambda r:r['copies'])
        for prev,current in zip(rr,rr[1:]):
            ps=prev['continuation_score']['token_scores'];cs=current['continuation_score']['token_scores']
            trends.append(dict(record_id=case,from_copies=prev['copies'],to_copies=current['copies'],
                fraction_tokens_probability_increased=sum(b['logprob']>a['logprob'] for a,b in zip(ps,cs))/len(ps)))
    csv_file('loop_probability_increases.csv',trends)

    differences=[]
    for family in ['base','instruct']:
        for style in ['plain','chat']:
            for term in ['craft','support']:
                rr={r['shots']:r for r in fixed if (r['family'],r['prompt_style'],r['term'])==(family,style,term)}
                for n in [0,1]:
                    a=vectors[rr[n]['vector_file']];b=vectors[rr[8]['vector_file']]
                    for layer in range(28):
                        cosine=float(torch.dot(a[layer],b[layer])/(a[layer].norm()*b[layer].norm()))
                        differences.append(dict(family=family,style=style,term=term,shots_a=n,shots_b=8,
                            block=layer+1,l2_distance=float((a[layer]-b[layer]).norm()),cosine=cosine,
                            norm_a=float(a[layer].norm()),norm_b=float(b[layer].norm())))
    csv_file('activation_differences.csv',differences)
    loop_differences=[]
    for case,rr in by_case.items():
        mm={r['copies']:r for r in rr}
        a=vectors[mm[1]['vector_file']];b=vectors[mm[8]['vector_file']]
        for layer in range(28):
            loop_differences.append(dict(record_id=case,block=layer+1,
                l2_distance=float((a[layer]-b[layer]).norm()),
                cosine=float(torch.dot(a[layer],b[layer])/(a[layer].norm()*b[layer].norm())),
                norm_1=float(a[layer].norm()),norm_8=float(b[layer].norm())))
    csv_file('loop_activation_differences.csv',loop_differences)

    verification={'validated_utc':now(),'status':'PASS','behavior_rows':len(behavior),
        'observation_specs':len(observations),'observations_run':len(valid),
        'observation_skips':[r['probe_id'] for r in observations if 'skip' in r],
        'natural_replays':sum('natural_replay_next_matches' in r for r in valid),
        'max_final_lens_error':max(r['final_lens_max_abs_error'] for r in valid+loops),
        'patches':len(patches),'self_patches':len(self_patches),'self_exact':True,
        'random_patches':len(random_patches),'max_random_distance_error':max(r['control']['relative_distance_error'] for r in random_patches),
        'loop_history_probes':len(loops),'loop_cases':len(eligible),'loop_patch_cases':len(loop_patched),
        'families':families,'checks':['source hashes','complete factorial','unique observation and patch IDs',
        'saved vector shapes and finite values','natural replay next token','final readout identity tolerance',
        'exact self replacement logits and generated sequence','single intervention hook',
        'random distances after BF16','full-cycle scores and matching-prefix independent recomputation']}
    save_json(ROOT/'validation.json',verification)
    save_json(ROOT/'analysis/derived_results.json',{'verification':verification,'fixed_answers':fixed,
        'loop_dose':dose,'loop_increases':trends,'patch_baselines':baselines,
        'source_patch_results':[r for r in patches if r['arm']=='source']})
    print(json.dumps(verification,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
