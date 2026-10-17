"""Independent verification of sentence transfers and trajectory replay."""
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
PATHS=ROOT/'results/support_input_paths_20261016'
MED=ROOT/'results/support_sentence_mediation_20261016'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def main():
    run=HERE/'runs/qwen7b_base_plain'
    design=json.loads((HERE/'frozen/design.json').read_text())
    specs={r['record_id']:r for r in read(HERE/'frozen/records.jsonl')}
    rows=read(run/'records.jsonl')
    by_id={r['record_id']:r for r in rows}
    prior={r['record_id']:r for r in read(PATHS/'runs/qwen7b_base_plain/records.jsonl')}
    checks=[]
    def check(name,condition,**extra):
        checks.append(dict(check=name,passed=bool(condition),**extra))
    def load(rid):
        return torch.load(run/'tensors'/f'{rid}.pt',weights_only=True,map_location='cpu')
    check('keys',len(rows)==len(by_id)==219 and set(by_id)==set(specs))
    for category,folder in [('source',ROOT),('data',HERE/'frozen'),('code',HERE/'code')]:
        for name,digest in design[category+'_sha256'].items():
            check(category+':'+name,sha(folder/name)==digest)
    status=json.loads((HERE/'status.json').read_text())
    manifest=json.loads((run/'records.run.json').read_text())
    check('complete',status['status']==manifest['status']=='complete' and status['completed_units']==manifest['completed_units']==219)
    check('manifest_design',manifest['identity']['settings']['design_sha256']==sha(HERE/'frozen/design.json'))
    check('manifest_keys',{x[0] for x in manifest['identity']['expected_keys']}==set(by_id))
    for name,digest in manifest['identity']['model_config_tokenizer_sha256'].items():
        check('model_small:'+name,sha(Path(design['model'])/name)==digest)
    for name,identity in manifest['identity']['weight_file_stats'].items():
        p=Path(design['model'])/name
        stat=p.stat()
        check('weights:'+name,[str(p.resolve()),stat.st_size,stat.st_mtime_ns]==identity)
    for name,digest in manifest['identity']['settings']['helper_sha256'].items():
        check('helper:'+name,sha(ROOT/'scripts'/name)==digest)
    tok=AutoTokenizer.from_pretrained(design['model'],local_files_only=True)
    weights=torch.load(FIRST/'runs/qwen7b_base_plain/readout_weights.pt',weights_only=True)
    w=weights['gaming'].double()-weights['everyday'].double()
    bank={r['baseline_key']:load(r['record_id']) for r in rows if r['mode']=='baseline'}
    max_error=0.
    for r in rows:
        rid=r['record_id']
        spec=specs[rid]
        capture=load(rid)
        check('hash:'+rid,sha(run/'tensors'/f'{rid}.pt')==r['tensor_sha256'])
        check('frozen_record:'+rid,all(r[k]==v for k,v in spec.items()))
        check('tokens:'+rid,tok(r['prompt'],add_special_tokens=False)['input_ids']==r['prompt_token_ids'])
        check('decode:'+rid,tok.decode(r['generated_token_ids'],skip_special_tokens=True)==r['gen'])
        check('margin:'+rid,r['first']['margin']==r['first']['gaming_logit']-r['first']['everyday_logit'])
        maximum=max(x['logit'] for x in r['first']['top10'])
        check('argmax:'+rid,r['generated_token_ids'][0]==r['first']['selected_token_id']==
              min(x['id'] for x in r['first']['top10'] if x['logit']==maximum) and r['trace'][0]['raw_logit']==maximum)
        check('bound:'+rid,1<=len(r['generated_token_ids'])<=8 and len(r['trace'])==len(r['generated_token_ids']))
        check('mask_calls:'+rid,len(r['mask_hook_calls'])==28 and all(x==1 for x in r['mask_hook_calls'].values()))
        n=len(r['prompt_token_ids'])
        mask=torch.ones((n,n),dtype=torch.bool).tril()
        if r['sentence_blocked']:
            q,k=torch.tensor(r['sentence_positions']),torch.tensor(r['demo_positions'])
            mask[q[:,None],k[None,:]]=False
        check('mask:'+rid,torch.equal(mask,capture['attention_mask']) and bool(mask.any(-1).all()) and not bool(mask.triu(1).any()))
        error=abs(float(capture['final_norm'].double()@w)-r['first']['margin'])
        max_error=max(max_error,error)
        check('norm_readout:'+rid,error<=design['checks']['saved_norm_readout_margin_error'],error=error)
        if r['mode']=='baseline':
            ref=prior[r['prior_record_id']]
            check('prior_baseline:'+rid,r['first']==ref['first'] and r['generated_token_ids']==ref['generated_token_ids'])
            check('full_baseline_states:'+rid,set(capture['sentence_states'])==set(range(1,29)) and
                  set(capture['suffix_states'])==set(range(1,29)))
            continue
        layers={r['block']} if r['mode']=='span' else set(range(1,29))
        check('patch_calls:'+rid,set(map(int,r['patch_hook_calls']))==layers and all(x==1 for x in r['patch_hook_calls'].values()) and
              set(capture['interventions'])==layers)
        relative=[r['sentence_positions'].index(i) for i in r['selected_positions']]
        for block,v in capture['interventions'].items():
            distance=float((v['used'].float()-v['original'].float()).norm())
            check(f'distance:{rid}:{block}',abs(distance-v['distance'])<1e-6 and v['nonselected_unchanged'] and torch.isfinite(v['used']).all().item())
            if r['mode']=='span':
                original=bank[r['target_baseline']]['sentence_states'][block][relative]
                check(f'span_original:{rid}:{block}',torch.equal(v['original'],original))
            if r['kind'] in ['forward','reverse','rescue_B','natural_A']:
                donor=bank[r['source_baseline']]['sentence_states'][block][relative]
                check(f'donor:{rid}:{block}',torch.equal(v['used'],donor))
            elif r['kind']=='self':
                check(f'self_vector:{rid}:{block}',torch.equal(v['used'],v['original']) and distance==0)
            else:
                if r['mode']=='span':
                    source=bank[r['source_baseline']]['sentence_states'][block][relative]
                    radius=float((source.float()-v['original'].float()).norm())
                else:
                    radius=load(f"replay_{r['group_mask']}_rescue_B")['interventions'][block]['distance']
                if r['kind']=='matched_A':
                    direction=bank['A_native']['sentence_states'][block][relative].float()-v['original'].float()
                else:
                    direction=torch.randn(v['original'].shape,generator=torch.Generator().manual_seed(r['seed']+block))
                expected=v['original'].clone() if radius==0 else (v['original'].float()+direction/direction.norm()*radius).to(v['original'].dtype)
                check(f'matched_direction:{rid}:{block}',torch.equal(v['used'],expected) and
                      (distance==0 if radius==0 else .95<=distance/radius<=1.05))
        if r['kind']=='self' or r['mode']=='span' and r['block']==28:
            baseline=by_id['baseline_'+r['target_baseline']]
            check('self_or_lastlayer_negative:'+rid,r['first']==baseline['first'] and
                  r['generated_token_ids']==baseline['generated_token_ids'] and
                  torch.equal(capture['final_norm'],bank[r['target_baseline']]['final_norm']))
    blocked_identity=all(torch.equal(bank['A_blocked']['sentence_states'][i],bank['B_blocked']['sentence_states'][i]) for i in range(1,29))
    check('blocked_A_B_sentence_identity',blocked_identity)
    parent_rows={r['record_id']:r for r in read(MED/'runs/qwen7b_base_plain/records.jsonl')}
    for kind in ['rescue_B','natural_A','matched_A','self']:
        current=by_id['replay_1111_'+kind]
        reference=parent_rows['replay_0100_'+kind]
        source=torch.load(MED/'runs/qwen7b_base_plain/tensors'/f"{reference['record_id']}.pt",weights_only=True)
        check('full_cue_reproduction:'+kind,current['first']==reference['first'] and
              current['generated_token_ids']==reference['generated_token_ids'] and
              torch.equal(load(current['record_id'])['final_norm'],source['final_norm']))
    evidence=HERE/'evidence'
    evidence.mkdir(exist_ok=True)
    verification=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',
        checked_utc=datetime.now(timezone.utc).isoformat(),passed=sum(c['passed'] for c in checks),total=len(checks),
        generation_units=219,scope='独立程序验收；语义解释仍需结合对照，非独立人工审评。',checks=checks)
    save(evidence/'independent_verification.json',verification)
    if verification['status']!='passed':
        print(json.dumps([x for x in checks if not x['passed']],ensure_ascii=False))
        raise SystemExit(1)
    one_shot=[]
    for block in range(1,29):
        row=dict(block=block)
        for kind in ['forward','natural_A','matched_A','self','random']:
            r=by_id[f'cue_span_b{block:02d}_{kind}']
            row[kind+'_token']=r['first']['selected_token']
            row[kind+'_margin']=r['first']['margin']
        one_shot.append(row)
    trajectories=[]
    for number in range(1,16):
        mask=''.join(str((number>>i)&1) for i in range(4))
        row=dict(mask=mask,positions=specs[f'replay_{mask}_rescue_B']['selected_positions'])
        for kind in ['rescue_B','natural_A','matched_A','self','random']:
            r=by_id[f'replay_{mask}_{kind}']
            row[kind+'_token']=r['first']['selected_token']
            row[kind+'_margin']=r['first']['margin']
        trajectories.append(row)
    summary=dict(generations=219,verification={k:verification[k] for k in ['status','passed','total']},
        one_shot=one_shot,trajectories=trajectories,groups=design['groups'],
        blocked_sentence_identity=blocked_identity,maximum_readout_error=max_error,
        raw_records_sha256=sha(run/'records.jsonl'))
    analysis=HERE/'analysis'
    analysis.mkdir(exist_ok=True)
    save(analysis/'summary.json',summary)
    for name,table in [('one_shot',one_shot),('natural_word_replays',trajectories)]:
        with (analysis/f'{name}.csv').open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(table[0]))
            writer.writeheader()
            writer.writerows(table)
    print(json.dumps(dict(verification=summary['verification'],maximum_readout_error=max_error),ensure_ascii=False))
    print('ONE SHOT AUX',[(r['block'],r['forward_margin'],r['natural_A_token'],r['matched_A_token'],r['random_token']) for r in one_shot if r['forward_token']=='辅助'])
    print('WORD REPLAY AUX',[(r['mask'],r['rescue_B_margin'],r['natural_A_token'],r['matched_A_token'],r['random_token']) for r in trajectories if r['rescue_B_token']=='辅助'])


if __name__=='__main__':
    main()
