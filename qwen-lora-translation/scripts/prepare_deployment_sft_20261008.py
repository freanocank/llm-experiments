"""Register one same53-chosen-data SFT objective contrast; no GPU activity."""
import ast
import json
from collections import Counter
from pathlib import Path
from deployment_error_support_20261008 import ROOT,read,read_jsonl,save,item,verify,sha,utc,check_frozen

def main():
    check_frozen()
    q=ROOT/'reports/deployment-sft-queue-20261008';report=ROOT/'reports/deployment-sft-20261008'
    assert not q.exists(), 'Never recreate a registered scientific attempt.'
    review=read(ROOT/'reports/deployment-error-greedy-diagnostic-v2-20261008/semantic-review.json')
    assert review['status']=='ALL30_FULL_SOURCE_REFERENCE_NEW_OUTPUT_ACTUALLY_READ_NOT_HUMAN_GOLD'
    assert review['original_selected_specific_error_fixed']==6 and review['original_selected_specific_error_persists']==3
    assert read(ROOT/'reports/deployment-error-dpo-20261008/independent-audit.json')['status']=='PASS'
    q.mkdir();report.mkdir()
    def transform(old,new,replacements):
        source=(ROOT/'scripts'/old).read_text();text=source
        for a,b in replacements:
            assert a in text,(old,a);text=text.replace(a,b)
        ast.parse(text);p=ROOT/'scripts'/new;assert not p.exists();p.write_text(text);return {'parent':item(ROOT/'scripts'/old),'new':item(p)}
    support='''"""Same53 positive-only objective contrast; old results remain immutable."""
from replay_pilot_support_20260927 import ROOT,MLX,EVAL,read,read_jsonl,save,append,item,verify,sha,event,utc,Path
QUEUE=ROOT/'reports/deployment-sft-queue-20261008'
REPORT=ROOT/'reports/deployment-sft-20261008'
PROTOCOL=ROOT/'configs/deployment_sft_20261008.json'
OLD_REPORT=ROOT/'reports/deployment-error-dpo-20261008'
PACKAGE=ROOT/'data/prepared/ek2-deployment-errors-v1-20261008'
def check_frozen():
    from deployment_error_support_20261008 import check_frozen as prior
    prior();f=read(QUEUE/'freeze.json');verify(f['files']);return f
def endpoint_path(arm='sft',step=None):
    c=read(PROTOCOL);step=c['steps'] if step is None else step
    assert arm=='sft' and step==c['steps']
    return ROOT/'adapters'/c['arms'][arm]['run'].split('/')[-1]/f'step-{step:04}'
def generation_path(arm,step,split):
    c=read(PROTOCOL);assert arm=='sft' and step==c['steps']
    return ROOT/c['generation_run']/'outputs'/f'{split}__{arm}_{step:03}.jsonl'
'''
    ast.parse(support);sf=ROOT/'scripts/deployment_sft_support_20261008.py';assert not sf.exists();sf.write_text(support)
    evidence=[]
    insertion='''    from sft_completion_probe_20261008 import probe as sft_probe
    sft_checks=[sft_probe(model,pairs[0],loss_fn,run/'outputs/sft-objective-short.json',save,item),
                sft_probe(model,max(pairs,key=lambda p:len(p['chosen_tokens'])),loss_fn,run/'outputs/sft-objective-long.json',save,item)]
    save(run/'outputs/all-sft-objective-probes.json',{'status':'PASS','files':sft_checks,'formal_updates':0},exclusive=True)

'''
    evidence.append(transform('run_coverage_accum_20261003.py','run_deployment_sft_20261008.py',[
      ('from coverage_accum_support_20261003 import *','from deployment_sft_support_20261008 import *'),
      ("exposures = pairs * cfg['passes'];","exposures = (pairs * cfg['passes'])[:cfg['exposure_budget']];"),
      ('coverage_accum_native_valid_20261003.py','deployment_sft_native_valid_20261008.py'),
      ('    def optimizer():return optim.Adam(',insertion+'    def optimizer():return optim.Adam('),
      ("pass_number=1+(step-1)//(spec['pairs']//2)","pass_number=1+((step-1)*2)//spec['pairs'],pass_numbers=[1+(2*(step-1)+j)//spec['pairs'] for j in range(2)]"),
      ("choices=['sft','dpo']","choices=['sft']")]))
    evidence.append(transform('deployment_error_native_valid_20261008.py','deployment_sft_native_valid_20261008.py',[
      ('from deployment_error_support_20261008 import *','from deployment_sft_support_20261008 import *')]))
    evidence.append(transform('decode_deployment_error_dpo_20261008.py','decode_deployment_sft_20261008.py',[
      ('from deployment_error_support_20261008 import *','from deployment_sft_support_20261008 import *'),("choices=['dpo']","choices=['sft']"),('deployment53 DPO endpoint','deployment53 positive-only SFT endpoint')]))
    evidence.append(transform('analyze_deployment_error_dpo_20261008.py','analyze_deployment_sft_20261008.py',[
      ('from deployment_error_support_20261008 import *','from deployment_sft_support_20261008 import *'),
      ("'deployment53_dpo'","'deployment53_sft'"),
      ("(key,'expanded58_dpo')])","(key,'expanded58_dpo'),(key,'deployment53_dpo')])"),
      ("aggregate['COMET']['expanded58_dpo']","aggregate['COMET']['deployment53_dpo']"),
      ("aggregate['BLEU']['expanded58_dpo']","aggregate['BLEU']['deployment53_dpo']"),
      ("'deployment53_dpo_minus_expanded58_dpo'","'deployment53_sft_minus_deployment53_dpo'"),
      ('Exploratory53 versus58 real-pair deployment data replacement; sameG750/LR/44 updates88 exposures, unequal unique counts/tokens/repetition/mining policies.','Exploratory same53 original chosen data and exactG750/LR/order/44 updates88 exposures7731chosen tokens; pureSFT versus frozenDPO differs in objective normalization, negative optimization and compute.')]))
    evidence.append(transform('verify_deployment_error_dpo_20261008.py','verify_deployment_sft_20261008.py',[
      ('from deployment_error_support_20261008 import *','from deployment_sft_support_20261008 import *'),
      ('from audit_deployment_error_training_20261008 import verify_training','from audit_deployment_sft_training_20261008 import verify_training'),
      ("'deployment53_dpo'","'deployment53_sft'")]))
    evidence.append(transform('run_deployment_error_queue_20261008.py','run_deployment_sft_queue_20261008.py',[
      ('from deployment_error_support_20261008 import *','from deployment_sft_support_20261008 import *'),
      ('TECHNICAL_PROBES_THEN_FORMAL_DPO','TECHNICAL_PROBES_THEN_FORMAL_SFT'),
      ('run_deployment_error_dpo_20261008.py','run_deployment_sft_20261008.py'),
      ('verify_deployment_error_dpo_20261008.py','verify_deployment_sft_20261008.py'),
      ('decode_deployment_error_dpo_20261008.py','decode_deployment_sft_20261008.py'),
      ('analyze_deployment_error_dpo_20261008.py','analyze_deployment_sft_20261008.py'),("'--arm','dpo'","'--arm','sft'")]))
    cfg=read(ROOT/'configs/deployment_error_dpo_20261008.json');oldspec=cfg['arms']['dpo'];spec=dict(oldspec)
    spec.update(run='runs/2026-10-08_deployment_sft_01',initial_loss_reference_run=oldspec['run'],optimized_rejected_tokens_total=0)
    cfg.update(created_utc=utc(),status='PREREGISTERED_BEFORE_NEW_SFT_GPU_ACTIVITY',scope='POST_TEST_EXPLORATORY_SAME53_CHOSEN_OBJECTIVE_COMPARISON',hypothesis='After53DPO all53 teacher-forced margins positive but3of9 mined errors stillgreedy, test purecompletionSFT on same53chosen/order/exposure fromG750. No assumed gain; previous44SFT negative retained.',arms={'sft':spec},generated_arms=['sft'],result_key='deployment53_sft',generation_run='runs/2026-10-08_deployment_sft_generation_01',expected_single_probe_count=2,expected_sft_gradient_probe_count=2,expected_accumulation_probe_count=2)
    reference=ROOT/oldspec['run']/'inputs/reference-logps.json';cfg['reference_cache_source']=str(reference.relative_to(ROOT));cfg['reference_cache_sha256']=sha(reference)
    cfg['reference_cache']='Copy exact audited same53G750 differentiable-graph constants for diagnostics; no reference optimizer. SFT objective has no reference-policy or negative term.'
    cfg['technical_probe']='Existing parentDPO identity first/longest plus independent direct-logsoftmax completionSFT gradient short/long;two raw-gradient mean checks;finite496gradients;save/reload/reset exactfirstAdamstep replay;full200native validation0/22/44/reload.'
    cfg['training_data']='Exact frozen53project original chosen strings/tokens; no target or negative rewrite, no new sources, same88order as53DPO.'
    cfg['paired_control']={'report':'reports/deployment-error-dpo-20261008','arm':'deployment53_dpo','run':oldspec['run'],'evidence':'Actual500audited53DPO caches; exactsame53chosen/data/order/parent/7731chosen exposuretokens44updates88examples. SFT does not optimize7533rejected tokens; not compute-matched.'}
    cfg['evaluation']['primary_contrast']='deployment53_sft minus frozen deployment53_dpo; samechosen data/order/updates/initializer. SFT completiontoken mean objective versus summed-logp DPO with negatives; not equalcompute.'
    cfg['limitations']=['Assistant review/project references not human gold.','Dev and300regression repeatedly exposed,challengebodysealed.','Same53chosen/raw tokens/order/updates, but objective length normalization, negative training and compute differ.','Prior44SFT repetition failure is retained; no assurance newSFT willimprove.','30rowgreedy diagnostic is posthoctraining-side, not independent confirmation.']
    protocol=ROOT/'configs/deployment_sft_20261008.json';save(protocol,cfg,exclusive=True)
    pairs=read(ROOT/spec['package']/'preference-pairs.json');exposures=(pairs*2)[:88]
    assert len(pairs)==53 and sum(p['chosen_target_tokens'] for p in exposures)==7731
    oldorder=read(ROOT/oldspec['run']/'inputs/training_order.json');assert oldorder['ids']==[p['segment_id'] for p in exposures]
    from mine_training_errors_20261004 import norm
    ids={p['segment_id'] for p in pairs};groups={p['group_id'] for p in pairs};texts={norm(p['source']) for p in pairs};assert len(ids)==len(texts)==53
    isolation={};inputs=list(cfg['frozen_data'])
    for label,relative in [('dev200','data/prepared/ek2-expanded-sft-v2-lore-ui/canonical/valid.jsonl'),('exposed_regression300',cfg['regression_prompts'])]:
        path=ROOT/relative;rows=read_jsonl(path);checks={'ids':sorted(ids&{p['segment_id'] for p in rows}),'groups':sorted(groups&{p.get('leakage_group_id',p.get('group_id')) for p in rows}),'normalized_sources':sorted(texts&{norm(p['source']) for p in rows})};assert not any(checks.values());isolation[label]={'checks':checks,'input':item(path)};inputs.append(item(path))
    challenge=ROOT/'data/prepared/ek2-real-v0.1/ids/challenge.jsonl';identities=read_jsonl(challenge);assert all(set(p)=={'segment_id','leakage_group_id'} for p in identities);assert not ids&{p['segment_id'] for p in identities} and not groups&{p['leakage_group_id'] for p in identities};inputs.append(item(challenge));isolation['challenge_identity_only']={'id_overlap':0,'group_overlap':0,'body_read':False,'normalized_body_checked':False}
    verify(inputs);save(q/'data-preflight.json',{'status':'PASS','utc':utc(),'rows':53,'same53_data_order_as_DPO':True,'isolation':isolation,'files':inputs},exclusive=True)
    save(q/'code-provenance.json',{'utc':utc(),'new_namespaces_only':True,'derived_files':evidence,'SFT_gradient_probe':item(ROOT/'scripts/sft_completion_probe_20261008.py'),'training_audit':item(ROOT/'scripts/audit_deployment_sft_training_20261008.py')},exclusive=True)
    files=inputs+[item(p) for p in [protocol,reference,q/'data-preflight.json',q/'code-provenance.json',ROOT/'reports/deployment-error-greedy-diagnostic-v2-20261008/semantic-review.json',Path(__file__)]]
    files += [item(ROOT/'scripts'/f) for f in ['deployment_sft_support_20261008.py','run_deployment_sft_20261008.py','deployment_sft_native_valid_20261008.py','decode_deployment_sft_20261008.py','analyze_deployment_sft_20261008.py','verify_deployment_sft_20261008.py','run_deployment_sft_queue_20261008.py','sft_completion_probe_20261008.py','audit_deployment_sft_training_20261008.py','accumulation_objective_20261003.py']]
    dedup={p['path']:p for p in files};verify(list(dedup.values()));save(q/'freeze.json',{'utc':utc(),'files':list(dedup.values())},exclusive=True)
    save(q/'state.json',{'stage':'DATA_AND_PROTOCOL_PREPARED_GPU_NOT_RUN','pid':None,'child_pid':None,'new_API_calls':0,'training_updates':0,'excel_archive':'PENDING_AFTER500SCORES_AND_SEMANTIC_REVIEW'},exclusive=True)
    save(q/'plan.json',{'utc':utc(),'protocol':item(protocol),'queue':'scripts/run_deployment_sft_queue_20261008.py','pipeline':['train_after_GPU_checks','independent_training_audit','200decode_and_score','freeze_dev_gate','300exposed_decode_and_score','500independent_audit','actual_plots_full_cases_and_Excel_append_with30diagnostic_pending'],'new_API_calls':0,'no_new_downloads':True},exclusive=True)
    (q/'README_ZH.md').write_text('# 同53原译纯SFT目标对照\n\n原G750重新起跑，与已完成53DPO同53chosen/顺序/LR1e-6/全32层rank16/scale20/freshAdam/平均两未裁剪梯度后clip1/44更新88曝光7731chosen tokens。仅目标改为每条completion token均值NLL，两条再平均；负例仅诊断不优化，故归一化和计算量不同。0/22/44完整原生loss，固定44点，22仅诊断。\n\nCPU隔离/来源/SHA和语法实跑完成，登记时GPU探针/训练/新评分NOT RUN。有限串行队列将技术核对→正式训练→独立审计→200评分/冻结→300暴露评分→500审计；新COMET溢出就保留全文停止并新版本修复，绝不补分。图表、语义案例、30诊断和主Excel实际追加仍需后续完成。原120页202图/所有人工笔记保护；无新模型/API/发布，challenge封存。\n')
    print(json.dumps({'status':'CPU_PROTOCOL_DATA_ISOLATION_AND_SYNTAX_PASS_GPU_NOT_RUN','protocol':item(protocol),'pairs':53,'updates':44,'examples':88,'chosen_tokens':7731,'optimized_rejected_tokens':0},ensure_ascii=False))

if __name__=='__main__':main()
