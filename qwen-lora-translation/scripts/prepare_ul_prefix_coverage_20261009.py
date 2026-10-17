"""Register four full cached prefixes for a later CPU-only identity audit."""
from pathlib import Path
import json,hashlib,datetime
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/ul-prefix-coverage-20261009'
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def item(p):
    p=Path(p);return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def main():
    assert not OUT.exists(),'No duplicate prefix audit'
    diag=ROOT/'reports/error-token-ul-greedy-diagnostic-v9-20261009'
    gplan=read(diag/'plan.json');prior=ROOT/'reports/ul-gradient-contribution-v3-20261009'
    assert read(prior/'workbook-postcommit-check.json')['status']=='PASS'
    cfg=read(ROOT/'configs/error_token_ul_execution_v9_20261009.json')
    mask=read(cfg['focus_masks']['path']);selected=[r for r in mask['rows'] if r['mask']];assert len(selected)==4
    pairs={r['segment_id']:r for r in read(ROOT/cfg['arms']['dpo']['package']/'preference-pairs.json')}
    prompts={r['segment_id']:r for r in lines(gplan['prompts'])}
    outputs={r['segment_id']:r for r in lines(diag/'generated-candidates.jsonl')}
    rows=[]
    for m in selected:
        sid=m['segment_id'];p=pairs[sid];g=outputs[sid];prompt=prompts[sid]
        assert p['group_id']==g['group_id']==prompt['group_id']
        assert p['source']==prompt['source']==m['original_source'] and p['project_target']==prompt['project_target']==m['original_project_target']
        assert p['rejected_candidate']==m['original_rejected']
        assert g['arm']=='error_token_ul61_dpo' and g['stop_reason']=='eos'
        rows.append({'segment_id':sid,'pair':p,'original_mask':m,'actual_prompt':prompt,'cached_generation':g})
    sources=[ROOT/'docs/43-训练负例与末点生成前缀覆盖核查.md',Path(__file__),ROOT/'configs/error_token_ul_execution_v9_20261009.json',
        Path(cfg['focus_masks']['path']),ROOT/cfg['arms']['dpo']['package']/'preference-pairs.json',Path(gplan['prompts']),diag/'plan.json',
        diag/'generated-candidates.jsonl',diag/'independent-token-audit.json',diag/'review.json',prior/'summary.json',prior/'interpretation.json',prior/'workbook-postcommit-check.json']
    plan={'status':'REGISTERED_INPUTS_PREPARED_NOT_EXECUTED','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'hypothesis':'Original teacher-forced negative histories may differ from current deployed-error histories. Measure identity first; no causal assumption.',
        'segment_ids':[r['segment_id'] for r in rows],'count':4,'core_text_by_id':{r['segment_id']:r['original_mask']['core_text'] for r in rows},
        'base_tokenizer':gplan['base'],'chat_template_kwargs':gplan['chat_template_kwargs'],
        'all_occurrences_policy':True,'keep_absent_control':True,'byte_fallback_policy':'Incremental token decode; valid full-text prefix boundaries only; record adjacent carried characters.',
        'outputs_required':['complete texts and both histories','all literal core occurrences','prompt equality','actual original token spans','full answer-prefix equality and common-prefix length','last32tokens context','independent readback and manual four-case interpretation'],
        'model_loads':0,'GPU':0,'optimizer_updates':0,'new_translations':0,'COMET_calls':0,'API_calls':0,'challenge_body_read':False,
        'sources':[item(p) for p in sources],'limitations':['4 previously seen training cases only.','Prefix mismatch is not proof of cause.','Literal absence does not certify semantic correctness.','No new training targets are created by this audit.']}
    OUT.mkdir();save(OUT/'plan.json',plan);save(OUT/'inputs.json',{'rows':rows})
    save(OUT/'cpu-input-preparation.json',{'status':'PASS','count':4,'full_original_dictionaries_unchanged':True,'ID_group_source_reference':'EXACT',
        'four_outputs_existing_EOS_cache':True,'plan':item(OUT/'plan.json'),'inputs':item(OUT/'inputs.json'),
        'fresh_tokenization_or_prefix_statistics':'NOT_RUN','semantic_review_of_prefix_findings':'NOT_RUN'})
    save(OUT/'state.json',{'status':'INPUTS_PREPARED_RUNNER_NOT_IMPLEMENTED','pid':None,'rows_analyzed':0,'new_model_updates':0})
    s=read(ROOT/'status.json');s.update(stage='GRADIENT_DIAGNOSTIC_ARCHIVED_PREFIX_COVERAGE_PREPARED',updated_utc=plan['utc'],active_run=None,active_runs=[])
    s['prefix_coverage']={'path':str(OUT),'status':'INPUTS_PREPARED_RUNNER_NOT_IMPLEMENTED','rows':4,'rows_analyzed':0,'protocol_sha256':item(OUT/'plan.json')['sha256']}
    s['next_action']='Implement and run registered four-case cached-token prefix-coverage CPU audit, independently verify and read all findings; no automatic alpha/epoch increase.'
    save(ROOT/'status.json',s)
    with(ROOT/'docs/13-持续训练与筛选记录.md').open('a') as f:f.write(f'\n\n## {plan["utc"]} 下一项四条前缀覆盖核查已登记\n\ndocs/43与reports/ul-prefix-coverage-20261009/plan.json已保存。原四掩码、原61完整字典以及UL v9已有27缓存中的四条全文已按ID/分组/原文/原参考现时核对，CPU输入准备PASS。计划零GPU、零新生成/评分，只检查所有字面出现和真实token前缀覆盖，保留侍女已消失控制，不编造负例或因果解释。兼容执行器尚未实现，前缀统计0/4，不能称已完成或正在训练。\n')
    print(json.dumps({'status':plan['status'],'count':4,'plan_sha256':item(OUT/'plan.json')['sha256']}))
if __name__=='__main__':main()
