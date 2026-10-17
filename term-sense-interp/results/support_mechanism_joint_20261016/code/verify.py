"""Offline checks for joint patches, independent of the inference function."""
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


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def main():
    run=HERE/'runs/qwen7b_base_plain'
    design=json.loads((HERE/'frozen/design.json').read_text())
    rows=read(run/'records.jsonl')
    by_id={r['record_id']:r for r in rows}
    specs=read(HERE/'frozen/observations.jsonl')+read(HERE/'frozen/patches.jsonl')
    checks=[]
    def check(name,condition):
        checks.append(dict(check=name,passed=bool(condition)))
    check('keys',len(rows)==len(by_id)==62 and set(by_id)=={r['record_id'] for r in specs})
    for category,folder in [('source',ROOT),('data',HERE/'frozen'),('code',HERE/'code')]:
        for name,digest in design[category+'_sha256'].items():
            check(category+':'+name,sha(folder/name)==digest)
    status=json.loads((HERE/'status.json').read_text())
    manifest=json.loads((run/'records.run.json').read_text())
    check('complete',status['status']==manifest['status']=='complete' and status['completed_units']==manifest['completed_units']==62)
    check('manifest_design',manifest['identity']['settings']['design_sha256']==sha(HERE/'frozen/design.json'))
    check('manifest_keys',{x[0] for x in manifest['identity']['expected_keys']}==set(by_id))
    for name,digest in manifest['identity']['model_config_tokenizer_sha256'].items():
        check('model_small:'+name,sha(Path(design['model'])/name)==digest)
    for name,identity in manifest['identity']['weight_file_stats'].items():
        path=Path(design['model'])/name
        stat=path.stat()
        check('weight_stats:'+name,[str(path.resolve()),stat.st_size,stat.st_mtime_ns]==identity)
    for name,digest in manifest['identity']['settings']['helper_sha256'].items():
        check('helper:'+name,sha(ROOT/'scripts'/name)==digest)
    tok=AutoTokenizer.from_pretrained(design['model'],local_files_only=True)
    old={r['record_id']:r for r in read(FIRST/'runs/qwen7b_base_plain/records.jsonl')}
    for r in rows:
        rid=r['record_id']
        capture=torch.load(run/'tensors'/f'{rid}.pt',weights_only=True)
        check('hash:'+rid,sha(run/'tensors'/f'{rid}.pt')==r['tensor_sha256'])
        check('prompt:'+rid,tok(r['prompt'],add_special_tokens=False)['input_ids']==r['prompt_token_ids'])
        check('decode:'+rid,tok.decode(r['generated_token_ids'],skip_special_tokens=True)==r['gen'])
        check('margin:'+rid,r['first']['margin']==r['first']['gaming_logit']-r['first']['everyday_logit'])
        check('bound:'+rid,len(r['trace'])==len(r['generated_token_ids'])<=8)
        top=max(t['logit'] for t in r['first']['top10'])
        check('raw_argmax:'+rid,r['generated_token_ids'][0]==r['first']['selected_token_id']==min(t['id'] for t in r['first']['top10'] if t['logit']==top) and r['trace'][0]['raw_logit']==top)
        if r['family']!='joint':
            reference=torch.load(FIRST/'runs/qwen7b_base_plain/tensors'/f'{rid}.pt',weights_only=True)
            check('baseline_exact:'+rid,r['first']==old[rid]['first'] and r['generated_token_ids']==old[rid]['generated_token_ids'] and all(torch.equal(v,reference[k]) for k,v in capture.items()))
            continue
        expected_sites={f"b{s['block']:02d}_{s['component']}" for s in r['sites']}
        check('sites_once:'+rid,set(capture)==set(r['hook_calls'])==expected_sites and all(c==1 for c in r['hook_calls'].values()))
        check('nonlast:'+rid,r['nonlast_unchanged'] and all(v['nonlast_unchanged'] for v in capture.values()))
        donor=torch.load(run/'tensors'/f"{r['source_record_id']}.pt",weights_only=True)
        forward=torch.load(run/'tensors'/f"joint_{r['mask']}_forward.pt",weights_only=True)
        for index,(key,v) in enumerate(capture.items()):
            distance=float((v['used'].float()-v['original'].float()).norm())
            check('distance:'+rid+':'+key,abs(distance-v['distance'])<1e-6 and torch.isfinite(v['used']).all().item())
            if r['kind'] in ['forward','reverse']:
                check('donor:'+rid+':'+key,torch.equal(v['used'],donor[key]))
            elif r['kind']=='self':
                check('identity:'+rid+':'+key,torch.equal(v['used'],v['original']))
            else:
                radius=forward[key]['distance']
                direction=torch.randn(v['original'].shape,generator=torch.Generator().manual_seed(r['seed']+index))
                expected=(v['original'].float()+direction/direction.norm()*radius).to(v['original'].dtype)
                check('random:'+rid+':'+key,.95<=distance/radius<=1.05 and torch.equal(v['used'],expected))
        if r['kind']=='self':
            baseline=by_id[r['target_record_id']]
            check('self_exact:'+rid,r['first']==baseline['first'] and r['generated_token_ids']==baseline['generated_token_ids'])
    evidence=HERE/'evidence'
    evidence.mkdir(exist_ok=True)
    result=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',
                checked_utc=datetime.now(timezone.utc).isoformat(),passed=sum(c['passed'] for c in checks),total=len(checks),
                scope='独立校验程序；非独立人工语义评价。',generation_units=62,checks=checks)
    (evidence/'independent_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    if result['status']!='passed':
        raise SystemExit('Joint verification failed')
    table=[]
    for number in range(16):
        mask=''.join(str((number>>i)&1) for i in range(4))
        f=by_id[f'joint_{mask}_forward'] if number else by_id['factorial_0000']
        r=by_id[f'joint_{mask}_reverse'] if number else by_id['factorial_1111']
        n=by_id[f'joint_{mask}_random'] if number else by_id['factorial_0000']
        table.append(dict(mask=mask,forward_first_line=f['gen_first_line'],forward_margin=f['first']['margin'],
            reverse_first_line=r['gen_first_line'],reverse_margin=r['first']['margin'],
            random_first_line=n['gen_first_line'],random_margin=n['first']['margin']))
    analysis=HERE/'analysis'
    analysis.mkdir(exist_ok=True)
    with (analysis/'all_combinations.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    summary=dict(generations=62,combined_generations=412,patches=60,combined_patches=384,
        site_bit_order=design['sites_in_bit_order'],all_combinations=table,
        verification={k:result[k] for k in ['status','passed','total']},raw_records_sha256=sha(run/'records.jsonl'))
    (analysis/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:summary[k] for k in ['combined_generations','combined_patches','verification']},ensure_ascii=False))
    print(json.dumps(table,ensure_ascii=False))


if __name__=='__main__':
    main()
