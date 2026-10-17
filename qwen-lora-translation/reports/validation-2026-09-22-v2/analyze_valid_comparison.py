#!/usr/bin/env python3
"""Paired validation comparison with corpus metrics and group bootstrap."""
import argparse
from collections import Counter
from importlib import metadata
import json
from pathlib import Path
import shutil

import numpy as np
from sacrebleu.metrics import BLEU, CHRF
from corpus_rules import syntax_flags
from sft_support import read_jsonl, sha, write_json


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--comet-run',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    root=Path(__file__).resolve().parents[1];generation=root/'runs/2026-09-22_valid_ab_01'
    deepseek=root/'runs/2026-09-22_valid_deepseek_01'
    cm=json.loads((args.comet_run/'run-manifest.json').read_text())
    if cm['status']!='complete':raise ValueError('Require completed COMET run')
    for directory in (generation,deepseek,args.comet_run):
        m=json.loads((directory/'run-manifest.json').read_text())
        if m['status']!='complete':raise ValueError('Incomplete source run')
        for f in m['inputs']+m['outputs']:
            if sha(root.parent/f['path'])!=f['sha256']:raise ValueError('Changed source artifact: '+f['path'])
    data=read_jsonl(root/'data/prepared/ek2-real-v0.1/canonical/valid.jsonl');ids=[r['segment_id'] for r in data]
    config=json.loads((args.comet_run/'inputs/config.json').read_text())
    if sha(root/'data/prepared/ek2-real-v0.1/canonical/valid.jsonl')!=config['reference_sha256']:raise ValueError('Reference drift after scoring')
    outputs={a:read_jsonl(generation/f'outputs/{a}.local.jsonl') for a in ('base','sft')}
    outputs['deepseek']=read_jsonl(deepseek/'outputs/deepseek.local.jsonl')
    if len(data)!=200 or any([r['segment_id'] for r in v]!=ids for v in outputs.values()):raise ValueError('Generation coverage mismatch')
    scores=read_jsonl(args.comet_run/'outputs/comet_scores.jsonl')
    expected={(arm,sid) for arm in outputs for sid in ids}
    if len(scores)!=600 or {(s['arm'],s['segment_id']) for s in scores}!=expected:raise ValueError('Score coverage mismatch')
    comet={(s['arm'],s['segment_id']):s['comet'] for s in scores}
    expected_groups={r['segment_id']:r['leakage_group_id'] for r in data}
    if any(s['group_id']!=expected_groups[s['segment_id']] for s in scores):raise ValueError('Score group mismatch')
    if any(o['group_id']!=expected_groups[o['segment_id']] for values in outputs.values() for o in values):raise ValueError('Generation group mismatch')
    if not all(np.isfinite(s['comet']) for s in scores):raise ValueError('Nonfinite COMET score')
    refs=[r['target'] for r in data];texts={a:[r['raw_text'].strip() for r in outputs[a]] for a in outputs}
    metrics={'BLEU':BLEU(tokenize='zh',smooth_method='exp',effective_order=False),'chrF':CHRF(char_order=6,word_order=0,beta=2)}
    all_groups=sorted({r['leakage_group_id'] for r in data});groups=[[i for i,r in enumerate(data) if r['leakage_group_id']==g] for g in all_groups]
    rng=np.random.default_rng(42);draws=rng.integers(0,len(groups),size=(2000,len(groups)))
    counts=np.array([np.bincount(draw,minlength=len(groups)) for draw in draws]);ns=np.array([len(g) for g in groups]);denominators=counts@ns
    aggregates={};bootstrap={};audit=[];signatures={}
    for name,metric in metrics.items():
        aggregates[name]={};bootstrap[name]={}
        for arm in outputs:
            score=metric.corpus_score(texts[arm],[refs]).score;aggregates[name][arm]=score
            stats=np.array(metric._extract_corpus_statistics(texts[arm],[refs]),dtype=np.int64)
            grouped=np.array([stats[g].sum(axis=0) for g in groups]);resampled=counts@grouped
            recomputed=metric._aggregate_and_compute([stats.sum(axis=0).tolist()]).score
            if abs(recomputed-score)>1e-10:raise ValueError('Full-corpus sufficient-statistic mismatch')
            bootstrap[name][arm]=np.array([metric._aggregate_and_compute([s.tolist()]).score for s in resampled])
            # Cross-check fast grouped sums against the public corpus API.
            for iteration in (0,17,1999):
                selected=[i for group in draws[iteration] for i in groups[group]]
                direct=metric.corpus_score([texts[arm][i] for i in selected],[[refs[i] for i in selected]]).score
                if abs(direct-bootstrap[name][arm][iteration])>1e-10:raise ValueError('Bootstrap aggregation mismatch')
            audit.append(name+'/'+arm+': corpus and 3 resamples match public API')
        signatures[name]=str(metric.get_signature())
    aggregates['COMET']={};bootstrap['COMET']={}
    for arm in outputs:
        values=np.array([comet[arm,i] for i in ids]);aggregates['COMET'][arm]=float(values.mean())
        bootstrap['COMET'][arm]=(counts@np.array([values[g].sum() for g in groups]))/denominators
    comparisons={}
    contrasts={}
    for contrast,other in [('sft_minus_base','base'),('sft_minus_deepseek','deepseek')]:
        contrasts[contrast]={}
        for name in aggregates:
            deltas=bootstrap[name]['sft']-bootstrap[name][other];lo,hi=np.quantile(deltas,[.025,.975])
            contrasts[contrast][name]={'delta':aggregates[name]['sft']-aggregates[name][other],
                'paired_group_bootstrap_95_percent':[float(lo),float(hi)]}
    for name in aggregates:
        delta=bootstrap[name]['sft']-bootstrap[name]['base'];lo,hi=np.quantile(delta,[.025,.975])
        comparisons[name]={**aggregates[name],'delta_sft_minus_base':aggregates[name]['sft']-aggregates[name]['base'],'paired_group_bootstrap_95_percent':[float(lo),float(hi)]}
    selected=json.loads((generation/'inputs/review_sample_ids.json').read_text())['ids'];selected_set=set(selected)
    records=[];diagnostics={arm:Counter() for arm in outputs}
    for i,r in enumerate(data):
        entry={'segment_id':r['segment_id'],'key':r['key'],'module':r['module'],'group_id':r['leakage_group_id'],
               'source':r['source'],'reference':r['target'],**{a:texts[a][i] for a in outputs},
               'random_review_sample':r['segment_id'] in selected_set,'source_words':r['annotation']['source_words']}
        for arm in outputs:
            o=outputs[arm][i];flags=syntax_flags(r['source'],texts[arm][i]);entry[arm+'_format_risk_flags']=flags
            entry[arm+'_COMET']=comet[arm,r['segment_id']];entry[arm+'_chrF']=metrics['chrF'].sentence_score(texts[arm][i],[r['target']]).score
            diagnostics[arm].update(records=1,exceptions=o['status']!='ok',empty=not bool(texts[arm][i]),length_cap=o.get('stop_reason') in ('max_tokens','length'),normal_stop=o.get('stop_reason') in ('eos','stop'),format_risk=bool(flags),thinking_marker=any(t in texts[arm][i] for t in ('<think>','</think>')),output_tokens=o.get('output_tokens',0) or 0)
        entry['COMET_delta']=entry['sft_COMET']-entry['base_COMET'];entry['chrF_delta']=entry['sft_chrF']-entry['base_chrF'];entry['same_output']=entry['base']==entry['sft'];records.append(entry)
        entry['COMET_delta_vs_deepseek']=entry['sft_COMET']-entry['deepseek_COMET']
    def diverse_extremes(reverse,field='COMET_delta'):
        result=[];seen=set()
        for r in sorted(records,key=lambda r:(r[field],r['segment_id']),reverse=reverse):
            if (reverse and r[field]<=0) or (not reverse and r[field]>=0):continue
            if r['group_id'] not in seen:
                result.append(r['segment_id']);seen.add(r['group_id'])
            if len(result)==6:break
        return result
    examples={'random_100_ids':selected,'score_increase_examples':diverse_extremes(True),'score_decrease_examples':diverse_extremes(False),
              'sft_above_deepseek_examples':diverse_extremes(True,'COMET_delta_vs_deepseek'),'sft_below_deepseek_examples':diverse_extremes(False,'COMET_delta_vs_deepseek'),
              'extreme_selection':'6 distinct groups in each direction, ranked by COMET change; illustrative metric-selected cases, not an unbiased quality sample'}
    summary={'scope':'VALIDATION DEVELOPMENT PREVIEW; checkpoint selected on this split','n':200,'groups':len(groups),
        'group_sizes':dict(zip(all_groups,map(int,ns))),'metrics':comparisons,'contrasts':contrasts,'signatures':signatures,
        'bootstrap':{'unit':'leakage_group_id','resamples':2000,'seed':42,'same_group_draws_for_all_arms':True,'interval':'percentile 2.5/97.5; descriptive, selection bias remains'},
        'diagnostics':{k:dict(v) for k,v in diagnostics.items()},'identical_outputs':sum(r['same_output'] for r in records),
        'COMET_change_counts':{'higher':sum(r['COMET_delta']>1e-8 for r in records),'lower':sum(r['COMET_delta']< -1e-8 for r in records),'equal_within_1e_8':sum(abs(r['COMET_delta'])<=1e-8 for r in records)},
        'integrity_audit':audit,'packages':{p:metadata.version(p) for p in ('sacrebleu','unbabel-comet','numpy')},
        'deepseek_generation':json.loads((deepseek/'outputs/summary.json').read_text()),
        'incomplete_matrix':{'C':'NOT_TRAINED','D':'NOT_TRAINED','F':'NOT_TRAINED','condition_1':'SHARED_ASSETS_NOT_FROZEN','all_final_test_cells':'NOT_RUN'},
        'interpretation':'Metric differences are not translation accuracy or independent human quality judgments. No final-test, generalization or complete-matrix claim.',
        'sources':{'generation_manifest_sha256':sha(generation/'run-manifest.json'),'deepseek_manifest_sha256':sha(deepseek/'run-manifest.json'),'comet_manifest_sha256':sha(args.comet_run/'run-manifest.json')}}
    args.output.mkdir(exist_ok=False);write_json(args.output/'summary.json',summary);write_json(args.output/'comparison.local.json',records);write_json(args.output/'example_selection.json',examples)
    write_json(args.output/'bootstrap_deltas.json',{contrast:{k:(v['sft']-v[other]).tolist() for k,v in bootstrap.items()} for contrast,other in [('sft_minus_base','base'),('sft_minus_deepseek','deepseek')]})
    shutil.copyfile(__file__,args.output/'analyze_valid_comparison.py');shutil.copyfile(Path(__file__).with_name('corpus_rules.py'),args.output/'corpus_rules.py')
    print(json.dumps({'metrics':comparisons,'diagnostics':summary['diagnostics'],'n':200,'groups':len(groups)},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
