"""Register two actual changed greedy negatives on the same53 sources; CPU only."""
import copy
import json
import shutil
from collections import Counter
from pathlib import Path

from deployment_sft_support_20261008 import ROOT, check_frozen, item, read, read_jsonl, save, sha, utc, verify
from mine_training_errors_20261004 import norm

OLD = ROOT / 'data/prepared/ek2-deployment-errors-v1-20261008'
PACKAGE = ROOT / 'data/prepared/ek2-negative-refresh-v2-20261008'
QUEUE = ROOT / 'reports/negative-refresh-v2-queue-20261008'
REPORT = ROOT / 'reports/negative-refresh-v2-20261008'
PROTOCOL = ROOT / 'configs/negative_refresh_v2_20261008.json'
DIAGNOSTIC = ROOT / 'reports/deployment-error-greedy-diagnostic-v2-20261008'
REFRESH_IDS = ['EK2-38c3492826ab0907e330', 'EK2-f89ad9c6a92ef29f77ed']
UNCHANGED_ERROR = 'EK2-833d8cde475c999f3eba'


def main():
    check_frozen()
    assert read(ROOT/'reports/deployment-sft-queue-20261008/workbook-postcommit-check.json')['status'] == 'PASS'
    review = read(DIAGNOSTIC/'semantic-review.json')
    rawpath = DIAGNOSTIC/'generated-candidates.jsonl'
    assert sha(rawpath) == review['raw_output_sha256'] and set(review['persistent_ids']) == set(REFRESH_IDS+[UNCHANGED_ERROR])
    raw = {r['segment_id']:r for r in read_jsonl(rawpath)}
    oldpairs = read(OLD/'preference-pairs.json')
    oldby = {p['segment_id']:p for p in oldpairs}
    assert raw[UNCHANGED_ERROR]['raw_text'] == oldby[UNCHANGED_ERROR]['rejected_candidate']
    assert not any(p.exists() for p in [PACKAGE, QUEUE, REPORT, PROTOCOL])
    pairs = copy.deepcopy(oldpairs)
    reasons = {
        REFRESH_IDS[0]: ('around [activity.Custom(\'GetAnimalType\')]', '如果我想生存，就必须保持静止', '第二段省略特定动物周围的范围及第二次动物调用，不能以第一段出现动物代替该条件范围。'),
        REFRESH_IDS[1]: ('the diverse interpretations of his teachings', '思考他对教义的不同解读', '把别人对他教义的解释，转成他自己对教义的解读，解释者所属错误仍在。'),
    }
    for p in [PACKAGE, QUEUE, REPORT]: p.mkdir()
    (PACKAGE/'canonical').mkdir(); (PACKAGE/'training/sft').mkdir(parents=True)
    for rel in ['canonical/train_sft.jsonl','canonical/valid.jsonl','training/sft/train.jsonl','training/sft/valid.jsonl','prompt.json']:
        shutil.copyfile(OLD/rel,PACKAGE/rel)
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained('/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit',local_files_only=True,trust_remote_code=False)
    prompt = read(PACKAGE/'prompt.json')
    messages = read_jsonl(PACKAGE/'training/sft/train.jsonl')
    changed = []
    for p,m in zip(pairs,messages):
        identifier = p['segment_id']
        if identifier not in REFRESH_IDS:
            assert p == oldby[identifier]
            continue
        g=raw[identifier]; before=copy.deepcopy(oldby[identifier]); source_ev,negative_ev,reason=reasons[identifier]
        assert g['raw_text'] != before['rejected_candidate'] and g['stop_reason']=='eos' and g['failure_traceback'] is None
        assert source_ev in p['source'] and negative_ev in g['raw_text']
        assert tok.decode(g['generated_token_ids'],skip_special_tokens=False)==g['raw_text']
        tokens=tok.apply_chat_template(m['messages'][:-1]+[{'role':'assistant','content':g['raw_text']}],tokenize=True,return_dict=False,add_generation_prompt=False,**prompt['chat_template_kwargs'])
        assert tokens[:p['prefix']]==p['chosen_tokens'][:p['prefix']] and len(tokens)<=1024 and 248046 in tokens[-2:]
        p.update(rejected_candidate=g['raw_text'],rejected_tokens=tokens,rejected_target_tokens=len(tokens)-p['prefix'],negative_arm='deployment53_dpo',negative_index=g['arm_index'],negative_arm_index=g['arm_index'],negative_generated_token_ids=g['generated_token_ids'],negative_stop_reason='eos',negative_stop='eos')
        p['negative_refresh_provenance']={'prior_pair':before,'diagnostic_raw':item(rawpath),'diagnostic_review':item(DIAGNOSTIC/'semantic-review.json'),'generator':item(Path(g['generator'])/'adapters.safetensors'),'full_source_reference_and_output_actually_read':True,'source_evidence':source_ev,'negative_evidence':negative_ev,'reason_zh':reason,'target_rewrite':False,'negative_rewrite':False,'human_gold':False}
        p['review']={**before['review'],'arm':'deployment53_dpo','source_evidence':source_ev,'negative_evidence':negative_ev,'reason_zh':reason,'raw_text_sha256':__import__('hashlib').sha256(g['raw_text'].encode()).hexdigest()}
        changed.append({'segment_id':identifier,'source':p['source'],'original_target':p['project_target'],'old_negative':before['rejected_candidate'],'new_negative':g['raw_text'],'reason_zh':reason,'source_evidence':source_ev,'negative_evidence':negative_ev,'old_target_tokens':before['rejected_target_tokens'],'new_target_tokens':p['rejected_target_tokens'],'human_gold':False,'full_text_read':True})
    assert len(changed)==2 and len(pairs)==53 and sum(p!=q for p,q in zip(pairs,oldpairs))==2
    assert all(p['chosen_tokens']==q['chosen_tokens'] and p['source']==q['source'] and p['project_target']==q['project_target'] for p,q in zip(pairs,oldpairs))
    save(PACKAGE/'preference-pairs.json',pairs,exclusive=True)
    exposures=(pairs*2)[:88]; frequencies=Counter(p['segment_id'] for p in exposures)
    stats=copy.deepcopy(read(ROOT/'configs/deployment_error_dpo_20261008.json')['arms']['dpo'])
    stats.update(run='runs/2026-10-08_negative_refresh_dpo_v2_01',package=str(PACKAGE.relative_to(ROOT)),rejected_tokens_total=sum(p['rejected_target_tokens'] for p in exposures),rejected_tokens_per_unique_pass=sum(p['rejected_target_tokens'] for p in pairs),max_complete_sequence=max(max(len(p['chosen_tokens']),len(p['rejected_tokens'])) for p in pairs))
    assert stats['chosen_tokens_total']==sum(p['chosen_target_tokens'] for p in exposures)==7731
    order=read(OLD/'training-order.json'); order.update(**{k:v for k,v in stats.items() if k not in ['run','package','initial_loss_reference_run']})
    assert order['ids']==[p['segment_id'] for p in exposures] and order['groups']==[[p['segment_id'] for p in exposures[i:i+2]] for i in range(0,88,2)]
    save(PACKAGE/'training-order.json',order,exclusive=True)
    ids={p['segment_id'] for p in pairs}; groups={p['group_id'] for p in pairs}; sources={norm(p['source']) for p in pairs}; isolation={}
    for name,path in [('dev200',PACKAGE/'canonical/valid.jsonl'),('exposed_regression300',ROOT/'runs/2026-09-27_independent_test300_01/inputs/prompts.jsonl')]:
        rs=read_jsonl(path); overlaps={'ids':sorted(ids&{r['segment_id'] for r in rs}),'groups':sorted(groups&{r.get('leakage_group_id',r.get('group_id')) for r in rs}),'normalized_sources':sorted(sources&{norm(r['source']) for r in rs})}
        assert not any(overlaps.values()); isolation[name]={'rows':len(rs),'checks':overlaps,'input':item(path)}
    challenge=ROOT/'data/prepared/ek2-real-v0.1/ids/challenge.jsonl'; meta=read_jsonl(challenge)
    assert all(set(r)=={'segment_id','leakage_group_id'} for r in meta) and not ids&{r['segment_id'] for r in meta} and not groups&{r['leakage_group_id'] for r in meta}
    isolation['challenge_identity_only']={'id_overlap':0,'group_overlap':0,'body_read':False,'normalized_body_checked':False,'input':item(challenge)}
    selection={'status':'PASS','utc':utc(),'scope':'TWO_CHANGED_REJECTED_TEXTS_SAME53_SOURCES_TARGETS_ORDER','same_sources_chosen_and_order':True,'unchanged51_pairs_exact':True,'legacy44_pairs_exact':True,'refreshed_negatives':2,'unchanged_persistent_error':UNCHANGED_ERROR,'raw':item(rawpath),'full_actual_review':item(DIAGNOSTIC/'semantic-review.json'),'old_pairs':item(OLD/'preference-pairs.json'),'rows':changed,'isolation':isolation,'human_gold':False,'targets_rewritten':0,'negative_rewrites':0,'new_sources':0,'negative_tokens_not_matched':True,'refresh_exposure_counts':{k:frequencies[k] for k in REFRESH_IDS}}
    save(PACKAGE/'selection.json',selection,exclusive=True);save(QUEUE/'data-preflight.json',{**selection,**stats},exclusive=True)
    shutil.copyfile(ROOT/'reports/deployment-error-queue-20261008/legacy-origin-crosswalk.json',QUEUE/'legacy-origin-crosswalk.json')
    cfg=read(ROOT/'configs/deployment_error_dpo_20261008.json')
    cfg.update(created_utc=utc(),status='PREREGISTERED_GPU_NOT_RUN',scope='POST_TEST_EXPLORATORY_TWO_REAL_GREEDY_NEGATIVE_REFRESH',hypothesis='Same53 original chosen pairs and fixed44 updates; replace only two obsolete negative strings with actual full greedy outputs that still contain source-supported errors. Test once whether refreshing the error path helps; no presumed hardness or benefit.',generation_run='runs/2026-10-08_negative_refresh_generation_v2_01',training_data='Same53 sources, original targets and order;51 full pair dictionaries exact,2 real rejected texts refreshed. Original44 preserved. No invented negative or target rewrite.',reference_cache='Original44 same-graph reference constants exact; recompute9 additions including2 changed negatives at originalG750 with the differentiable DPO auxiliary graph, zero updates.',technical_probe='Original short/long and new9 probes, plus both actually refreshed pairs and their raw mean-gradient group; finite gradients, save/reload/reset/first-step replay; full200 native validation. Fresh Adam.',arms={'dpo':stats},frozen_data=[item(p) for p in sorted(PACKAGE.rglob('*')) if p.is_file()],result_key='refreshed53_dpo',paired_control={'report':'reports/deployment-sft-20261008','arm':'deployment53_dpo','run':'runs/2026-10-08_deployment_error_dpo_01','evidence':'Frozen same53 original DPO full500; same parent,chosen targets/order/LR/objective/44 updates88 exposures. Rejected texts,tokens and reference probabilities differ. Reuse all prior endpoints andDeepSeek10 without regeneration.'},negative_refresh_ids=REFRESH_IDS)
    cfg['evaluation']['primary_contrast']='refreshed53_dpo minus deployment53_dpo; also deployment53_sft/legacy44/58/G750/DeepSeek10. Same original chosen inputs and hyperparameters; unequal rejected-token compute. No independent or stable-win claim.'
    cfg['limitations']=['Only two changed negatives, both previously seen training sources; not a broad new-data study or independent accuracy sample.','Original targets and assistant semantic review are fallible, not human gold.','Training negative generator is frozen53 DPO endpoint, but new training starts originalG750; no continuation of an unpromoted endpoint.','Same53 chosen sources,target tokens,order,updates and exposures; negative lengths and reference logps change, not equalcompute.','The third persistent error is identical to its old negative and stays unchanged, not claimed as newly refreshed.','Dev200 and exposed regression300 repeatedly explored; challenge body stays unopened.','Teacher-forced preference margin is diagnostic, not evidence of greedy repair.','All failed,empty,capped,repeated or scoring-overflow candidates must be preserved in full; no deletion,rewriting,truncation,omitted scores or arbitrary penalties.']
    longest=max(pairs,key=lambda p:max(len(p['chosen_tokens']),len(p['rejected_tokens'])))
    cfg['expected_single_probe_count']=3+(longest['segment_id']!=pairs[0]['segment_id'])+2
    cfg['expected_accumulation_probe_count']=2+(longest['segment_id'] not in [p['segment_id'] for p in exposures[:2]])+1
    save(PROTOCOL,cfg,exclusive=True)
    save(QUEUE/'case-review-plan.json',{'status':'REGISTERED_BEFORE_OUTPUTS','fixed_prior_cases':item(ROOT/'reports/deployment-sft-20261008/selected-cases.json'),'include_all_prior40':True,'new_selection':'largest2COMET gain/drop per split and all structural candidates, de-duplicate; full outputs actually read, never drop metrics','training_diagnostic':'same30 exact registered prompts after fixed44,compare all9 prior specific errors,not independent','human_gold':False},exclusive=True)
    modules=['deployment_error_support_20261008','run_deployment_error_dpo_20261008','deployment_error_native_valid_20261008','decode_deployment_error_dpo_20261008','analyze_deployment_error_dpo_20261008','run_deployment_error_queue_20261008','audit_deployment_error_training_20261008','verify_deployment_error_dpo_20261008']
    mapping={m:m.replace('deployment_error','negative_refresh').replace('_20261008','_v2_20261008') for m in modules};created=[]
    for source,dest in mapping.items():
        text=(ROOT/'scripts'/f'{source}.py').read_text()
        for a,b in mapping.items():text=text.replace(a,b)
        text=text.replace('deployment53_dpo','refreshed53_dpo')
        if source==modules[0]:
            text=text.replace("from error_coverage_low_lr_support_20261006 import check_frozen as previous","from deployment_sft_support_20261008 import check_frozen as previous").replace('reports/deployment-error-queue-20261008','reports/negative-refresh-v2-queue-20261008').replace('reports/deployment-error-dpo-20261008','reports/negative-refresh-v2-20261008').replace('configs/deployment_error_dpo_20261008.json','configs/negative_refresh_v2_20261008.json').replace("OLD_REPORT=ROOT/'reports/error-coverage-20261004'","OLD_REPORT=ROOT/'reports/deployment-sft-20261008'").replace('data/prepared/ek2-deployment-errors-v1-20261008','data/prepared/ek2-negative-refresh-v2-20261008')
        if source==modules[1]:
            marker="    save(run/'outputs/all-objective-probes.json'"
            assert marker in text
            text=text.replace(marker,"    refresh_pairs=[next(p for p in pairs if p['segment_id']==i) for i in cfg['negative_refresh_ids']]\n    for i,p in enumerate(refresh_pairs,1):probes.append(objective_probe(p,f'objective-probe-refresh-{i}.json'))\n"+marker)
            marker="    save(run/'outputs/all-accumulation-probes.json'"
            assert marker in text
            text=text.replace(marker,"    accumulation_checks.append(objective.probe(refresh_pairs,run/'outputs/accumulation-probe-refreshed-two.json',save,item))\n"+marker)
        if source==modules[4]:
            text=text.replace("(key,'expanded58_dpo')])","(key,'expanded58_dpo'),(key,'deployment53_dpo'),(key,'deployment53_sft')])")
            for a in ["aggregate['COMET']['expanded58_dpo']","aggregate['BLEU']['expanded58_dpo']","refreshed53_dpo_minus_expanded58_dpo"]:text=text.replace(a,a.replace('expanded58_dpo','deployment53_dpo'))
            text=text.replace('Exploratory53 versus58 real-pair deployment data replacement; sameG750/LR/44 updates88 exposures, unequal unique counts/tokens/repetition/mining policies.','Exploratory refresh of two actual incorrect greedy negatives, same53 original chosen/order/44 updates88 exposures; rejected-token lengths and probabilities differ.')
        if source==modules[6]:
            marker="    steps=read_jsonl(run/'logs/train_steps.jsonl');assert len(steps)==44"
            extra="""    before_pairs=read(Path(read(PACKAGE/'selection.json')['old_pairs']['path']))
    raw={r['segment_id']:r for r in read_jsonl(Path(read(PACKAGE/'selection.json')['raw']['path']))}
    changed=[]
    for p,b in zip(pairs,before_pairs):
        assert p['segment_id']==b['segment_id'] and p['chosen_tokens']==b['chosen_tokens'] and p['project_target']==b['project_target'] and p['source']==b['source']
        if p['segment_id'] in cfg['negative_refresh_ids']:
            assert p['rejected_candidate']==raw[p['segment_id']]['raw_text'] and p['negative_generated_token_ids']==raw[p['segment_id']]['generated_token_ids']
            assert p['rejected_candidate']!=b['rejected_candidate'] and p['negative_refresh_provenance']['prior_pair']==b
            changed.append(p['segment_id'])
        else:assert p==b
    assert set(changed)==set(cfg['negative_refresh_ids']) and len(changed)==2
"""
            assert marker in text;text=text.replace(marker,extra+marker)
            text=text.replace("'same_update_exposure_budget_not_token_or_repeat_matched':True","'same_chosen_order_update_exposure_budget':True,'refreshed_negatives':2,'rejected_tokens_not_matched':True")
        out=ROOT/'scripts'/f'{dest}.py';assert not out.exists();compile(text,str(out),'exec');out.write_text(text);created.append(out)
    doc=ROOT/'docs/34-同53对真实greedy负例刷新.md'
    doc.write_text('# 同53对真实greedy负例刷新\n\n训练前登记。同53DPO在九个已见具体错误中仍有三个；同53SFT只修复三个且回归发生正常EOS短重复。教义解释者和动物范围两条DPO新输出不同于旧负例，但原文支持的错误仍在；授予住房武器那条全文与旧负例一致，不冒充新负例。本轮只换两条完整实际输出，51对字典及原44全保留，53原文/项目原译/顺序/起点不改。助手判断不是人工金标，既有训练侧诊断不是独立准确率。\n\n假设是较贴近现有生成错误路径的负例可能更有效，未预设它们概率更高或一定提高质量。从原G750重新训练，同LR1e-6/beta0.1/32层rank16/scale20/freshAdam，平均两条未裁剪梯度后clip1，固定44更新/88曝光/7731原译token；负例token和参考概率变化如实记录，不称算力完全相同。22仅诊断，44固定，不在已暴露300上选点。\n\nGPU先做原短长单对/累积及两刷新例同图参考概率和梯度身份、有限性、保存重载/重置/首步复算；全部通过才正式训练。串行保护48GiB，不与Excel重导出并发GPU。开发完整200 COMET/BLEU/chrF并冻结门槛决定，然后评完整已暴露300，500全文与逐项哈希/预算/指标独立审计。复用原53/44/58和DeepSeek十轮缓存，无新模型/API/费用。challenge正文封存；全文/失败/曲线/关键案例/人工空列实际追加Excel核验后才完成。\n\n本次数据门槛不是“8条新增语料”的新检索批次，而是已有通过复核的53源文中两条负例政策对照；不降低先前新增语料门槛，不新增或编造源文/原译。训练后再复测相同30条，保留对第三顽固错误及新退化的结果，不只看teacher-forced margin。\n')
    (QUEUE/'README_ZH.md').write_text('# 同53真实负例刷新有限队列\n\n只执行一次：GPU技术核验→44固定更新→训练CPU审计→200开发生成/全文评分/冻结决定→已暴露300→500独立审计。登记时GPU尚NOT RUN，计算完成后仍需曲线/案例/同30诊断及主Excel留档。协议docs/34和configs/negative_refresh_v2_20261008.json。现有健康进程不重复启动，任何故障保留输入/权重并另建版本；任何评分超容量保留全文并停止该尝试，不能删行或截断。\n')
    freeze_paths=[PROTOCOL,doc,Path(__file__),QUEUE/'data-preflight.json',QUEUE/'legacy-origin-crosswalk.json',QUEUE/'case-review-plan.json',rawpath,DIAGNOSTIC/'semantic-review.json',DIAGNOSTIC/'raw-audit.json',*created,*[Path(p['path']) for p in cfg['frozen_data']],*[ROOT/'reports/deployment-sft-20261008'/n for n in ['summary.json','independent-audit.json','dev200.comparison.json','regression300.comparison.json']]]
    freeze_paths.extend(ROOT/'scripts'/n for n in ['generate_deployment_errors_20261008.py','accumulation_objective_20261003.py','grpo_precision.py','grpo_reward_worker.py'])
    save(QUEUE/'freeze.json',{'status':'FROZEN_BEFORE_GPU','utc':utc(),'files':list({str(p):item(p) for p in freeze_paths}.values())},exclusive=True);verify(read(QUEUE/'freeze.json')['files'])
    save(QUEUE/'state.json',{'stage':'DATA_AND_PROTOCOL_PREPARED_GPU_NOT_RUN','utc':utc(),'pid':None,'child_pid':None,'training_updates':0,'thread_heartbeat':'automation-2','automatic_monitoring':False},exclusive=True)
    save(QUEUE/'plan.json',{'status':'REGISTERED_GPU_NOT_RUN','utc':utc(),'protocol':item(PROTOCOL),'changed_negatives':2,'new_sources':0,'pipeline':['GPU_PROBES','44UPDATES','TRAINING_AUDIT','DEV200_FREEZE','REG300','FULL500_AUDIT','FULL30_DIAGNOSTIC','CURVES_CASES_EXCEL'],'archive_pending':True},exclusive=True)
    with (ROOT/'docs/13-持续训练与筛选记录.md').open('a') as f:f.write('\n\n## '+utc()+' 两条真实greedy负例刷新对照登记\n\n原53来源/原译/token/顺序不变，51对逐项不变、原44保留；仅动物范围及教义解释者两条换为现有53DPO完整真实greedy输出，第三条相同旧负例不算刷新。全文已读与原文错误证据已记录，非人工金标。原G750/LR1e-6/beta0.1/44更新88曝光，原译7731、负例'+str(stats['rejected_tokens_total'])+'（旧7533），非相同算力。ID/组/NFKC/挑战身份隔离CPU实跑PASS；GPU短长/两刷新例梯度等检查和训练/新评分尚NOT RUN。有限队列冻结已验证；主Excel126/208上一组已完整提交，无下载/API/外发。\n')
    state=read(ROOT/'status.json');state.update(stage='NEGATIVE_REFRESH53_PREPARED_GPU_NOT_RUN',active_run=None,active_runs=[],updated_utc=utc());state['negative_refresh53']={'status':'PREPARED_GPU_NOT_RUN','queue':str(QUEUE.relative_to(ROOT)),'report':str(REPORT.relative_to(ROOT)),'protocol':item(PROTOCOL),'refreshed_negatives':2,'new_sources':0,**stats};save(ROOT/'status.json',state)
    print({'status':'CPU_PREPARED_FROZEN_GPU_NOT_RUN','changed_negatives':2,'chosen_tokens':7731,'rejected_tokens':stats['rejected_tokens_total'],'max_sequence':stats['max_complete_sequence']},flush=True)


if __name__=='__main__':main()
