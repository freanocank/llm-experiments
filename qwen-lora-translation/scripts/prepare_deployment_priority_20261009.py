"""Preregister a bounded repeat-allocation experiment; preserve every paired text."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
import copy, hashlib, shutil
from collections import Counter
from pathlib import Path
from deployment_round2_support_v2_20261008 import ROOT,read,read_jsonl,save,item,sha,verify,utc,check_frozen

OLDQ=ROOT/'reports/deployment-round2-v2-queue-20261008'
OLDREPORT=ROOT/'reports/deployment-round2-v2-20261008'
PACKAGE=ROOT/'data/prepared/ek2-deployment-priority-20261009'
QUEUE=ROOT/'reports/deployment-priority-queue-20261009'
REPORT=ROOT/'reports/deployment-priority-20261009'
PROTOCOL=ROOT/'configs/deployment_priority_20261009.json'
RUN='runs/2026-10-09_deployment_priority_dpo_01'
KEY='priority61_dpo'

def main():
    check_frozen()
    assert read(OLDQ/'workbook-postcommit-check.json')['status']=='PASS'
    assert read(OLDREPORT/'independent-audit.json')['status']=='PASS'
    assert read(OLDREPORT/'preference-vs-generation-diagnostic.json')['all8_chosen_up_rejected_down']
    old=read(ROOT/'configs/deployment_round2_v2_20261008.json');oldpkg=ROOT/old['arms']['dpo']['package']
    pairs=read(oldpkg/'preference-pairs.json');assert len(pairs)==61
    new8=[p for p in pairs if p['coverage_origin']=='deployment_round2_greedy8']
    old53=[p for p in pairs if p['coverage_origin']!='deployment_round2_greedy8']
    assert len(new8)==8 and len(old53)==53
    # First61 unchanged. Thereafter three fixed blocks of eight new rows plus
    # one old row; no outcome-based choice of which new errors get repeated.
    exposures=list(pairs)
    for i in range(3): exposures.extend(new8+[old53[i]])
    assert len(exposures)==88
    freq=Counter(p['segment_id'] for p in exposures)
    assert all(freq[p['segment_id']]==4 for p in new8)
    assert Counter(freq.values())=={1:50,2:3,4:8}
    assert [p['segment_id'] for p in exposures[:61]]==read(oldpkg/'training-order.json')['ids'][:61]
    for p in [PACKAGE,QUEUE,REPORT,PROTOCOL,ROOT/RUN]:assert not p.exists(),p
    for p in [PACKAGE,QUEUE,REPORT]:p.mkdir(parents=True)
    unchanged=[]
    for p in sorted(oldpkg.rglob('*')):
        if p.is_file() and p.name not in ['training-order.json','selection.json']:
            dest=PACKAGE/p.relative_to(oldpkg);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
            assert sha(p)==sha(dest);unchanged.append({'old':item(p),'new':item(dest)})
    cohort=lambda p:'round2_new8' if p['coverage_origin']=='deployment_round2_greedy8' else 'original53'
    stats=copy.deepcopy(old['arms']['dpo'])
    stats.update(run=RUN,package=str(PACKAGE.relative_to(ROOT)),chosen_tokens_total=sum(p['chosen_target_tokens'] for p in exposures),
        rejected_tokens_total=sum(p['rejected_target_tokens'] for p in exposures),exposure_origins=dict(Counter(p['coverage_origin'] for p in exposures)),
        exposure_cohorts=dict(Counter(cohort(p) for p in exposures)),frequency_counts=dict(Counter(freq.values())))
    save(PACKAGE/'training-order.json',{'ids':[p['segment_id'] for p in exposures],'groups':[[p['segment_id'] for p in exposures[i:i+2]] for i in range(0,88,2)],
        'rule':'All61 original semantic42 order once; then3blocks(each new8 in same semantic42 order + next original53 item). Fixed before new quality results.',
        'exposure_counts':dict(freq),'unchanged_prefix_exposures':61,**stats},exclusive=True)
    selection=read(oldpkg/'selection.json');selection.update(utc=utc(),status='CPU_SAME61_DATA_DIFFERENT_REPEAT_ALLOCATION_NOT_HUMAN_GOLD',same61_full_dictionaries_exact=True,
        prior_selection=item(oldpkg/'selection.json'),unchanged_data_files=unchanged,**stats)
    save(PACKAGE/'selection.json',selection,exclusive=True)
    from transformers import AutoTokenizer
    from sft_support import serialize_data
    tok=AutoTokenizer.from_pretrained(old['base_model'],local_files_only=True,trust_remote_code=False)
    ser=serialize_data(PACKAGE,tok,'train_sft');prompt=read(PACKAGE/'prompt.json');msgs=read_jsonl(PACKAGE/'training/sft/train.jsonl')
    for p,s,m in zip(pairs,ser,msgs):
        assert p['segment_id']==s['segment_id'] and p['chosen_tokens']==s['tokens'] and p['prefix']==s['prefix']
        reject=tok.apply_chat_template(m['messages'][:-1]+[{'role':'assistant','content':p['rejected_candidate']}],tokenize=True,return_dict=False,add_generation_prompt=False,**prompt['chat_template_kwargs'])
        assert reject==p['rejected_tokens']
    cfg=copy.deepcopy(old)
    cfg.update(created_utc=utc(),status='PREREGISTERED_SAMPLING_POLICY_GPU_NOT_RUN',scope='POST_TEST_EXPLORATORY_SAME61_NEW8_REPEAT_ALLOCATION',
        hypothesis='New61 uniform-prefix exposure gave new8 only10 of88 exposures; all8 preference margins improved but5 specific errors persisted. Test fixed4 exposures per new item, while retaining every original53 at leastonce, at same44 updates. Insufficient exposure is a hypothesis, not established cause.',
        training_data='Exactly same61 dictionaries, source/target/negative/tokens. Only repeat allocation and resulting late-tail ordering changed; new8 are all repeated equally, not filtered using endpoint successes.',
        generation_run='runs/2026-10-09_deployment_priority_generation_01',result_key=KEY,arms={'dpo':stats},
        paired_control={'report':str(OLDREPORT.relative_to(ROOT)),'arm':'deployment61_dpo','run':old['arms']['dpo']['run'],'evidence':'Frozen same61 uniform-prefix comparator; no API, old generation or scoring reruns.'},
        schedule_control={'prefix_exposures_identical':61,'first_updates_exact_required':30,'checkpoint22_all_LoRA_Adam_exact_required':True,'new8_exposures':32,'original53_exposures':56},
        frozen_data=[item(p) for p in sorted(PACKAGE.rglob('*')) if p.is_file()])
    cfg['evaluation']['primary_contrast']='priority61_dpo minus frozen deployment61_dpo. Secondary original53/refreshed53/same53SFT/44/58/G750/DS10 cached. Different repeated tokens and late recency; not isolated per-token effect or equal compute.'
    cfg['limitations']=[
        'Same61 real source/target/negative full dictionaries. Original53 retained exactly; no refreshed negatives, invented text or extra source data.',
        'Sampling policy changes repetition frequency and late ordering jointly. New8 exposures10->32, original53 78->56. All61 seen once;44 updates88 exposures unchanged; token compute is not matched.',
        'All8 repeated equally, including3 whose selected errors are absent; this is not cherry-picking five current failures.',
        'Full-sequence likelihood movement does not localize error-token improvements; no claim insufficient exposure is proven.',
        'Fixed44 endpoint,22 diagnostic only; current61 parent not used as initializer. FreshG750/Adam, exact common30-update prefix required.',
        'Dev200 and exposed300 repeatedly explored; not independent confirmation. Challenge body remains sealed. No new API or model downloads.',
        'Stop on score capacity failure with complete text preserved; no truncation, subset omissions, or invented scores.']
    save(PROTOCOL,cfg,exclusive=True)
    pre=read(OLDQ/'data-preflight.json');pre.update(utc=utc(),same61_full_dictionaries_exact=True,unchanged_data_files=unchanged,**stats)
    save(QUEUE/'data-preflight.json',pre,exclusive=True)
    save(QUEUE/'case-review-plan.json',{'utc':utc(),'status':'REGISTERED_BEFORE_GPU','fixed_prior_cases':item(OLDREPORT/'selected-cases.json'),
        'rule':'Prior49 plus top2 new-minus-uniform61 COMET up/down each split plus every new structural or repetition candidate; full source/reference and relevant controls read. Not random error rate.',
        'mechanism':'Same27 mining prompts, nativegreedy512; reuse originalG750,44DPO and uniform61 actual outputs. Read all27 and8 selected errors, report remaining errors and name already correct atG750.',
        'human_gold':False},exclusive=True)
    mappings={
        'deployment_round2_support_v2_20261008':'deployment_priority_support_20261009',
        'run_deployment_round2_dpo_v2_20261008':'run_deployment_priority_dpo_20261009',
        'deployment_round2_native_valid_v2_20261008':'deployment_priority_native_valid_20261009',
        'audit_deployment_round2_training_v2_20261008':'audit_deployment_priority_training_20261009',
        'decode_deployment_round2_dpo_v2_20261008':'decode_deployment_priority_dpo_20261009',
        'analyze_deployment_round2_dpo_v2_20261008':'analyze_deployment_priority_dpo_20261009',
        'verify_deployment_round2_dpo_v2_20261008':'verify_deployment_priority_dpo_20261009',
        'run_deployment_round2_queue_v2_20261008':'run_deployment_priority_queue_20261009'}
    created=[]
    for source,dest in mappings.items():
        text=(ROOT/'scripts'/f'{source}.py').read_text()
        for a,b in mappings.items():text=text.replace(a,b)
        text=text.replace('deployment61_dpo',KEY)
        if source.startswith('deployment_round2_support'):
            text=text.replace('reports/deployment-round2-v2-queue-20261008',str(QUEUE.relative_to(ROOT))).replace("REPORT=ROOT/'reports/deployment-round2-v2-20261008'",f"REPORT=ROOT/'{REPORT.relative_to(ROOT)}'")
            text=text.replace('configs/deployment_round2_v2_20261008.json',str(PROTOCOL.relative_to(ROOT))).replace('data/prepared/ek2-deployment-errors-round2-v2-20261008',str(PACKAGE.relative_to(ROOT)))
            text=text.replace("OLD_REPORT=ROOT/'reports/negative-refresh-v2-20261008'",f"OLD_REPORT=ROOT/'{OLDREPORT.relative_to(ROOT)}'")
            text=text.replace('from negative_refresh_support_v2_20261008 import check_frozen as previous','from deployment_round2_support_v2_20261008 import check_frozen as previous')
        if source.startswith('run_deployment_round2_dpo'):
            a="exposures = (pairs * cfg['passes'])[:cfg['exposure_budget']]; order = [exposures[i:i+2] for i in range(0,len(exposures),2)]"
            b="pairmap={p['segment_id']:p for p in pairs}; exposures=[pairmap[i] for i in read(package/'training-order.json')['ids']]; order=[exposures[i:i+2] for i in range(0,len(exposures),2)]\n    control_steps=read_jsonl(ROOT/cfg['paired_control']['run']/'logs/train_steps.jsonl')"
            assert a in text;text=text.replace(a,b)
            needle="            if step == 1:\n"
            check="            if step<=30:\n                control=control_steps[step-1]\n                assert record['loss']==control['loss'] and record['gradient_norm_before_clip']==control['gradient_norm_before_clip'],'Common prefix diverged'\n                assert [p['segment_id'] for p in pair]==control['segment_ids']\n                append(run/'logs/common-prefix-parity.jsonl',{'step':step,'loss_difference':0.,'gradient_norm_difference':0.})\n"
            assert needle in text;text=text.replace(needle,check+needle,1)
            needle="                cp['valid_loss']=value; checkpoints.append(cp)"
            extra="                if step==22:\n                    control_folder=ROOT/'adapters'/Path(cfg['paired_control']['run']).name/'step-0022'\n                    for filename,live in [('adapters.safetensors',dict(tree_flatten(model.trainable_parameters()))),('optimizer.safetensors',dict(tree_flatten(opt.state)))]:\n                        saved_control=mx.load(str(control_folder/filename));assert set(live)==set(saved_control)\n                        assert all(mx.array_equal(v,live[k]).item() for k,v in saved_control.items()),'Common22 LoRA/Adam mismatch'\n                    save(run/'outputs/common22-tensors.json',{'status':'PASS','all_LoRA_and_Adam_exact':True,'control':str(control_folder)})\n"
            assert needle in text;text=text.replace(needle,extra+needle)
            text=text.replace("pass_number=1+((step-1)*2)//spec['pairs'],pass_numbers=[1+(2*(step-1)+j)//spec['pairs'] for j in range(2)],", "schedule_phase=('common_unique61' if step<=30 else 'unique_to_priority_boundary' if step==31 else 'priority_tail'),")
        if source.startswith('audit_deployment_round2_training'):
            text=text.replace("exposures=(pairs*2)[:88]", "pairmap={p['segment_id']:p for p in pairs};exposures=[pairmap[i] for i in read(PACKAGE/'training-order.json')['ids']]")
            needle="    steps=read_jsonl(run/'logs/train_steps.jsonl');assert len(steps)==44"
            extra="\n    common=read_jsonl(run/'logs/common-prefix-parity.jsonl');assert [r['step'] for r in common]==list(range(1,31));assert all(r['loss_difference']==r['gradient_norm_difference']==0 for r in common)\n    assert read(run/'outputs/common22-tensors.json')['all_LoRA_and_Adam_exact']\n    current53=[p for p in pairs if p['coverage_origin']!='deployment_round2_greedy8'];current8=[p for p in pairs if p['coverage_origin']=='deployment_round2_greedy8']\n    expected=list(pairs)\n    for j in range(3):expected.extend(current8+[current53[j]])\n    assert exposures==expected\n"
            assert needle in text;text=text.replace(needle,needle+extra)
        if source.startswith('analyze_deployment_round2'):
            text=text.replace("(key,'refreshed53_dpo')])","(key,'refreshed53_dpo'),(key,'deployment61_dpo')])")
            # Main contrast metadata is now matched61 sampling policy, not original53.
            start=text.index('    quality_not_lower=');end=text.index("    save(REPORT/f'{split}.summary.json'",start)
            block=text[start:end].replace("['deployment53_dpo']","['deployment61_dpo']").replace('priority61_dpo_minus_deployment53_dpo','priority61_dpo_minus_deployment61_dpo')
            block=block.replace('Exploratory original53 plus8 coverage expansion at same44 updates88 exposures; unique count, token budgets and repeated prefix differ.','Exploratory same61 sampling policy: new8 repeated4each; same44 updates88 exposures but different token budget and late repetition order.')
            text=text[:start]+block+text[end:]
        out=ROOT/'scripts'/f'{dest}.py';assert not out.exists();compile(text,str(out),'exec');out.write_text(text);created.append(out)
    doc=ROOT/'docs/37-同61对难例重复分配.md'
    doc.write_text('# 同61对难例重复分配\n\n'+
        '上一组61对完整500未晋级；训练侧8条整句chosen概率全部上升、rejected全部下降，但5个特定错误仍在。新8只得到10/88次曝光。下一假设是有限更新预算中，难例练习份额不足；这不是已经证实的原因，不据margin预测成功。\n\n'+
        '同61条原文/项目原译/完整负例/全部token逐字保留，不新标数据。唯一实验方向是重复分配：先原semantic42顺序全61一次，再3个固定块，每块原顺序新8一次加原53中的下一个，共27次。8条不按本次修复与否再筛；每条新8共4次，原53各至少一次，前三条两次。新8曝光32、原53曝光56；44更新88曝光不变。频率与后段次序联动，token/耗时不同，不声称纯频率因果或等算力。\n\n'+
        '从原G750和freshAdam重新起跑，LR1e-6/beta0.1/32层rank16/scale20，batch2平均未裁剪梯度后clip1。原技术短长单对/累积/有限性/重载重置首更新实跑通过才训练。前30更新损失/梯度逐项须与同61旧组精确相等，22步所有LoRA/Adam须相等，否则保存失败并停止。22只诊断，固定44末点。\n\n'+
        '同61旧组为主对照，其余缓存为次要对照；完整200开发冻结决定后完整暴露300，COMET/BLEU/chrF全保留，challenge封存。之后同27训练侧greedy完整复核与旧61比较，核查具体纠错和新增损害，不作独立准确率。曲线/全文/人工空栏和所有负结果实际追加Excel验证后才完成。本组结束前不再加另一训练变量。\n')
    (QUEUE/'README_ZH.md').write_text('# 同61对重复分配有限队列\n\n见docs/37与configs/deployment_priority_20261009.json。准备不是训练；GPU短测/前30精确复现/44正式更新/完整500及独立审计须实跑。计算后仍需全文复核、同27诊断、图表和Excel。\n')
    frozen=[PROTOCOL,doc,Path(__file__),QUEUE/'data-preflight.json',QUEUE/'case-review-plan.json',*created,
        *[Path(p['path']) for p in cfg['frozen_data']],
        *[OLDREPORT/f for f in ['summary.json','independent-audit.json','dev200.comparison.json','regression300.comparison.json','preference-vs-generation-diagnostic.json']],
        ROOT/old['arms']['dpo']['run']/'logs/train_steps.jsonl',ROOT/'adapters'/Path(old['arms']['dpo']['run']).name/'step-0022/adapters.safetensors',ROOT/'adapters'/Path(old['arms']['dpo']['run']).name/'step-0022/optimizer.safetensors']
    save(QUEUE/'freeze.json',{'utc':utc(),'status':'FROZEN_BEFORE_GPU','files':list({str(p):item(p) for p in frozen}.values())},exclusive=True)
    save(QUEUE/'plan.json',{'utc':utc(),'protocol':item(PROTOCOL),'runner':str(created[-1]),'registered_steps':44,'sources_unchanged':61,'GPU_short_tests':'NOT_RUN','training':'NOT_RUN','evaluation':'NOT_RUN','archive':'NOT_RUN'},exclusive=True)
    save(QUEUE/'state.json',{'utc':utc(),'stage':'DATA_AND_PROTOCOL_PREPARED_GPU_NOT_RUN','pid':None,'thread_heartbeat':'automation-2','automatic_monitoring':False},exclusive=True)
    print({'status':'PREPARED_CPU_FULL_TOKEN_CHECK_PASS_GPU_NOT_RUN','stats':stats,'protocol':item(PROTOCOL)})

if __name__=='__main__':main()
