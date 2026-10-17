"""Preserve legacy44, add14 actual-error pairs, fix88 exposures before updates."""
import hashlib
import json
import shutil
from collections import Counter
from string import Template
from error_coverage_support_20261004 import ROOT, QUEUE, REPORT, PROTOCOL, PACKAGE, read, read_jsonl, item, save, utc, sha, verify
from mine_training_errors_20261004 import norm


def main():
    from independent_replay_support_20261004 import check_frozen
    check_frozen()
    sampling=ROOT/'reports/training-error-sampling-20261004'
    verify(read(sampling/'freeze.json')['files']);verify(read(sampling/'complete.json')['files'])
    review=read(sampling/'preference-review.json');assert review['minimum_met'] and review['selected_unique_sources']==14
    assert not any(p.exists() for p in [QUEUE,REPORT,PROTOCOL,PACKAGE])
    original=ROOT/'data/prepared/ek2-coverage-preference-v2-20261003'
    old=read(original/'preference-pairs.json');new=read(sampling/'accepted-candidates.json');assert len(old)==44 and len(new)==14
    old_rows={r['segment_id']:r for r in read_jsonl(original/'canonical/train_sft.jsonl')}
    old_messages={r['segment_id']:m for r,m in zip(read_jsonl(original/'canonical/train_sft.jsonl'),read_jsonl(original/'training/sft/train.jsonl'))}
    raw=read_jsonl(sampling/'sampled-candidates.jsonl');selected={r['index'] for r in review['rows'] if r['decision']=='SELECTED_SOURCE_SUPPORTED_PREFERENCE'}
    prompt=read(original/'prompt.json');entries=[{'pair':dict(p),'row':old_rows[p['segment_id']],'messages':old_messages[p['segment_id']],'origin':'legacy44'} for p in old]
    for p in new:
        g=raw[p['negative_index']-1];r=p['original_row']
        assert g['index'] in selected and g['segment_id']==r['segment_id']==p['segment_id'] and g['raw_text']==p['rejected_candidate'] and g['stop_reason']=='eos'
        assert r['target']==p['project_target'] and r['source']==p['source'] and r['leakage_group_id']==p['group_id'] and not r['synthetic']
        assert not p['target_rewrite'] and not p['negative_rewrite']
        conversation={'messages':[{'role':'system','content':prompt['system']},{'role':'user','content':Template(prompt['user_template']).substitute(module=r['module'],context=r['context'],source=r['source'])},{'role':'assistant','content':r['target']}]}
        entries.append({'pair':dict(p),'row':r,'messages':conversation,'origin':'new14'})
    entries.sort(key=lambda e:hashlib.sha256(('semantic42:'+e['row']['segment_id']).encode()).hexdigest())
    assert len(entries)==len({e['row']['segment_id'] for e in entries})==58
    selected_ids={e['row']['segment_id'] for e in entries};selected_groups={e['row']['leakage_group_id'] for e in entries};selected_sources={norm(e['row']['source']) for e in entries}
    held=[('dev200',original/'canonical/valid.jsonl'),('exposed_regression300',ROOT/'runs/2026-09-27_independent_test300_01/inputs/prompts.jsonl')]
    isolation={}
    for name,path in held:
        pop=read_jsonl(path);checks={'ids':sorted(selected_ids&{r['segment_id'] for r in pop}),'groups':sorted(selected_groups&{r.get('leakage_group_id',r.get('group_id')) for r in pop}),'normalized_sources':sorted(selected_sources&{norm(r['source']) for r in pop})}
        assert not any(checks.values());isolation[name]={'checks':checks,'input':item(path),'rows':len(pop)}
    challenge=ROOT/'data/prepared/ek2-real-v0.1/ids/challenge.jsonl';metadata=read_jsonl(challenge)
    assert not selected_ids&{r['segment_id'] for r in metadata} and not selected_groups&{r['leakage_group_id'] for r in metadata}
    isolation['challenge_identity_only']={'id_overlap':0,'group_overlap':0,'body_read':False,'input':item(challenge)}
    QUEUE.mkdir();REPORT.mkdir();PACKAGE.mkdir()
    for folder in ['canonical','training/sft']:(PACKAGE/folder).mkdir(parents=True)
    for file in ['canonical/valid.jsonl','training/sft/valid.jsonl','prompt.json']:shutil.copyfile(original/file,PACKAGE/file)
    for file,data in [('canonical/train_sft.jsonl',[e['row'] for e in entries]),('training/sft/train.jsonl',[e['messages'] for e in entries])]:
        with (PACKAGE/file).open('x') as f:
            for row in data:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    from transformers import AutoTokenizer
    from sft_support import serialize_data
    base='/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit';tok=AutoTokenizer.from_pretrained(base,local_files_only=True,trust_remote_code=False)
    serialized=serialize_data(PACKAGE,tok,'train_sft');pairs=[]
    for entry,t in zip(entries,serialized):
        pair=entry['pair'];conversation=entry['messages']['messages']
        rejected=tok.apply_chat_template(conversation[:-1]+[{'role':'assistant','content':pair['rejected_candidate']}],tokenize=True,return_dict=False,add_generation_prompt=False,**prompt['chat_template_kwargs'])
        assert rejected[:t['prefix']]==t['tokens'][:t['prefix']] and t['prefix']<len(rejected)<=1024
        assert 248046 in rejected[-2:] and 248046 in t['tokens'][-2:]
        if entry['origin']=='legacy44':
            assert t['tokens']==pair['chosen_tokens'] and rejected==pair['rejected_tokens'] and t['prefix']==pair['prefix']
        pair.update(coverage_origin=entry['origin'],chosen_tokens=t['tokens'],rejected_tokens=rejected,prefix=t['prefix'],chosen_target_tokens=t['target_tokens'],rejected_target_tokens=len(rejected)-t['prefix'])
        pairs.append(pair)
    save(PACKAGE/'preference-pairs.json',pairs,exclusive=True)
    exposures=(pairs*2)[:88];assert len(exposures)==88 and len({p['segment_id'] for p in exposures})==58
    counts=Counter(p['coverage_origin'] for p in exposures);frequency=Counter(p['segment_id'] for p in exposures)
    stats={'pairs':58,'legacy_pairs':44,'new_pairs':14,'steps':44,'examples_seen':88,'effective_batch_size':2,'chosen_tokens_total':sum(p['chosen_target_tokens'] for p in exposures),'rejected_tokens_total':sum(p['rejected_target_tokens'] for p in exposures),'chosen_tokens_per_unique_pass':sum(p['chosen_target_tokens'] for p in pairs),'rejected_tokens_per_unique_pass':sum(p['rejected_target_tokens'] for p in pairs),'max_complete_sequence':max(max(len(p['chosen_tokens']),len(p['rejected_tokens'])) for p in pairs),'exposure_origins':dict(counts),'frequency_counts':dict(Counter(frequency.values()))}
    assert stats['max_complete_sequence']<=1024
    schedule={'ids':[p['segment_id'] for p in exposures],'groups':[[p['segment_id'] for p in exposures[i:i+2]] for i in range(0,88,2)],'rule':'Pair order SHA semantic42; concatenate two ordered passes then retain first88 exposures.58 unique, first30 repeat. Endpoint44 fixed before any updates or evaluation.','exposure_counts':dict(frequency),**stats}
    save(PACKAGE/'training-order.json',schedule,exclusive=True)
    save(PACKAGE/'selection.json',{'utc':utc(),'status':'DATA_FORMAT_PROVENANCE_AND_ISOLATION_PASS_NOT_HUMAN_GOLD','old44_tokens_exact':True,'new14_complete_actual_outputs_exact':True,'source_review':item(sampling/'preference-review.json'),'all_sampled_outputs':item(sampling/'sampled-candidates.jsonl'),'old_pairs':item(original/'preference-pairs.json'),'isolation':isolation,'targets_rewritten':0,'synthetic_sources':0,'sampling_temperature':.7,'diagnostic_generator':'frozen pureDPO44, not a promoted candidate','training_negatives':'Unchanged complete saved text; shared chat serialization, not historical sampled logp.','human_gold':False,**stats},exclusive=True)
    previous=read(ROOT/'configs/coverage_accum_20261003.json');cfg=dict(previous)
    cfg.update(created_utc=utc(),status='PREREGISTERED_BEFORE_GPU_PROBES_OR_FORMAL_UPDATES',hypothesis='Add14 actual source-reviewed semantic/conditional/literal error pairs to legacy44, with same44 effective-batch2 Adam updates/88 exposures. A broader preference set may outperform the frozen pure44 control; improvement not assumed.',scope='POST_TEST_EXPLORATORY_FIXED_UPDATE_DATA_COMPARISON',passes=2,steps=44,checkpoints=[22,44],exposure_budget=88,selection='Fixed44 endpoint;22 is diagnostic, no checkpoint choice using dev or exposed regression.',generation_run='runs/2026-10-04_error_coverage_generation_01',training_data='44 unchanged historical real preference pairs plus14 new original translations paired with actual sampled localDPO44 errors; no rewrites or synthetic sources.',reference_cache='Reuse verified exact old44 differentiable-graph reference constants, checked against identical legacy tokens and same parent. Compute14 new constants with same DPO value_and_grad auxiliary graph before all updates; discard gradients. Freeze complete58 constants.',arms={'dpo':{'run':'runs/2026-10-04_error_coverage_dpo_01','package':str(PACKAGE.relative_to(ROOT)),'initial_loss_reference_run':'runs/2026-09-27_sft_replay_random_matched_01',**stats}},frozen_data=[item(p) for p in sorted(PACKAGE.rglob('*')) if p.is_file()],paired_control={'report':'reports/coverage-accum-20261003','arm':'batch2_dpo','run':'runs/2026-10-03_coverage_accum_dpo_01','evidence':'Independent replay control precisely reproduced all44 losses/gradient norms, adapter/Adam states22/44 and native200; reuse same500 outputs and scores, not a new repeat.'})
    cfg['evaluation']=dict(previous['evaluation']);cfg['evaluation'].update(primary_contrast='expanded58 DPO minus frozen pure44 DPO; both44 updates/88 exposures/sameG750, full200 dev and exposed300 descriptive audit; paired group-bootstrap2000. Token counts, repeat frequencies and negative source distribution differ; not compute/token matched.',regression_reselection=False)
    cfg['limitations']=previous['limitations']+['Same update/exposure budget, but different unique data, sequence tokens and per-example repetition frequencies; no isolated algorithmic causal claim.','New14 negatives sampled at0.7 from diagnosticDPO44, historical44 from older rollout policies. Mining distribution changes with data; training objective/inference remain unchanged.','Thirty originals quarantined among56 risk-enriched reviews; not a corpus-wide error rate. No comprehensive export-revision or independent human gold confirmation.']
    save(PROTOCOL,cfg,exclusive=True);save(QUEUE/'data-preflight.json',{'utc':utc(),'status':'PASS','isolation':isolation,**stats},exclusive=True)
    save(QUEUE/'state.json',{'utc':utc(),'stage':'DATA_AND_PROTOCOL_PREPARED_GPU_NOT_RUN','automatic_monitoring':False,'pid':None},exclusive=True)
    with (ROOT/'docs/30-真实难例覆盖与固定更新预算DPO.md').open('x') as f:f.write('# 真实难例覆盖与固定更新预算DPO\n\n训练前登记。回放lambda1无整体收益后，核对56条训练侧原文/原译，隔离30条内容或上下文疑点，26条原译原样保留。17条greedy和78条temperature0.7实际输出全部保留/阅读，按首个明确原文错误选14个不同词条（8长文、7角色/条件）。助手判定不是人工金标；候选排查不是全库错误率。\n\n新数据为原44对＋新14对。新组仍从原G750开始；全32层rank16/scale20/LR1e-6/beta0.1，纯DPO，freshAdam、batch2平均未裁剪梯度后一次clip1，FP32/TF32=0。固定44更新、88暴露；58唯一词条全见一次，按原semantic42排序的前30条再见一次。旧44对照为44词条各两次。更新/例次相同，监督token和重复频率不同，不能说算力或token完全匹配。\n\n复用旧44严格同图reference，14新reference由同value_and_grad辅助输出得到并丢弃梯度；短/长DPO梯度身份、含新词条梯度累加、保存/重载/重置/首步重放需实跑通过。终点44预先固定，22只诊断。之后全200 COMET/BLEU/chrF开发对照，先冻结门槛决定，再生成已暴露300，仅描述和审计；challenge正文不读，不改冻结prompt/原译/旧数据。所有结果、失败、曲线和人工评价栏留档。没有新API、下载或自动检测。\n')
    print(stats)


if __name__=='__main__':main()
