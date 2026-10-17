"""Independent offline validation of attention edges, identities, and readouts."""
import csv
import hashlib
import json
from datetime import datetime,timezone
from pathlib import Path

import torch
from transformers import AutoTokenizer

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
FIRST=ROOT/'results/support_mechanism_20261016'


def read(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def main():
    run=HERE/'runs/qwen7b_base_plain'
    specs=read(HERE/'frozen/records.jsonl')
    rows=read(run/'records.jsonl')
    by_id={r['record_id']:r for r in rows}
    spec_ids={r['record_id']:r for r in specs}
    design=json.loads((HERE/'frozen/design.json').read_text())
    checks=[]
    def check(name,condition,**detail):
        checks.append(dict(check=name,passed=bool(condition),**detail))
    check('expected_keys',len(rows)==len(by_id)==design['generation_units'] and set(by_id)==set(spec_ids))
    for category,folder in [('source',ROOT),('data',HERE/'frozen'),('code',HERE/'code')]:
        for name,digest in design[category+'_sha256'].items():
            check(category+':'+name,sha(folder/name)==digest)
    manifest=json.loads((run/'records.run.json').read_text())
    status=json.loads((HERE/'status.json').read_text())
    check('complete',status['status']==manifest['status']=='complete' and
          status['completed_units']==manifest['completed_units']==design['generation_units'])
    check('manifest_design',manifest['identity']['settings']['design_sha256']==sha(HERE/'frozen/design.json'))
    check('manifest_expected_keys',{x[0] for x in manifest['identity']['expected_keys']}==set(by_id))
    for name,digest in manifest['identity']['model_config_tokenizer_sha256'].items():
        check('model_small:'+name,sha(Path(design['model'])/name)==digest)
    for name,identity in manifest['identity']['weight_file_stats'].items():
        path=Path(design['model'])/name
        stat=path.stat()
        check('weight_stats:'+name,[str(path.resolve()),stat.st_size,stat.st_mtime_ns]==identity)
    for name,digest in manifest['identity']['settings']['helper_sha256'].items():
        check('helper:'+name,sha(ROOT/'scripts'/name)==digest)
    for name,digest in manifest['identity']['settings']['implementation_sha256'].items():
        check('implementation:'+name,sha(Path(name))==digest)
    tok=AutoTokenizer.from_pretrained(design['model'],local_files_only=True)
    weights=torch.load(FIRST/'runs/qwen7b_base_plain/readout_weights.pt',weights_only=True)
    weight_difference=weights['gaming'].double()-weights['everyday'].double()
    old={r['record_id']:r for r in read(FIRST/'runs/qwen7b_base_plain/records.jsonl')}
    max_readout_error=0.
    for r in rows:
        rid=r['record_id']
        spec=spec_ids[rid]
        n=len(spec['prompt_token_ids'])
        capture=torch.load(run/'tensors'/f'{rid}.pt',weights_only=True,map_location='cpu')
        check('tensor_hash:'+rid,sha(run/'tensors'/f'{rid}.pt')==r['tensor_sha256'])
        check('frozen_input:'+rid,all(r[k]==v for k,v in spec.items()))
        check('tokens:'+rid,tok(r['prompt'],add_special_tokens=False)['input_ids']==spec['prompt_token_ids'])
        check('decode:'+rid,tok.decode(r['generated_token_ids'],skip_special_tokens=True)==r['gen'])
        check('margin:'+rid,r['first']['margin']==r['first']['gaming_logit']-r['first']['everyday_logit'])
        maximum=max(t['logit'] for t in r['first']['top10'])
        tied=[t['id'] for t in r['first']['top10'] if t['logit']==maximum]
        check('greedy:'+rid,r['generated_token_ids'][0]==r['first']['selected_token_id']==min(tied) and
              r['trace'][0]['raw_logit']==maximum)
        check('bounded:'+rid,1<=len(r['generated_token_ids'])<=8 and len(r['trace'])==len(r['generated_token_ids']))
        check('capture_once:'+rid,len(r['hook_calls'])==85 and all(x==1 for x in r['hook_calls'].values()))
        check('heads_once:'+rid,len(r['head_hook_calls'])==28 and all(x==1 for x in r['head_hook_calls'].values()) and
              set(capture['head_inputs'])==set(range(1,29)) and
              all(v.shape==(28,128) and torch.isfinite(v).all().item() for v in capture['head_inputs'].values()))
        actual=float(capture['final_norm'].double()@weight_difference)
        readout_error=abs(actual-r['first']['margin'])
        max_readout_error=max(max_readout_error,readout_error)
        check('saved_norm_readout:'+rid,readout_error<=design['checks']['saved_final_norm_readout_margin_max_abs_error'],error=readout_error)
        neutral=torch.ones((n,n),dtype=torch.bool).tril()
        expected=neutral.clone()
        if spec['mode']=='mask':
            q=torch.tensor(spec['query_positions'])
            k=torch.tensor(spec['key_positions'])
            expected[q[:,None],k[None,:]]=False
        check('actual_mask:'+rid,torch.equal(capture['neutral_mask'],neutral) and torch.equal(capture['blocked_mask'],expected))
        check('no_future_or_empty_row:'+rid,not bool(capture['blocked_mask'].triu(1).any()) and bool(capture['blocked_mask'].any(-1).all()))
        check('mask_layers_and_edges:'+rid,r['selected_mask_layers']==sorted(spec.get('masked_layers',[])) and
              r['blocked_edge_count']==int((neutral & ~expected).sum()))
        check('prefill_mask_calls:'+rid,(not r['mask_hook_calls'] if spec['mode']=='native' else
              len(r['mask_hook_calls'])==28 and all(x==1 for x in r['mask_hook_calls'].values())))
        if spec['family']=='path' and spec['condition']=='native':
            reference=old[spec['source_record_id']]
            check('historical_baseline:'+rid,r['first']==reference['first'] and r['generated_token_ids']==reference['generated_token_ids'])
        if spec['mode']=='neutral':
            baseline=by_id[spec.get('native_baseline_id',spec['label']+'__native')]
            candidate_error=max(abs(r['first'][key]-baseline['first'][key]) for key in ['everyday_logit','gaming_logit'])
            margin_error=abs(r['first']['margin']-baseline['first']['margin'])
            check('neutral_control:'+rid,r['first']['selected_token_id']==baseline['first']['selected_token_id'] and
                  candidate_error<=design['checks']['neutral_candidate_max_abs_error'] and
                  margin_error<=design['checks']['neutral_margin_max_abs_error'],
                  candidate_error=candidate_error,margin_error=margin_error)
    identities=[]
    for pair in design['strict_identities']:
        a,b=[by_id[pair[k]] for k in ['left','right']]
        x,y=[torch.load(run/'tensors'/f"{r['record_id']}.pt",weights_only=True) for r in [a,b]]
        layers_equal={str(block):torch.equal(x['full_region_states'][block],y['full_region_states'][block]) for block in range(1,29)}
        final_equal=torch.equal(x['final_norm'],y['final_norm'])
        first_equal=a['first']==b['first']
        check('strict_identity:'+pair['left']+':'+pair['right'],all(layers_equal.values()) and final_equal and first_equal)
        identities.append(dict(**pair,all_layers_equal=all(layers_equal.values()),layers_equal=layers_equal,
                               final_norm_equal=final_equal,first_equal=first_equal,first_token=a['first']['selected_token'],
                               margin=a['first']['margin'],same_entire_prefix=a['generated_token_ids']==b['generated_token_ids']))
    evidence=HERE/'evidence'
    evidence.mkdir(exist_ok=True)
    result=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checked_utc=datetime.now(timezone.utc).isoformat(),
                passed=sum(c['passed'] for c in checks),total=len(checks),generation_units=len(rows),
                scope='独立程序校验，非独立人工语义判断。',checks=checks)
    save(evidence/'independent_verification.json',result)
    if result['status']!='passed':
        print(json.dumps([c for c in checks if not c['passed']],ensure_ascii=False))
        raise SystemExit(1)
    table=[]
    for r in rows:
        if r['family'] in ['path','confirmation_path'] and r['mode']!='native':
            baseline=by_id[r['label']+'__neutral']
            table.append(dict(record_id=r['record_id'],family=r['family'],label=r['label'],condition=r['condition'],
                first_token=r['first']['selected_token'],margin=r['first']['margin'],
                neutral_first_token=baseline['first']['selected_token'],neutral_margin=baseline['first']['margin'],
                delta=r['first']['margin']-baseline['first']['margin'],
                sweep=r.get('sweep',''),boundary=r.get('boundary',''),source_record_id=r['source_record_id']))
    behavior=[dict(record_id=r['record_id'],group=r['group'],sentence=r['sentence'],
        first_token=r['first']['selected_token'],first_line=r['gen_first_line'],margin=r['first']['margin'],
        token_count=r['token_count'],expected_sense=r.get('expected_sense',''),
        example_condition=r.get('example_condition',''),sentence_id=r.get('sentence_id',''))
        for r in rows if r['family']=='behavior']
    summary=dict(generations=len(rows),verification={k:result[k] for k in ['status','passed','total']},
        identities=identities,maximum_saved_norm_readout_error=max_readout_error,
        primary_paths=[r for r in table if not r['sweep'] and r['family']=='path'],
        layer_sweeps=[r for r in table if r['sweep']],confirmation_paths=[r for r in table if r['family']=='confirmation_path'],
        behavior=behavior,raw_records_sha256=sha(run/'records.jsonl'))
    analysis=HERE/'analysis'
    analysis.mkdir(exist_ok=True)
    save(analysis/'summary.json',summary)
    for name,data in [('path_effects',table),('behavior',behavior)]:
        with (analysis/f'{name}.csv').open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    # Condition labels and scores are omitted for a separate Agent sense review.
    review=[dict(review_id=f'S{index:02d}',sentence=r['sentence'],translation=r['gen_first_line'],
                 first_token=r['first']['selected_token'])
            for index,r in enumerate([r for r in rows if r.get('group')=='new_sentence' and r['family']=='behavior'],1)]
    save(analysis/'sense_review_blinded.json',review)
    save(evidence/'sense_review_mapping.json',{f'S{index:02d}':r['record_id'] for index,r in enumerate(
        [r for r in rows if r.get('group')=='new_sentence' and r['family']=='behavior'],1)})
    print(json.dumps(dict(generations=len(rows),verification=summary['verification'],identities=identities,
                         maximum_readout_error=max_readout_error),ensure_ascii=False))


if __name__=='__main__':
    main()
