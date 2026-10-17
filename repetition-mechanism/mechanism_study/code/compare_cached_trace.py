"""Numerical-path sensitivity, using already frozen natural decoder traces.

No new inference. Compare only identical token histories. Natural trace scores
are available only for the actually chosen tokens, not the full vocabulary.
"""
import csv
import math
from collections import defaultdict
from common import ROOT,load_jsonl,save_json,now

def main():
    originals={r['record_id']:r for r in load_jsonl(ROOT/'frozen/behavior_observations.jsonl')}
    comparisons=[]
    for family in ['base','instruct']:
        run=ROOT/'runs'/family
        inputs={r['key']:r for r in load_jsonl(run/'loop_inputs.jsonl')}
        for r in load_jsonl(run/'loop_history.jsonl'):
            if not r['equals_observed_natural_prefix']:
                continue
            inp=inputs[r['probe_id']];natural=originals[r['record_id']]
            n=len(inp['suffix_token_ids']);unit=inp['unit_token_ids']
            assert natural['generated_token_ids'][:n]==inp['suffix_token_ids']
            if n>=len(natural['trace']):continue
            orig=natural['trace'][n]
            full_unit=natural['generated_token_ids'][n:n+len(unit)]==unit
            observed_scores=[t['logprob'] for t in natural['trace'][n:n+len(unit)]] if full_unit else None
            row={'probe_id':r['probe_id'],'record_id':r['record_id'],'copies':r['copies'],
                'prefix_tokens':n,'cached_next_id':orig['token_id'],'cached_next_text':orig['token'],
                'cached_chosen_probability':math.exp(orig['logprob']),
                'prefill_next_id':r['next']['top_id'],'prefill_next_text':r['next']['top_token'],
                'prefill_chosen_probability':r['next']['top5'][0]['probability'],
                'next_token_matches':orig['token_id']==r['next']['top_id'],
                'whole_next_cycle_observed':full_unit,
                'cached_cycle_mean_probability':sum(math.exp(x) for x in observed_scores)/len(unit) if full_unit else None,
                'prefill_cycle_mean_probability':r['continuation_score']['mean_token_probability'],
                'cached_cycle_mean_logprob':sum(observed_scores)/len(unit) if full_unit else None,
                'prefill_cycle_mean_logprob':r['continuation_score']['mean_logprob']}
            comparisons.append(row)
    with (ROOT/'analysis/cached_vs_prefill.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(comparisons[0]));w.writeheader();w.writerows(comparisons)
    comparable=[r for r in comparisons if r['whole_next_cycle_observed']]
    natural_by_case=defaultdict(list)
    for row in comparable:natural_by_case[row['record_id']].append(row)
    natural_nonmonotonic=[]
    for key,rr in natural_by_case.items():
        rr.sort(key=lambda r:r['copies'])
        if any(a['cached_cycle_mean_probability']>b['cached_cycle_mean_probability'] for a,b in zip(rr,rr[1:])):
            natural_nonmonotonic.append(key)
    result={'created_utc':now(),'source':'Frozen natural greedy traces vs constructed-history prefill probes',
        'identical_history_comparisons':len(comparisons),
        'next_token_disagreements':[r for r in comparisons if not r['next_token_matches']],
        'complete_next_cycles_comparable':len(comparable),
        'natural_trace_nonmonotonic_cases':natural_nonmonotonic,
        'max_abs_TP_difference':max(abs(r['cached_cycle_mean_probability']-r['prefill_cycle_mean_probability']) for r in comparable),
        'limit':'Natural traces record only chosen-token scores. Differences identify execution-path sensitivity; attributing them specifically to BF16 rounding is an inference, not a FP32 ablation.',
        'selection_limit':'Natural cycles were selected from repeated outputs; WR=1 in already observed complete cycles is true by selection, not independent evidence of future repetition.'}
    save_json(ROOT/'analysis/cached_vs_prefill.json',result)
    print(result)

if __name__=='__main__':main()
