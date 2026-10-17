"""Model-free position, score-delta and cache-argmax checks; optional disk hashes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
NAMES=['2026-10-17_7b_fixed_transfer_01','2026-10-17_sentence_transfer_01','2026-10-17_geometry_restoration_01']


def digest(path):
    value=hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(4*1024*1024),b''):value.update(chunk)
    return value.hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--verify-models',action='store_true');args=parser.parse_args()
    checks=0;failures=[];summaries=[]
    def check(name,ok,**details):
        nonlocal checks
        checks+=1
        if not ok:failures.append({'name':name,**details})
    for name in NAMES:
        run=ROOT/'runs'/name;rows=[json.loads(x) for x in (run/'results.jsonl').read_text().splitlines()]
        protocol=json.loads((run/'frozen/protocol.json').read_text());cases={c['id']:c for c in [json.loads(x) for x in (run/'frozen/cases.jsonl').read_text().splitlines()]}
        base={r['sample_id']:r for r in rows if r['phase']=='baseline'}
        token_only=[];decoded_changes=0;sequence_changes=0
        for row in rows:
            case=cases[row['sample_id']]
            if row['phase']=='baseline':
                check('no_baseline_intervention',row['layer'] is None and row['alpha']==1. and row['hook'] is None,record=row['record_id'])
                continue
            site=row['condition_kind'];expected=case['function_position'] if site=='function_word' else case['readout_position'] if site=='readout' else case['target_position']
            check('actual_intervention_position',row['intervened_position']==expected==row['hook']['position'],record=row['record_id'])
            check('prefill_length_and_precision',row['hook']['sequence_length']==len(case['input_ids']) and row['hook']['dtype']=='torch.float32',record=row['record_id'])
            check('frozen_setting_binding',any(row['layer']==s['layer'] and row['alpha']==s['alpha'] for s in protocol['settings']),record=row['record_id'])
            if 'input_ids' in row:check('record_input_binding',row['input_ids']==case['input_ids'],record=row['record_id'])
            if 'candidates' in row:
                a=row['candidates'];b=base[row['sample_id']]['candidates']
                delta=(a['correct']['mean_logprob']-a['competing']['mean_logprob'])-(b['correct']['mean_logprob']-b['competing']['mean_logprob'])
                check('mean_candidate_delta',abs(delta-row['delta_mean_candidate_margin'])<1e-9,record=row['record_id'])
            else:check('sentence_has_no_word_candidate_score',protocol['kind']=='sentence' and 'candidate_margin' not in row,record=row['record_id'])
            text_changed=row['generation']['text']!=base[row['sample_id']]['generation']['text']
            decoded_changes+=text_changed;sequence_changes+=row['output_changed']
            if row['output_changed'] and not text_changed:token_only.append(row['record_id'])
        technical=json.loads((run/'technical-checks.json').read_text());pair_count=0;argmax_differences=[]
        for item in technical['checks']:
            if item['name']!='cached_vs_full_recompute':continue
            pair_count+=1
            with np.load(run/item['array_file']) as pair:
                check('cache_pair_finite',bool(np.isfinite(pair['cached']).all() and np.isfinite(pair['uncached']).all()),label=item['label'])
                if int(pair['cached'].argmax())!=int(pair['uncached'].argmax()):argmax_differences.append(item['label'])
        summaries.append({'run_id':name,'results_sha256':digest(run/'results.jsonl'),'records':len(rows),
                          'output_sequence_change_rows':sequence_changes,'decoded_text_change_rows':decoded_changes,
                          'token_only_change_records':token_only,'saved_cache_pairs':pair_count,'cache_argmax_differences':argmax_differences})
    control=ROOT/'diagnostics/2026-10-17_loader_equivalence_01'
    with np.load(control/'reference.npz') as a,np.load(control/'streamed.npz') as b:
        check('loader_first_vectors_binary_identical',a['logits'].dtype==b['logits'].dtype and a['logits'].tobytes()==b['logits'].tobytes())
    models=[]
    if args.verify_models:
        local=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/'local'
        paths=[ROOT/'runs/2026-10-17_radial_marked_cpu_fp32_03/frozen/model-identity.json',ROOT/'diagnostics/upstream-identity-7b-20261017.json']
        tasks=[]
        for source in paths:
            identity=json.loads(source.read_text());files=identity.get('files',identity['weights']+identity['configuration_files'])
            for entry in files:tasks.append((identity['model_id'],local/identity['model_id'].split('/')[-1]/entry['name'],entry))
        def inspect(task):
            model,path,entry=task
            return {'model_id':model,'name':entry['name'],'bytes':path.stat().st_size,
                    'sha256':digest(path),'expected_sha256':entry['sha256'],'expected_bytes':entry['bytes']}
        with ThreadPoolExecutor(max_workers=4) as pool:models=list(pool.map(inspect,tasks))
        for row in models:check('model_files_unchanged',row['sha256']==row['expected_sha256'] and row['bytes']==row['expected_bytes'],model=row['model_id'],file=row['name'])
    result={'status':'PASS' if not failures else 'FAIL','checks':checks,'errors':failures,'runs':summaries,
            'model_disk_identity_checks':models,'analysis_code_sha256':digest(Path(__file__)),
            'scope':'Supplementary numerical/metadata checks; no model execution or human semantic rating.'}
    (OUT/'supplementary-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'status':result['status'],'checks':checks,'runs':summaries},ensure_ascii=False))
    if failures:raise AssertionError(failures[:5])


if __name__=='__main__':main()
