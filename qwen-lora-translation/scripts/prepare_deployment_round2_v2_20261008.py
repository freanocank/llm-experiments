"""Preregister original53 dictionaries plus8 verified raw errors, fresh G750 DPO."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
import copy
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path
from string import Template
from negative_refresh_support_v2_20261008 import ROOT,check_frozen,read,read_jsonl,verify,save,item,sha,utc
from mine_training_errors_20261004 import norm

MINING=ROOT/'reports/deployment-error-mining-round2-20261008'
PACKAGE=ROOT/'data/prepared/ek2-deployment-errors-round2-v2-20261008'
QUEUE=ROOT/'reports/deployment-round2-v2-queue-20261008'
REPORT=ROOT/'reports/deployment-round2-v2-20261008'
PROTOCOL=ROOT/'configs/deployment_round2_v2_20261008.json'
RUN='runs/2026-10-08_deployment_round2_dpo_v2_01'
KEY='deployment61_dpo'

def main():
    check_frozen();audit=read(MINING/'mining-audit.json');verify(audit['files'])
    assert audit['status']=='PROVENANCE_FULL_TOKENS_AND_ISOLATION_PASS_NOT_HUMAN_GOLD'
    review=read(MINING/'preference-review.json');assert review['minimum_met'] and review['selected_unique_sources']==8
    previous=read(ROOT/'configs/deployment_error_dpo_20261008.json')
    old_package=ROOT/previous['arms']['dpo']['package'];old_pairs=read(old_package/'preference-pairs.json')
    new_pairs=read(MINING/'accepted-candidates.json');assert len(old_pairs)==53 and len(new_pairs)==8
    assert not any(p.exists() for p in [PACKAGE,QUEUE,REPORT,PROTOCOL,ROOT/RUN])
    old_rows=read_jsonl(old_package/'canonical/train_sft.jsonl');old_messages=read_jsonl(old_package/'training/sft/train.jsonl')
    by_id={r['segment_id']:(r,m) for r,m in zip(old_rows,old_messages)}
    entries=[dict(pair=copy.deepcopy(p),row=by_id[p['segment_id']][0],messages=by_id[p['segment_id']][1],cohort='original53') for p in old_pairs]
    prompt=read(old_package/'prompt.json');raw=read_jsonl(MINING/'generated-candidates.jsonl')
    for p in new_pairs:
        x=raw[p['negative_index']-1];r=p['original_row']
        assert p['source']==r['source'] and p['project_target']==r['target']
        assert x['raw_text']==p['rejected_candidate'] and x['generated_token_ids']==p['negative_generated_token_ids']
        assert x['stop_reason']=='eos' and not p['human_gold'] and not p['target_rewrite'] and not p['negative_rewrite']
        messages={'messages':[{'role':'system','content':prompt['system']},
            {'role':'user','content':Template(prompt['user_template']).substitute(module=r['module'],context=r['context'],source=r['source'])},
            {'role':'assistant','content':r['target']}]}
        pair=copy.deepcopy(p);pair.update(negative_stop=p['negative_stop_reason'],coverage_origin='deployment_round2_greedy8')
        entries.append(dict(pair=pair,row=r,messages=messages,cohort='round2_new8'))
    entries.sort(key=lambda e:hashlib.sha256(('semantic42:'+e['row']['segment_id']).encode()).hexdigest())
    ids={e['row']['segment_id'] for e in entries};groups={e['row']['leakage_group_id'] for e in entries};sources={norm(e['row']['source']) for e in entries}
    assert len(entries)==len(ids)==len(sources)==61
    old_groups={r['leakage_group_id'] for r in old_rows};new_groups={p['original_row']['leakage_group_id'] for p in new_pairs}
    assert len(old_groups)==24 and len(new_groups)==8 and not old_groups&new_groups and len(groups)==32
    isolation={}
    for name,path in [('dev200',old_package/'canonical/valid.jsonl'),('exposed_regression300',ROOT/previous['regression_prompts'])]:
        pop=read_jsonl(path);overlap={'ids':sorted(ids&{r['segment_id'] for r in pop}),
            'groups':sorted(groups&{r.get('leakage_group_id',r.get('group_id')) for r in pop}),
            'normalized_sources':sorted(sources&{norm(r['source']) for r in pop})}
        assert not any(overlap.values());isolation[name]={'checks':overlap,'rows':len(pop),'input':item(path)}
    challenge=ROOT/'data/prepared/ek2-real-v0.1/ids/challenge.jsonl';meta=read_jsonl(challenge)
    assert all(set(r)=={'segment_id','leakage_group_id'} for r in meta)
    assert not ids&{r['segment_id'] for r in meta};assert not groups&{r['leakage_group_id'] for r in meta}
    isolation['challenge_identity_only']={'id_overlap':0,'group_overlap':0,'body_read':False,'normalized_body_checked':False,'input':item(challenge)}
    for p in [PACKAGE,QUEUE,REPORT]:p.mkdir()
    for d in ['canonical','training/sft']:(PACKAGE/d).mkdir(parents=True)
    for rel in ['canonical/valid.jsonl','training/sft/valid.jsonl','prompt.json']:shutil.copyfile(old_package/rel,PACKAGE/rel)
    for rel,data in [('canonical/train_sft.jsonl',[e['row'] for e in entries]),('training/sft/train.jsonl',[e['messages'] for e in entries])]:
        with (PACKAGE/rel).open('x') as f:
            for r in data:f.write(json.dumps(r,ensure_ascii=False)+'\n')
    from transformers import AutoTokenizer
    from sft_support import serialize_data
    tok=AutoTokenizer.from_pretrained(previous['base_model'],local_files_only=True,trust_remote_code=False)
    serialized=serialize_data(PACKAGE,tok,'train_sft');pairs=[];oldmap={p['segment_id']:p for p in old_pairs}
    for e,t in zip(entries,serialized):
        p=e['pair'];rejected=tok.apply_chat_template(e['messages']['messages'][:-1]+[{'role':'assistant','content':p['rejected_candidate']}],
            tokenize=True,return_dict=False,add_generation_prompt=False,**prompt['chat_template_kwargs'])
        assert t['prefix']<len(rejected)<=1024 and len(t['tokens'])<=1024
        assert rejected[:t['prefix']]==t['tokens'][:t['prefix']] and 248046 in rejected[-2:] and 248046 in t['tokens'][-2:]
        if e['cohort']=='original53':
            assert p==oldmap[p['segment_id']] and p['chosen_tokens']==t['tokens'] and p['rejected_tokens']==rejected and p['prefix']==t['prefix']
        else:p.update(chosen_tokens=t['tokens'],rejected_tokens=rejected,prefix=t['prefix'],chosen_target_tokens=t['target_tokens'],rejected_target_tokens=len(rejected)-t['prefix'])
        pairs.append(p)
    assert all(p==oldmap[p['segment_id']] for p in pairs if p['segment_id'] in oldmap)
    save(PACKAGE/'preference-pairs.json',pairs,exclusive=True)
    exposures=(pairs*2)[:88];freq=Counter(p['segment_id'] for p in exposures)
    assert len(exposures)==88 and len(freq)==61 and list(freq.values()).count(2)==27
    cohort={e['row']['segment_id']:e['cohort'] for e in entries}
    stats=dict(pairs=61,legacy_pairs=53,new_pairs=8,training_groups=len(groups),steps=44,examples_seen=88,effective_batch_size=2,
        chosen_tokens_total=sum(p['chosen_target_tokens'] for p in exposures),rejected_tokens_total=sum(p['rejected_target_tokens'] for p in exposures),
        chosen_tokens_per_unique_pass=sum(p['chosen_target_tokens'] for p in pairs),rejected_tokens_per_unique_pass=sum(p['rejected_target_tokens'] for p in pairs),
        max_complete_sequence=max(max(len(p['chosen_tokens']),len(p['rejected_tokens'])) for p in pairs),
        exposure_origins=dict(Counter(p['coverage_origin'] for p in exposures)),exposure_cohorts=dict(Counter(cohort[p['segment_id']] for p in exposures)),
        frequency_counts=dict(Counter(freq.values())),effective_exposure_passes=88/61)
    save(PACKAGE/'training-order.json',dict(ids=[p['segment_id'] for p in exposures],groups=[[p['segment_id'] for p in exposures[i:i+2]] for i in range(0,88,2)],
        rule='Sort SHA semantic42; all61 once then first27 again;44 paired updates88 examples, not2 complete epochs.',exposure_counts=dict(freq),**stats),exclusive=True)
    save(PACKAGE/'selection.json',dict(utc=utc(),status='CPU_FORMAT_PROVENANCE_AND_ISOLATION_PASS_NOT_HUMAN_GOLD',original53_full_dictionaries_exact=True,
        new8_full_eos_raw_text_exact=True,old_pairs=item(old_package/'preference-pairs.json'),mining_audit=item(MINING/'mining-audit.json'),isolation=isolation,
        targets_rewritten=0,negative_rewrites=0,synthetic_sources=0,human_gold=False,**stats),exclusive=True)
    cfg=copy.deepcopy(previous);reference=ROOT/previous['arms']['dpo']['run']/'inputs/reference-logps.json'
    assert len(read(reference)['rows'])==53
    cfg.update(created_utc=utc(),status='PREREGISTERED_BEFORE_GPU_PROBES_OR_FORMAL_UPDATES',
        hypothesis='Original53 data held exact, add8 source-grounded deployment errors from new groups; test broader semantic coverage at fixed44 updates88 exposures. Different tokens and repeat frequencies; no assumed improvement.',
        scope='POST_TEST_EXPLORATORY_DEPLOYMENT_COVERAGE_ROUND2_61PAIRS',generation_run='runs/2026-10-08_deployment_round2_generation_v2_01',
        training_data='Original53 dictionaries unchanged, plus8 original project targets against full actual greedy errors; excludes two refreshed negatives.',
        reference_cache='Reuse original53 verified same differentiable graph references; compute8 new references with same value_and_grad auxiliary outputs at frozen G750 and discard gradients.',
        reference_cache_source=str(reference.relative_to(ROOT)),reference_cache_sha256=sha(reference),
        technical_probe='Initial full200 native validation and parent-output parity; first pair/new short/new long/global longest single-gradient identities; first pair group and short/long mean raw-gradient identities; finite gradients; save/reload/reset/first-update exact replay.',
        arms={'dpo':dict(run=RUN,package=str(PACKAGE.relative_to(ROOT)),initial_loss_reference_run=previous['arms']['dpo']['initial_loss_reference_run'],**stats)},
        frozen_data=[item(p) for p in sorted(PACKAGE.rglob('*')) if p.is_file()],result_key=KEY,
        paired_control=dict(report='reports/deployment-error-dpo-20261008',arm='deployment53_dpo',run=previous['arms']['dpo']['run'],
            evidence='Original53DPO primary; refreshed53, same53SFT,58/44/G750 and DS10 cached secondary controls. No baseline reruns.'))
    cfg['evaluation']['primary_contrast']='deployment61_dpo minus original deployment53_dpo; secondary refreshed53/same53SFT/58/44/G750/DS10.61 versus53, different tokens and repeated subset; not compute matched or isolated generator policy.'
    cfg['optimizer']='Fresh Adam; betas.9/.999,epsilon1e-8,bias correction; only DPO arm'
    cfg['limitations']=[
        'Assistant full64 source/target and54 raw output reading yields8 distinct errors,6long80 and4role/condition; not independent human gold.',
        'Original53 dictionary fields including negative text preserved exactly; the two refreshed-negative changes are not included.',
        'Data size61 vs53, actual token budgets and prefix-repeat frequencies differ despite44 updates88 exposures. No token/compute matching claim.',
        'Both dev200 and regression300 repeatedly explored; neither is independent confirmation; challenge body sealed.',
        'End point fixed44,22 diagnostic only. No future result-based endpoint/seed selection. Raw flags and lower loss are not translation error rates.',
        'No new fulltext scoring overflow may be truncated/omitted/subset scored or assigned invented penalty; preserve failure, repair version before continuation.']
    longest=max(pairs,key=lambda p:max(len(p['chosen_tokens']),len(p['rejected_tokens'])))
    cfg['expected_single_probe_count']=3+(longest['segment_id']!=pairs[0]['segment_id'])
    cfg['expected_accumulation_probe_count']=2+(longest['segment_id'] not in [p['segment_id'] for p in exposures[:2]])
    save(PROTOCOL,cfg,exclusive=True)
    save(QUEUE/'data-preflight.json',dict(status='PASS',utc=utc(),isolation=isolation,data_gate=item(MINING/'preference-review.json'),original53_full_dictionaries_exact=True,**stats),exclusive=True)
    save(QUEUE/'case-review-plan.json',dict(status='REGISTERED_BEFORE_NEW_OUTPUTS',utc=utc(),
        rule='Read prior registered44 review cases plus both splits top2 new-minus-original53 COMET increases/decreases and every structural/repetition candidate; deduplicate, full source/reference plus relevant frozen systems. No sample accuracy estimate.',
        fixed_prior_cases=item(ROOT/'reports/negative-refresh-v2-20261008/selected-cases.json'),
        mechanism='After score audit, same27 mining prompts: full61 endpoint nativegreedy versus frozen G750/44 outputs; all27 read, focus on8 selected errors; training-side not independent accuracy.',not_human_gold=True),exclusive=True)

    mapping={
        'deployment_error_support_20261008':'deployment_round2_support_v2_20261008',
        'run_deployment_error_dpo_20261008':'run_deployment_round2_dpo_v2_20261008',
        'deployment_error_native_valid_20261008':'deployment_round2_native_valid_v2_20261008',
        'audit_deployment_error_training_20261008':'audit_deployment_round2_training_v2_20261008',
        'decode_negative_refresh_dpo_v2_20261008':'decode_deployment_round2_dpo_v2_20261008',
        'analyze_negative_refresh_dpo_v2_20261008':'analyze_deployment_round2_dpo_v2_20261008',
        'verify_negative_refresh_dpo_v2_20261008':'verify_deployment_round2_dpo_v2_20261008',
        'run_negative_refresh_queue_v2_20261008':'run_deployment_round2_queue_v2_20261008',
        'negative_refresh_support_v2_20261008':'deployment_round2_support_v2_20261008',
        'audit_negative_refresh_training_v2_20261008':'audit_deployment_round2_training_v2_20261008',
        'run_negative_refresh_dpo_v2_20261008':'run_deployment_round2_dpo_v2_20261008',
    }
    sources=list(mapping)[:8];created=[]
    for source in sources:
        dest=mapping[source];text=(ROOT/'scripts'/f'{source}.py').read_text()
        for old,new in mapping.items():text=text.replace(old,new)
        if source=='deployment_error_support_20261008':
            text=text.replace('reports/deployment-error-queue-20261008',str(QUEUE.relative_to(ROOT))).replace("REPORT=ROOT/'reports/deployment-error-dpo-20261008'",f"REPORT=ROOT/'{REPORT.relative_to(ROOT)}'")
            text=text.replace('configs/deployment_error_dpo_20261008.json',str(PROTOCOL.relative_to(ROOT))).replace("OLD_REPORT=ROOT/'reports/error-coverage-20261004'","OLD_REPORT=ROOT/'reports/negative-refresh-v2-20261008'")
            text=text.replace('data/prepared/ek2-deployment-errors-v1-20261008',str(PACKAGE.relative_to(ROOT)))
            text=text.replace('from error_coverage_low_lr_support_20261006 import check_frozen as previous','from negative_refresh_support_v2_20261008 import check_frozen as previous')
        if source=='run_deployment_error_dpo_20261008':
            text=text.replace('len(legacy_pairs)==len(legacy_reference)==44','len(legacy_pairs)==len(legacy_reference)==53').replace("'legacy44_source'","'legacy53_source'")
            text=text.replace('53-real-pair','61-real-pair').replace('as_old44','as_original53')
        if source=='audit_deployment_error_training_20261008':
            start=text.index('            for field in oldpairs[identifier]:');end=text.index('            assert ref[identifier]==oldrefs[identifier]',start)
            text=text[:start]+'            assert pair==oldpairs[identifier], identifier\n'+text[end:]
            text=text.replace("'legacy44_source'","'legacy53_source'").replace("pair['coverage_origin']=='deployment_greedy9'","pair['coverage_origin']=='deployment_round2_greedy8'")
            text=text.replace('actual53-pair','actual61-pair').replace('deployment53_dpo',KEY).replace('legacy44_references_and_pair_fields_exact','original53_references_and_full_dictionaries_exact').replace('new9_reference_cache_finite','new8_reference_cache_finite')
        if source in ('analyze_negative_refresh_dpo_v2_20261008','verify_negative_refresh_dpo_v2_20261008'):
            text=text.replace('refreshed53_dpo',KEY)
        if source=='analyze_negative_refresh_dpo_v2_20261008':
            text=text.replace("(key,'deployment53_sft')])","(key,'deployment53_sft'),(key,'refreshed53_dpo')])")
            text=text.replace('# Primary contrast is expanded58 DPO minus frozen batch2_dpo; no new baseline API calls.','# Primary contrast:61 minus original53; all older controls including refreshed53 are cached.')
            text=text.replace('Exploratory refresh of two actual incorrect greedy negatives, same53 original chosen/order/44 updates88 exposures; rejected-token lengths and probabilities differ.','Exploratory original53 plus8 coverage expansion at same44 updates88 exposures; unique count, token budgets and repeated prefix differ.')
        if source=='decode_negative_refresh_dpo_v2_20261008':
            text=text.replace('fixed deployment53','fixed deployment61')
        if source=='run_negative_refresh_queue_v2_20261008':
            text=text.replace("print({'status':'COMPUTE_COMPLETE_PENDING_AUDIT'},flush=True)","print({'status':'COMPUTE_AND_INDEPENDENT_AUDIT_COMPLETE_ARCHIVE_PENDING'},flush=True)")
        target=ROOT/'scripts'/f'{dest}.py';assert not target.exists();compile(text,str(target),'exec')
        with target.open('x') as f:f.write(text)
        created.append(target)
    doc=ROOT/'docs/36-原53加八条新部署错误DPO.md'
    with doc.open('x') as f:
        f.write('# 原53加八条新部署错误DPO\n\n'+
            'v1在CPU建集前因将词条数等同分组数的错误断言停止，0GPU/0更新；错误及原样输入SHA保留。v2仅修正分组校验：61条来自32组，旧24组加8新组。数据原文、负例、训练方法不变。\n\n本轮在质量结果出现前登记。64对原文/原译完整复核：27保留、37隔离；两模型原生greedy全部54条实际全文读完，8个不同词条有明确源文错误，其中6长文、4角色或条件。神名完全删除与音译不同严格区分；动态末日字段查原MOD函数确认未来完整命题后才认定追加已经到来的错误。全部助手判断，不是人工金标。\n\n'+
            '唯一实验方向是扩充错误覆盖：原53对全部字段不改，加入8对（7原G750输出、1冻结44DPO输出），不混入两负例刷新版本。从原G750重起，全32层rank16/scale20，LR1e-6、beta.1、freshAdam，有效batch2两未裁剪梯度平均后clip1。44更新88曝光；semantic42排序，61条先全见再重复前27。22只诊断、44固定；数据数量、token开销和重复频率与原53不同，不能称等算力或独立隔离负例生成政策的因果实验。实际预算：'+json.dumps(stats,ensure_ascii=False)+'。\n\n'+
            '旧53同图reference逐项复用，8新reference由相同可微图求得；短长单对/平均梯度恒等式、有限性、保存重载重置与首步完全重放须实际通过。完整200开发COMET/BLEU/chrF，冻结决定后完整已暴露300；原53为主要对照，刷新53/同53SFT/58/44/G750/DeepSeek十次为缓存次要对照。两评测集均非独立确认，challenge正文仍封存。不裁切、不漏条、不编分。计算后实际读案例、画曲线、追加Excel与人工空栏，经保留核查/视觉/原子提交/读回才称留档完成。\n')
    with (QUEUE/'README_ZH.md').open('x') as f:f.write('# 原53加8的61对DPO有限队列\n\n详见docs/36和configs/deployment_round2_v2_20261008.json。CPU数据完整token/原53字典/身份隔离已验证；登记时GPU未跑。先技术检查，再44更新88曝光，独立训练审计，200生成评分冻结决定，300生成评分及独立总审计。之后图、案例、同27机制诊断和主Excel仍待实际完成。无新API/模型下载。\n')
    files=[PROTOCOL,doc,Path(__file__),ROOT/'reports/deployment-round2-preparation-20261008/failure-record.json',QUEUE/'data-preflight.json',QUEUE/'case-review-plan.json',MINING/'mining-audit.json',reference,
        ROOT/'scripts/audit_deployment_round2_selection_20261008.py',ROOT/'scripts/audit_deployment_round2_generation_20261008.py',ROOT/'scripts/review_deployment_outputs_round2_20261008.py',
        *created,*[ROOT/'scripts'/f'{s}.py' for s in sources],*[Path(f['path']) for f in audit['files']],*[Path(f['path']) for f in cfg['frozen_data']],
        *[ROOT/'reports/negative-refresh-v2-20261008'/n for n in ['summary.json','independent-audit.json','dev200.comparison.json','regression300.comparison.json']]]
    save(QUEUE/'freeze.json',dict(status='FROZEN_BEFORE_GPU',utc=utc(),files=list({str(p):item(p) for p in files}.values())),exclusive=True)
    save(QUEUE/'state.json',dict(utc=utc(),stage='DATA_AND_PROTOCOL_PREPARED_GPU_NOT_RUN',pid=None,thread_heartbeat='automation-2',automatic_monitoring=False),exclusive=True)
    verify(read(QUEUE/'freeze.json')['files'])
    print({'status':'CPU_PREPARED_FROZEN_GPU_NOT_RUN','protocol_sha256':sha(PROTOCOL),**stats},flush=True)

if __name__=='__main__':
    try:main()
    except BaseException:
        folder=ROOT/'reports/deployment-round2-preparation-20261008';folder.mkdir(exist_ok=True)
        with (folder/f'failure-{__import__("time").time_ns()}.txt').open('x') as f:f.write(__import__('traceback').format_exc())
        raise
