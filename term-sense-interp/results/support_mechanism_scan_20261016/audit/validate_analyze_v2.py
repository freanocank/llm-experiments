"""Independent offline verification and full-site summary; no runner import."""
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
    design=json.loads((HERE/'frozen/design.json').read_text())
    run=HERE/'runs/qwen7b_base_plain'
    rows=read(run/'records.jsonl')
    specs=read(HERE/'frozen/observations.jsonl')+read(HERE/'frozen/patches.jsonl')
    by_id={r['record_id']:r for r in rows}
    checks=[]
    def check(name,condition):
        checks.append(dict(check=name,passed=bool(condition)))
    check('expected_keys',len(rows)==len(by_id)==298 and set(by_id)=={r['record_id'] for r in specs})
    for category,folder in [('first_batch',FIRST),('data',HERE/'frozen'),('code',HERE/'code')]:
        for name,digest in design[category+'_sha256'].items():
            check(category+':'+name,sha(folder/name)==digest)
    manifest=json.loads((run/'records.run.json').read_text())
    status=json.loads((HERE/'status.json').read_text())
    check('complete',status['status']==manifest['status']=='complete' and status['completed_units']==manifest['completed_units']==298)
    check('manifest_expected_keys',{x[0] for x in manifest['identity']['expected_keys']}==set(by_id))
    check('manifest_design',manifest['identity']['settings']['design_sha256']==sha(HERE/'frozen/design.json'))
    for name,digest in manifest['identity']['model_config_tokenizer_sha256'].items():
        check('model_small:'+name,sha(Path(design['model'])/name)==digest)
    for name,identity in manifest['identity']['weight_file_stats'].items():
        path=Path(design['model'])/name
        stat=path.stat()
        check('weight_stats:'+name,[str(path.resolve()),stat.st_size,stat.st_mtime_ns]==identity)
    for name,digest in manifest['identity']['settings']['helper_sha256'].items():
        check('helper:'+name,sha(ROOT/'scripts'/name)==digest)
    tok=AutoTokenizer.from_pretrained(design['model'],local_files_only=True)
    first_rows={r['record_id']:r for r in read(FIRST/'runs/qwen7b_base_plain/records.jsonl')}
    for r in rows:
        rid=r['record_id']
        check('prompt:'+rid,tok(r['prompt'],add_special_tokens=False)['input_ids']==r['prompt_token_ids'])
        check('tensor_hash:'+rid,sha(run/'tensors'/f'{rid}.pt')==r['tensor_sha256'])
        check('decode:'+rid,tok.decode(r['generated_token_ids'],skip_special_tokens=True)==r['gen'])
        check('margin:'+rid,r['first']['margin']==r['first']['gaming_logit']-r['first']['everyday_logit'])
        top_score=max(t['logit'] for t in r['first']['top10'])
        tied_ids=[t['id'] for t in r['first']['top10'] if t['logit']==top_score]
        check('raw_greedy:'+rid,r['generated_token_ids'][0]==r['first']['selected_token_id'] and r['trace'][0]['raw_logit']==top_score and r['first']['selected_token_id']==min(tied_ids))
        check('bounded_generation:'+rid,1<=len(r['generated_token_ids'])<=8 and len(r['trace'])==len(r['generated_token_ids']))
        capture=torch.load(run/'tensors'/f'{rid}.pt',weights_only=True,map_location='cpu')
        check('finite_capture:'+rid,all(torch.isfinite(x).all().item() for x in capture.values() if isinstance(x,torch.Tensor)))
        if r['family']!='patch':
            old=first_rows[rid]
            old_capture=torch.load(FIRST/'runs/qwen7b_base_plain/tensors'/f'{rid}.pt',weights_only=True)
            check('exact_repeated_baseline:'+rid,r['first']==old['first'] and r['generated_token_ids']==old['generated_token_ids'] and all(torch.equal(v,old_capture[k]) for k,v in capture.items()))
            continue
        check('patch_location:'+rid,r['hook_calls']=={'intervention':1} and r['nonlast_unchanged'])
        target=torch.load(run/'tensors'/f"{r['target_record_id']}.pt",weights_only=True)
        donor=torch.load(run/'tensors'/f"{r['source_record_id']}.pt",weights_only=True)
        key=f"b{r['block']:02d}_{r['component']}"
        check('original_vector:'+rid,torch.equal(capture['original'],target[key]) and r['original_matches_saved'])
        distance=float((capture['used'].float()-capture['original'].float()).norm())
        check('actual_distance:'+rid,abs(distance-r['intervention_distance'])<1e-6 and abs(distance-r['intended_distance'])<1e-6 and r['used_matches_planned'])
        if r['kind']=='random':
            check('random_distance:'+rid,.95<=distance/r['reference_distance']<=1.05)
            direction=torch.randn(target[key].shape,generator=torch.Generator().manual_seed(r['seed']))
            expected=(target[key].float()+direction/direction.norm()*r['reference_distance']).to(target[key].dtype)
            check('seeded_random_vector:'+rid,torch.equal(capture['used'],expected))
        else:
            check('donor_vector:'+rid,torch.equal(capture['used'],donor[key]))
        if r['kind']=='self':
            baseline=by_id[r['target_record_id']]
            check('self_exact:'+rid,distance==0 and r['first']==baseline['first'] and r['generated_token_ids']==baseline['generated_token_ids'])
    evidence=HERE/'evidence'
    evidence.mkdir(exist_ok=True)
    verification=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',
        checked_utc=datetime.now(timezone.utc).isoformat(),passed=sum(c['passed'] for c in checks),total=len(checks),
        generation_units=298,scope='独立校验程序；非独立人工语义判断。',checks=checks)
    save(evidence/'independent_verification.json',verification)
    if verification['status']!='passed':
        raise SystemExit('Independent verification failed')
    # Merge disjoint patch sites; repeated baselines remain separate run units.
    all_rows=rows+[r for r in first_rows.values() if r['family']=='patch']
    site_map={}
    for r in all_rows:
        if r['family']=='patch':
            site_map.setdefault((r['block'],r['component']),{})[r['kind']]=r
    assert len(site_map)==81 and all(set(v)=={'forward','reverse','self','random'} for v in site_map.values())
    base_margin=by_id['factorial_0000']['first']['margin']
    mixed_margin=by_id['factorial_1111']['first']['margin']
    table=[]
    for (block,component),variants in sorted(site_map.items()):
        f,r,s,n=[variants[k] for k in ['forward','reverse','self','random']]
        table.append(dict(block=block,component=component,
            forward_first_line=f['gen_first_line'],forward_margin=f['first']['margin'],
            forward_delta=f['first']['margin']-base_margin,
            reverse_first_line=r['gen_first_line'],reverse_margin=r['first']['margin'],
            reverse_delta=r['first']['margin']-mixed_margin,
            random_first_line=n['gen_first_line'],random_margin=n['first']['margin'],
            random_delta=n['first']['margin']-base_margin,
            self_exact=s['generated_token_ids']==by_id['factorial_0000']['generated_token_ids'],
            forward_record_id=f['record_id'],reverse_record_id=r['record_id']))
    analysis=HERE/'analysis'
    analysis.mkdir(exist_ok=True)
    with (analysis/'all_sites.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    summary=dict(first_batch_generations=52,scan_batch_generations=298,total_generations=350,
        observations_including_two_repeats=26,patches=324,sites=81,
        scan_verification={k:verification[k] for k in ['status','passed','total']},
        all_sites=table,
        forward_auxiliary=[r for r in table if r['forward_first_line']=='辅助'],
        reverse_support=[r for r in table if r['reverse_first_line']=='支持'],
        random_changed_firstline=[r for r in table if r['random_first_line']!='支持'],
        raw_records_sha256=sha(run/'records.jsonl'),first_raw_records_sha256=sha(FIRST/'runs/qwen7b_base_plain/records.jsonl'))
    save(analysis/'summary.json',summary)
    print(json.dumps({k:summary[k] for k in ['total_generations','patches','sites','scan_verification']},ensure_ascii=False))
    print('FORWARD AUXILIARY',[(r['block'],r['component'],r['forward_margin']) for r in summary['forward_auxiliary']])
    print('REVERSE SUPPORT',[(r['block'],r['component'],r['reverse_margin']) for r in summary['reverse_support']])
    print('RANDOM CHANGED',[(r['block'],r['component'],r['random_first_line']) for r in summary['random_changed_firstline']])


if __name__=='__main__':
    main()
