"""Freeze a one-hyperparameter LR comparison; reuse all58 immutable real pairs."""
import copy
import hashlib
import shutil
from collections import Counter
from error_coverage_support_20261004 import ROOT, PACKAGE, read, read_jsonl, item, save, utc, verify, check_frozen
from mine_training_errors_20261004 import norm


def main():
    check_frozen()
    oldq=ROOT/'reports/error-coverage-queue-20261004';oldreport=ROOT/'reports/error-coverage-20261004'
    q=ROOT/'reports/error-coverage-low-lr-queue-20261006';report=ROOT/'reports/error-coverage-low-lr-20261006'
    protocol=ROOT/'configs/error_coverage_low_lr_20261006.json'
    assert not any(p.exists() for p in [q,report,protocol])
    assert read(oldreport/'independent-audit.json')['status']=='PASS'
    assert read(oldreport/'archive-readback.json')['status']=='PASS'
    prev=read(ROOT/'configs/error_coverage_20261004.json');verify(prev['frozen_data'])
    cfg=copy.deepcopy(prev)
    cfg.update(created_utc=utc(),hypothesis='HalveLR1e-6 to5e-7 with identical58 real pairs, ordered88 exposures,44 updates, freshAdam and originalG750. Test whether smaller updates preserve quality; no assumed benefit.',
        scope='POST_TEST_EXPLORATORY_SAME58_LOWER_LR_COMPARISON',learning_rate=5e-7,
        generation_run='runs/2026-10-06_error_coverage_low_lr_generation_01',
        paired_control={'report':'reports/error-coverage-20261004','arm':'expanded58_dpo','run':'runs/2026-10-04_error_coverage_dpo_01','evidence':'Audited and frozen complete500 outputs/scores. Same58 tokens/order/44 updates/reference parent; reuse cache, not additional repeat.'})
    cfg['arms']['dpo']['run']='runs/2026-10-06_error_coverage_low_lr_dpo_01'
    cfg['evaluation']['primary_contrast']='lower_lr58_dpo minus frozen expanded58_dpo. Exactly same58 unique pairs, order,88 exposures,44 updates,7557chosen/7312rejected tokens andG750; only LR1e-6→5e-7. Full200 dev then frozen decision before exposed300. Paired group bootstrap2000.'
    cfg['reference_parity_control']='runs/2026-10-04_error_coverage_dpo_01/inputs/reference-logps.json'
    cfg['reference_parity_control_sha256']=item(ROOT/cfg['reference_parity_control'])['sha256']
    cfg['limitations']+=['HighLR and lowLR share the same58 pairs/token budget, but one initializer/order seed and repeatedly explored populations do not establish stability.',
        'Several new sampled negatives are rare while greedy was correct. Preference fit may not address deployed errors.',
        'COMET missed a real serve→为所欲为 regression; preserve scores and use qualitative semantic review, not metric gain alone.']
    identical=['initializer','initializer_sha256','base_model','base_sha256','rank','layers','scale','dropout','optimizer','gradient_clip','batch_size','seed','steps','passes','checkpoints','DPO_beta','DPO_label_smoothing','SFT_auxiliary_loss','loss','selection','max_training_sequence','truncation','max_metal_memory_GiB','inference','regression_prompts','numerical_policy','reference_cache_source','reference_cache_sha256','micro_batch_size','gradient_accumulation','exposure_budget','frozen_data']
    assert all(cfg[k]==prev[k] for k in identical)
    assert {k:v for k,v in cfg['arms']['dpo'].items() if k!='run'}=={k:v for k,v in prev['arms']['dpo'].items() if k!='run'}
    pairs=read(PACKAGE/'preference-pairs.json');order=(pairs*2)[:88]
    assert len(pairs)==58 and sum(p['chosen_target_tokens'] for p in order)==7557 and sum(p['rejected_target_tokens'] for p in order)==7312
    ids={p['segment_id'] for p in pairs};groups={p['group_id'] for p in pairs};sources={norm(p['source']) for p in pairs}
    isolation={}
    for name,path in [('dev200',PACKAGE/'canonical/valid.jsonl'),('exposed_regression300',ROOT/cfg['regression_prompts'])]:
        pop=read_jsonl(path);checks={'ids':sorted(ids&{r['segment_id'] for r in pop}),'groups':sorted(groups&{r.get('leakage_group_id',r.get('group_id')) for r in pop}),'normalized_sources':sorted(sources&{norm(r['source']) for r in pop})}
        assert not any(checks.values());isolation[name]={'checks':checks,'input':item(path),'rows':len(pop)}
    ch=ROOT/'data/prepared/ek2-real-v0.1/ids/challenge.jsonl';metadata=read_jsonl(ch)
    assert not ids&{r['segment_id'] for r in metadata} and not groups&{r['leakage_group_id'] for r in metadata}
    isolation['challenge_identity_only']={'id_overlap':0,'group_overlap':0,'body_read':False,'input':item(ch)}
    q.mkdir();report.mkdir();save(protocol,cfg,exclusive=True)
    save(q/'data-preflight.json',{'status':'PASS','utc':utc(),'isolation':isolation,'pairs':58,'examples_seen':88,'updates':44,'chosen_tokens':7557,'rejected_tokens':7312,'training_order':item(PACKAGE/'training-order.json'),'only_scientific_hyperparameter_change':'learning_rate1e-6→5e-7','all_other_execution_fields_equal':identical},exclusive=True)
    shutil.copyfile(oldq/'legacy-origin-crosswalk.json',q/'legacy-origin-crosswalk.json')
    save(q/'case-review-plan.json',{'status':'REGISTERED_BEFORE_NEW_OUTPUTS','utc':utc(),'per_split':'8 unique rows by SHA review42;2 largest COMET increases,2 largest decreases; first3 syntax/repetition flags; de-duplicate. Include fixed prior semantic counterexamples. Full-source/full-output assistant review only.','fixed_prior_regression_ids':['EK2-8e4d5b82409fa460e23d','EK2-607b1fd6e1b5c6f8e3a1'],'not_human_gold':True,'scores_never_excluded':True},exclusive=True)
    mapping={
        'error_coverage_support_20261004':'error_coverage_low_lr_support_20261006',
        'run_error_coverage_20261004':'run_error_coverage_low_lr_20261006',
        'error_coverage_native_valid_20261004':'error_coverage_low_lr_native_valid_20261006',
        'decode_error_coverage_20261004':'decode_error_coverage_low_lr_20261006',
        'analyze_error_coverage_20261004':'analyze_error_coverage_low_lr_20261006',
        'run_error_coverage_queue_20261004':'run_error_coverage_low_lr_queue_20261006',
        'audit_error_coverage_training_v3_20261004':'audit_error_coverage_low_lr_training_20261006',
        'verify_error_coverage_v3_20261004':'verify_error_coverage_low_lr_20261006'}
    created=[]
    for src,dst in mapping.items():
        text=(ROOT/'scripts'/(src+'.py')).read_text()
        for before,after in mapping.items():text=text.replace(before,after)
        if src=='error_coverage_support_20261004':
            text=text.replace('reports/error-coverage-queue-20261004','reports/error-coverage-low-lr-queue-20261006').replace("REPORT=ROOT/'reports/error-coverage-20261004'","REPORT=ROOT/'reports/error-coverage-low-lr-20261006'").replace('configs/error_coverage_20261004.json','configs/error_coverage_low_lr_20261006.json').replace("OLD_REPORT=ROOT/'reports/coverage-accum-20261003'","OLD_REPORT=ROOT/'reports/error-coverage-20261004'").replace('from independent_replay_support_20261004 import check_frozen as previous','from error_coverage_support_20261004 import check_frozen as previous')
        if src=='run_error_coverage_20261004':
            marker="    refhash=sha(refpath);ref={r['segment_id']:r for r in reference}"
            assert marker in text
            text=text.replace(marker,"    comparison=ROOT/cfg['reference_parity_control']\n    assert sha(comparison)==cfg['reference_parity_control_sha256']\n    assert read(refpath)==read(comparison), 'LR cannot change fixed-reference constants'\n    save(run/'outputs/reference-parity.json',{'status':'PASS','all58_constants_and_metadata_exact':True,'control':item(comparison),'new_reference':item(refpath)},exclusive=True)\n"+marker)
        if src in ['analyze_error_coverage_20261004','verify_error_coverage_v3_20261004','audit_error_coverage_training_v3_20261004']:
            text=text.replace('expanded58_dpo','lower_lr58_dpo')
        if src=='analyze_error_coverage_20261004':
            text=text.replace("(key,'batch2_dpo')])","(key,'batch2_dpo'),(key,'expanded58_dpo')])")
            for old in ["aggregate['COMET']['batch2_dpo']","aggregate['BLEU']['batch2_dpo']","lower_lr58_dpo_minus_batch2_dpo"]:
                text=text.replace(old,old.replace('batch2_dpo','expanded58_dpo'))
            text=text.replace('Exploratory58-pair data coverage comparison;44 updates/88 exposures match control, but tokens/repetition/negative mining policy differ.','Same58 real pairs/order/tokens/G750/reference and44 updates/88 exposures; only LR halved.')
        if src=='audit_error_coverage_training_v3_20261004':
            text=text.replace("abs(record['learning_rate']-1e-6)","abs(record['learning_rate']-cfg['learning_rate'])")
            text=text.replace("    result=read(run/'outputs/result.json');", "    parity=read(run/'outputs/reference-parity.json');assert parity['status']=='PASS' and parity['all58_constants_and_metadata_exact'];verify([parity['control'],parity['new_reference']])\n    assert read(run/'inputs/reference-logps.json')==read(ROOT/cfg['reference_parity_control'])\n    result=read(run/'outputs/result.json');")
        if src=='run_error_coverage_queue_20261004':
            text=text.replace("        ('decode_dev',", "        ('training_audit',EVAL,'verify_error_coverage_low_lr_20261006.py',['--training-only']),\n        ('decode_dev',")
        out=ROOT/'scripts'/(dst+'.py');assert not out.exists();out.write_text(text);compile(text,str(out),'exec');created.append(out)
    doc=ROOT/'docs/31-真实难例DPO低学习率对照.md'
    doc.write_text('# 真实难例DPO低学习率对照\n\n训练前登记。58对新增难例训练margin都正，但开发COMET降、BLEU略升，暴露回归几乎持平且serve译错反而获高分。下一假设是减小权重漂移，仅LR1e-6→5e-7，非承诺效果。\n\n同原G750重新起跑、同58对真实数据/semantic42顺序/88曝光、44次Adam更新、7557chosen和7312rejected token、beta0.1、全32层rank16/scale20、freshAdam、FP32训练、未裁剪梯度两条平均后一次clip1。固定44末步、22仅诊断，不从当前58端点续训。原44缓存加新14可微图参考必须与高LR组58常量完全一致；短长梯度/保存重载/重置/首步复算通过后正式更新。\n\nCPU实际哈希/ID/组/NFKC原文隔离与语法PASS；登记时GPU与正式更新NOT RUN。全开发200全文COMET/BLEU/chrF，先冻结门槛决定再评已暴露300，比较高LR58及原对照/DeepSeek十轮缓存。挑战100只查身份元数据，正文封存，不按回归换端点。保存全部负结果/实际样例/原始译文/曲线/Excel人工栏，助手判断不是人工金标，既有多次探索不构成独立确认。无下载、API、发布或自动检测。\n')
    q.joinpath('README_ZH.md').write_text('# 58对DPO低学习率有限队列\n\n协议docs/31、configs/error_coverage_low_lr_20261006.json；GPU尚未运行。顺序为技术检查→44更新→CPU训练审计→开发200→全文评分/冻结决定→暴露回归300→全文评分。只运行一次，不设定时检测；计算完成还需独立审计、实际图表和Excel留档。\n')
    control_files=[oldreport/x for x in ['summary.json','independent-audit.json','dev200.comparison.json','regression300.comparison.json']]
    frozen=[protocol,doc,q/'data-preflight.json',q/'legacy-origin-crosswalk.json',q/'case-review-plan.json',*created,Path(__file__),*[Path(x['path']) for x in cfg['frozen_data']],ROOT/cfg['reference_parity_control'],*control_files]
    save(q/'freeze.json',{'status':'FROZEN_BEFORE_GPU','utc':utc(),'files':[item(p) for p in frozen]},exclusive=True)
    save(q/'state.json',{'utc':utc(),'stage':'DATA_AND_PROTOCOL_PREPARED_GPU_NOT_RUN','pid':None,'automatic_monitoring':False},exclusive=True)
    with (ROOT/'docs/13-持续训练与筛选记录.md').open('a') as f:f.write('\n\n## '+utc()+' 58对低学习率对照登记\n\n仅LR1e-6降至5e-7，同58原始数据/token/顺序/G750/44更新/88曝光/freshAdam。CPU隔离和版本冻结已实跑，GPU尚NOT RUN；新14参考将复算并严格核对高LR组全部58常量。固定44末步，22诊断；全200开发后冻结决定，再全已暴露300，不重选。原58完整500及DeepSeek十轮缓存复用。先做四身份/三平均梯度、有限性、重载重置首步核验，不改门槛或容差；完整留档和人评空栏。\n')
    status=read(ROOT/'status.json');status.update(stage='ERROR_COVERAGE_LOWER_LR_PREPARED_GPU_NOT_RUN',active_run=None,active_runs=[],updated_date=utc()[:10],updated_utc=utc())
    status['error_coverage_lower_lr']={'status':'PREPARED_GPU_NOT_RUN','report':str(report.relative_to(ROOT)),'queue':str(q.relative_to(ROOT)),'protocol':item(protocol),'learning_rate':5e-7,'only_hyperparameter_change':True,'new_API_calls':0,'challenge_opened':False};save(ROOT/'status.json',status)
    print({'status':'CPU_PREPARED_FROZEN_GPU_NOT_RUN','files':len(frozen),'data_pairs':58,'learning_rate':5e-7})


if __name__=='__main__':main()
