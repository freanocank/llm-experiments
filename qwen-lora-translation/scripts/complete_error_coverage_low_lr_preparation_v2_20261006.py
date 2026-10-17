"""Finish already-created CPU registration after a missing Path import; no updates."""
from pathlib import Path
from error_coverage_support_20261004 import ROOT, read, save, item, utc, verify, check_frozen


def main():
    check_frozen()
    q=ROOT/'reports/error-coverage-low-lr-queue-20261006';report=ROOT/'reports/error-coverage-low-lr-20261006'
    protocol=ROOT/'configs/error_coverage_low_lr_20261006.json';cfg=read(protocol)
    assert not (q/'freeze.json').exists() and not (ROOT/cfg['arms']['dpo']['run']).exists()
    names=['error_coverage_low_lr_support_20261006','run_error_coverage_low_lr_20261006','error_coverage_low_lr_native_valid_20261006','decode_error_coverage_low_lr_20261006','analyze_error_coverage_low_lr_20261006','run_error_coverage_low_lr_queue_20261006','audit_error_coverage_low_lr_training_20261006','verify_error_coverage_low_lr_20261006']
    created=[ROOT/'scripts'/(n+'.py') for n in names]
    for p in created:compile(p.read_text(),str(p),'exec')
    verify(cfg['frozen_data']);assert cfg['learning_rate']==5e-7
    preflight=read(q/'data-preflight.json');assert preflight['status']=='PASS'
    for name in ['dev200','exposed_regression300']:assert not any(preflight['isolation'][name]['checks'].values())
    assert preflight['isolation']['challenge_identity_only']['body_read'] is False
    first=ROOT/'scripts/prepare_error_coverage_low_lr_20261006.py'
    save(q/'preparation-attempt01-failure.json',{'status':'CPU_REGISTRATION_FINALIZATION_FAILED_NO_GPU','utc':utc(),'script':item(first),'error':'NameError: Path is not defined at freeze list creation line84','traceback':'Traceback (most recent call last):\n  File scripts/prepare_error_coverage_low_lr_20261006.py, line93, in <module>\n    main()\n  File scripts/prepare_error_coverage_low_lr_20261006.py, line84, in main\n    frozen=[...,Path(__file__),...]\nNameError: name Path is not defined. Did you mean: path?','formal_updates':0,'existing_registration_data_and_generated_code_preserved':True,'repair':'Separate completion helper imports Path and freezes existing files; no dataset or parameter change.'},exclusive=True)
    doc=ROOT/'docs/31-真实难例DPO低学习率对照.md';oldreport=ROOT/'reports/error-coverage-20261004'
    frozen=[protocol,doc,q/'data-preflight.json',q/'legacy-origin-crosswalk.json',q/'case-review-plan.json',*created,first,Path(__file__),*[Path(x['path']) for x in cfg['frozen_data']],ROOT/cfg['reference_parity_control'],*[oldreport/x for x in ['summary.json','independent-audit.json','dev200.comparison.json','regression300.comparison.json']]]
    save(q/'freeze.json',{'status':'FROZEN_BEFORE_GPU','utc':utc(),'files':[item(p) for p in frozen]},exclusive=True)
    save(q/'state.json',{'utc':utc(),'stage':'DATA_AND_PROTOCOL_PREPARED_GPU_NOT_RUN','pid':None,'automatic_monitoring':False},exclusive=True)
    with (ROOT/'docs/13-持续训练与筛选记录.md').open('a') as f:f.write('\n\n## '+utc()+' 58对低学习率对照登记\n\n仅LR1e-6降至5e-7，同58原始数据/token/顺序/G750/44更新/88曝光/freshAdam。CPU隔离和版本冻结已实跑，GPU尚NOT RUN；新14参考将复算并严格核对高LR组全部58常量。固定44末步，22诊断；全200开发后冻结决定，再全已暴露300，不重选。原58完整500及DeepSeek十轮缓存复用。四身份/三平均梯度、有限性、重载重置首步核验通过后更新，不改门槛或容差。首次准备因Path导入缺失仅在冻结列表建立时失败，0GPU更新，保留既有产物后用独立补全器修复。\n')
    status=read(ROOT/'status.json');status.update(stage='ERROR_COVERAGE_LOWER_LR_PREPARED_GPU_NOT_RUN',active_run=None,active_runs=[],updated_date=utc()[:10],updated_utc=utc())
    status['error_coverage_lower_lr']={'status':'PREPARED_GPU_NOT_RUN','report':str(report.relative_to(ROOT)),'queue':str(q.relative_to(ROOT)),'protocol':item(protocol),'learning_rate':5e-7,'only_hyperparameter_change':True,'new_API_calls':0,'challenge_opened':False};save(ROOT/'status.json',status)
    print({'status':'CPU_PREPARED_FROZEN_GPU_NOT_RUN','files':len(frozen),'data_pairs':58,'learning_rate':5e-7})


if __name__=='__main__':main()
