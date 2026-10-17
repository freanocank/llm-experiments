"""Independent offline artifact checks. Does not import the inference runner."""
import hashlib
import itertools
import json
from datetime import datetime, timezone
from pathlib import Path

import torch
from transformers import AutoTokenizer

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def read(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    checks = []
    def check(name, condition, **detail):
        checks.append(dict(check=name, passed=bool(condition), **detail))
    frozen = HERE/'frozen'
    run = HERE/'runs/qwen7b_base_plain'
    design = json.loads((frozen/'design.json').read_text())
    specs = read(frozen/'observations.jsonl')+read(frozen/'patches.jsonl')
    rows = read(run/'records.jsonl')
    expected = [r['record_id'] for r in specs]
    actual = [r['record_id'] for r in rows]
    check('exact_expected_unique_keys', len(expected)==len(set(expected))==52 and len(actual)==len(set(actual))==52 and set(actual)==set(expected))
    by_id = {r['record_id']:r for r in rows}
    check('all16_factor_combinations', {r['mask'] for r in rows if r['family']=='factorial'}=={''.join(x) for x in itertools.product('01', repeat=4)})
    for category, folder in [('data',frozen),('code',HERE/'code'),('source',ROOT)]:
        for name, digest in design[category+'_sha256'].items():
            check(f'{category}_hash:{name}', sha(folder/name)==digest)
    manifest = json.loads((run/'records.run.json').read_text())
    status = json.loads((HERE/'status.json').read_text())
    check('run_complete', manifest['status']=='complete' and manifest['completed_units']==52 and status['status']=='complete' and status['completed_units']==52)
    check('manifest_expected_keys', {x[0] for x in manifest['identity']['expected_keys']}==set(expected))
    check('manifest_design', manifest['identity']['settings']['design_sha256']==sha(frozen/'design.json'))
    for name, digest in manifest['identity']['model_config_tokenizer_sha256'].items():
        check('model_config_tokenizer:'+name, sha(Path(design['model'])/name)==digest)
    for name, identity in manifest['identity']['weight_file_stats'].items():
        path=Path(design['model'])/name
        stat=path.stat()
        check('weight_file_stats:'+name, [str(path.resolve()),stat.st_size,stat.st_mtime_ns]==identity)
    for name, digest in manifest['identity']['settings']['helper_sha256'].items():
        check('helper_hash:'+name, sha(ROOT/'scripts'/name)==digest)
    tok=AutoTokenizer.from_pretrained(design['model'],local_files_only=True)
    for r in rows:
        rid = r['record_id']
        check('prompt_ids:'+rid, tok(r['prompt'],add_special_tokens=False)['input_ids']==r['prompt_token_ids'])
        check('tensor_hash:'+rid, sha(run/'tensors'/f'{rid}.pt')==r['tensor_sha256'])
        check('decoded_output:'+rid, tok.decode(r['generated_token_ids'],skip_special_tokens=True)==r['gen'])
        check('first_margin:'+rid, r['first']['gaming_logit']-r['first']['everyday_logit']==r['first']['margin'])
        check('first_token:'+rid, r['generated_token_ids'][0]==r['first']['selected_token_id'] and r['trace'][0]['token_id']==r['first']['selected_token_id'])
        check('generation_bound:'+rid, 1<=len(r['generated_token_ids'])<=8 and len(r['trace'])==len(r['generated_token_ids']))
        check('hooks_once:'+rid, all(x==1 for x in r['hook_calls'].values()))
        capture=torch.load(run/'tensors'/f'{rid}.pt',weights_only=True,map_location='cpu')
        check('finite_capture:'+rid, all(torch.isfinite(v).all().item() for v in capture.values() if isinstance(v,torch.Tensor)))
        if r['family']=='patch':
            check('patch_position_and_vectors:'+rid, r['nonlast_unchanged'] and r['original_matches_saved'] and r['used_matches_planned'] and r['hook_calls']=={'intervention':1})
            distance=float((capture['used'].float()-capture['original'].float()).norm())
            check('actual_distance:'+rid, abs(distance-r['intervention_distance'])<1e-6 and abs(distance-r['intended_distance'])<1e-6)
            if r['kind']=='self':
                baseline=by_id[r['target_record_id']]
                check('self_exact:'+rid,r['generated_token_ids']==baseline['generated_token_ids'] and r['first']==baseline['first'] and distance==0)
            if r['kind']=='random':
                check('random_distance_match:'+rid,.95<=distance/r['reference_distance']<=1.05)
            if r['kind'] in ['forward','reverse','self']:
                donor=torch.load(run/'tensors'/f"{r['source_record_id']}.pt",weights_only=True,map_location='cpu')
                check('actual_donor:'+rid,torch.equal(capture['used'],donor[f"b{r['block']:02d}_{r['component']}"]))
        else:
            check('complete_capture:'+rid,len(capture)==86 and len(r['hook_calls'])==85)
    measurement=json.loads((run/'measurement_checks.json').read_text())
    check('library_manual_measurement',measurement['same_selected_token'] and measurement['candidate_max_abs_error']<=design['checks']['direct_manual_firststep_max_candidate_error'])
    check('readout_weights_hash',sha(run/'readout_weights.pt')==status['readout_weights_sha256'])
    summary=json.loads((HERE/'analysis/summary.json').read_text())
    check('analysis_raw_binding',summary['raw_records_sha256']==sha(run/'records.jsonl'))
    check('projection_check',summary['projection_checks']['passed'],details=summary['projection_checks'])
    check('residual_reconstruction_check',summary['reconstruction_checks']['passed'],details=summary['reconstruction_checks'])
    check('shapley_efficiency',abs(sum(x['value'] for x in summary['shapley'])-summary['endpoint']['delta'])<1e-8)
    result=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',
                scope='独立校验程序；非独立人工语义复核。权重核对路径/大小/mtime，非远端真实性验证。',
                checked_utc=datetime.now(timezone.utc).isoformat(), generation_units=len(rows),
                passed=sum(c['passed'] for c in checks),total=len(checks),checks=checks)
    evidence=HERE/'evidence'
    evidence.mkdir(exist_ok=True)
    (evidence/'independent_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ['status','generation_units','passed','total']},ensure_ascii=False))
    if result['status']!='passed':
        raise SystemExit(1)


if __name__=='__main__':
    main()
