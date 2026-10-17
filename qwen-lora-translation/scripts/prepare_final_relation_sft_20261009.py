"""Close the review and preregister the user's one final bounded experiment."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
import hashlib, json, shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from string import Template
ROOT=Path(__file__).resolve().parents[1]
Q=ROOT/'reports/final-relation-sft-queue-20261009'
P=ROOT/'data/prepared/ek2-final-relation-sft-20261009'
C=ROOT/'reports/relation-family-coverage-20261009'
def read(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x') as f: json.dump(d,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def item(p): return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
def main():
    assert not Q.exists() and not P.exists()
    Q.mkdir(); P.mkdir()
    now=datetime.now(timezone.utc).isoformat()
    assert not Path('/home/researcher/.codex/automations/automation-2/automation.toml').exists()
    save(Q/'automation-stop.json',dict(status='DELETED_NATIVE_TOOL_AND_LOCAL_ABSENCE_VERIFIED',utc=now,automation_id='automation-2',user_request='停止定时，然后现在做最后一轮',restart_authorized=False))
    notes=[
      ('false_positive','not surprising...land是跨词误命中；原译还省略Morrowind选择不供货的限制。'),
      ('keep','持有者文化不允许蓄养奴隶，否定许可、主体和两个动态概念均保留。'),
      ('false_positive','forbidden knowledge是知识修饰语，不是所检验的许可/禁止行为关系；不据此判整条错误。'),
      ('false_positive','prohibitively expensive指成本过高，不是禁止某项行为。'),
      ('quarantine','有禁止再入大厅的关系，但原译省略大厅和明确许可主体，永不再踏入需上下文补足；本轮不当完整监督。'),
      ('keep','不会再犯任由叛乱发酵的旧错误，保留否定所辖的允许行为及未来承诺。'),
      ('quarantine','原文只说任何措施都无法阻止；原译加入学习死灵术，可能有游戏背景但未核实。'),
      ('keep','被目标人物杀死的施受方向、狼人狂怒和动态姓名均保留。'),
      ('keep','你被蛇身女妖杀死，施受方向明确且原译完整。'),
      ('keep','部族被奴役、国王祭献大多数人、幸存者参加起义并定居的关系完整。'),
      ('keep','冠军被怪物杀死，动态主体和施事均保留。'),
      ('keep','祭司被邪教杀死译为被邪教徒杀死，是集体到成员的合理表达，施受方向不变。'),
      ('quarantine','求见方向正确，但and all强调竟然还带翻译；原译加其他相关人士，不能当完整忠实监督。'),
      ('keep','刺客挫败阴谋而获得谒见维威克的机会，因果和双方身份均保留。'),
      ('false_positive','audience是游行观众，不是求见或觐见。'),
      ('quarantine','divine audience被改成宣讲，并省略purpose and clarity；关系和内容疑点保留。'),
      ('quarantine','求见方向大体正确，但their lands的所属与Great Chapel的限定未完整保留，不为增加类别数量放宽。'),
      ('keep','维尔向凡人提出诱人但危险的交易，凡人范围及多数人至少一次均保留。'),
      ('quarantine','We are not born被译作我们不生殖繁衍，出生方式改成繁殖行为；该背景可能相关但原文不等价。'),
      ('keep','魄伊特对凡人关闭深渊，但我们仍有所知；范围、完成状态和转折均保留。'),
      ('quarantine','原译省略几乎活着、不败和变为不朽巫妖，不能仅因凡人译对就接纳全文。'),
      ('keep','不死叙述者与凡人的区分、力量知识累积及凡人反向看待他均完整。'),
      ('quarantine','one may通过离别馈赠窥见光界被改写为给予凡人能力，原译改写较大；不强判人一定等于人类。'),
      ('false_positive','seals doom是决定命运的习语，没有印章工具关系；不因检索落空判译文错误。'),
      ('false_positive','seal possibilities是封闭可能性，不是印章工具。'),
      ('false_positive','is that...是指示代词问句，不是嵌入的that命题；译文可以成立但不纳入本关系试验。'),
      ('keep','揭露某人秘密崇拜神明，命题主体、谓语和两动态字段完整。'),
      ('quarantine','原译遗漏after death并把未来目的改成已经转化，时间条件有实质损失。'),
      ('keep','若文化群体要强大，家族必须再联合，条件、主体及必要性完整。'),
      ('quarantine','原文只说在此一段时间，原译加被绑，未核实用途上下文。'),
      ('keep','家庭成员表示想参加附近竞技场，嵌入意愿、动态代词与叙述者思考完整。')]
    rows=read(C/'source-candidates.json')['rows'];assert len(rows)==len(notes)==31
    reviewed=[{**r,'semantic_review_status':'ASSISTANT_FULL_TEXT_REVIEW_NOT_HUMAN_GOLD','decision':d,'reason':n,'human_gold':False,'full_source_and_original_reference_read':True,'human_decision':'','human_notes':''} for r,(d,n) in zip(rows,notes)]
    kept=[r for r in reviewed if r['decision']=='keep'];counts=Counter(r['family'] for r in kept)
    assert len(kept)==14 and sum(n>=2 for n in counts.values())>=3
    save(C/'semantic-review.json',dict(utc=now,status='FULL31_REVIEW_COMPLETE',rows=reviewed,counts=dict(Counter(r['decision'] for r in reviewed)),retained_by_family=dict(counts),future_training_consideration_gate=True,assistant_review_not_human_gold=True,targets_rewritten=0))
    save(C/'review-independent-input-audit.json',dict(status='PASS_ALL31_SOURCE_REFERENCE_AND_DECISION_COVERAGE',utc=now,candidates=item(C/'source-candidates.json'),review=item(C/'semantic-review.json'),rows=31,retained=14,unique_retained_groups=len({r['group_id'] for r in kept}),all_original_records_equal=all(r['original_record']==o['original_record'] for r,o in zip(reviewed,rows))))
    old=ROOT/'data/prepared/ek2-deployment-errors-v1-20261008'
    for rel in ['canonical/valid.jsonl','training/sft/valid.jsonl','prompt.json']:
        (P/rel).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(old/rel,P/rel)
    prompt=read(P/'prompt.json')
    kept.sort(key=lambda r:hashlib.sha256(('final-relation-sft-20261009'+r['segment_id']).encode()).hexdigest())
    canonical=[r['original_record'] for r in kept]
    messages=[{'messages':[{'role':'system','content':prompt['system']},{'role':'user','content':Template(prompt['user_template']).substitute(module=r['module'],context=r['context'],source=r['source'])},{'role':'assistant','content':r['target']}]} for r in canonical]
    for rel,rs in [('canonical/train_sft.jsonl',canonical),('training/sft/train.jsonl',messages)]:
        p=P/rel;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('x') as f:
            for r in rs:f.write(json.dumps(r,ensure_ascii=False)+'\n')
    from transformers import AutoTokenizer
    from sft_support import serialize_data
    tok=AutoTokenizer.from_pretrained('/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit',local_files_only=True)
    data=serialize_data(P,tok,'train_sft');valid=serialize_data(P,tok,'valid')
    assert len(data)==14 and len(valid)==200
    save(P/'tokens.json',data);save(P/'training-order.json',dict(ids=[r['segment_id'] for r in data],groups=[[x['segment_id'] for x in data[i:i+2]] for i in range(0,14,2)],passes=1,examples=14,updates=7))
    init=ROOT/'adapters/2026-09-24_metricx_strong_sft_low_lr_01/step-0750'
    config=dict(created_utc=now,status='PREREGISTERED_FINAL_SINGLE_ROUND_BEFORE_GPU',scope='FINAL_REAL_RELATION14_ONE_PASS_SFT_FROM_FROZEN_G750',hypothesis='One pass of diverse unchanged relation examples may transfer beyond isolated mined failures; no promised improvement. Different data and much smaller exposure budget than prior53SFT, not a pure coverage causal comparison.',base_model='/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit',initializer=str(init.relative_to(ROOT)),initializer_sha256=sha(init/'adapters.safetensors'),rank=16,layers=32,scale=20,dropout=0,learning_rate=1e-6,gradient_clip=1.,batch_size=2,gradient_accumulation=2,seed=42,steps=7,passes=1,checkpoints=[7],max_metal_memory_GiB=16,observed_stop_GiB=32,loss='mean of two per-example completion-token mean NLL; average unclipped gradients then clip once',package=str(P.relative_to(ROOT)),run='runs/2026-10-09_final_relation_sft_01',generation_run='runs/2026-10-09_final_relation_generation_01',result_key='relation14_sft',regression_prompts='runs/2026-09-27_independent_test300_01/inputs/prompts.jsonl',initial_loss_reference='runs/2026-10-08_deployment_sft_01/outputs/valid_step_0000.json',chosen_tokens_total=sum(r['target_tokens'] for r in data),complete_tokens_total=sum(len(r['tokens']) for r in data),max_complete_sequence=max(len(r['tokens']) for r in data),training_order_sha256=sha(P/'training-order.json'),generated_arms=['sft'],arms={'sft':dict(run='runs/2026-10-09_final_relation_sft_01',package=str(P.relative_to(ROOT)),pairs=14)},evaluation=dict(dev_rows=200,exposed_regression_rows=300,dev_gate='same frozen G750 gate: full COMET; COMET and BLEU >= G750; no cap/empty/large dynamic repetition; syntax flag count <= G750',regression_reselection=False,DeepSeek='reuse ten caches; no API'),technical_gate=dict(single_grad_probes=2,accumulation_probes=2,abs_gradient=1e-5,relative_L2=1e-5,loss=1e-4,first_step_exact_replay=True,save_reload_reset=True,initial_full200_native_loss_exact=True),final_round=True,automatic_followup=False,further_experiments_after_this=False,challenge_body_open=False,assistant_references_not_gold=True,selection='fixed7 endpoint, not best step',frozen_data=[item(p) for p in sorted(P.rglob('*')) if p.is_file()]+[item(init/'adapters.safetensors'),item(init/'adapter_config.json'),item(C/'semantic-review.json'),item(C/'plan.json')])
    save(ROOT/'configs/final_relation_sft_20261009.json',config)
    save(Q/'plan.json',config);save(Q/'state.json',dict(stage='DATA_REVIEW_AND_CPU_TOKENIZATION_COMPLETE_RUNNER_PENDING',pid=None,formal_updates=0,automatic_followup=False))
    save(Q/'cpu-preparation.json',dict(status='PASS',rows=14,full31_review=True,tokens=14,unchanged_original_dictionaries=True,retained_counts=dict(counts),chosen_tokens=config['chosen_tokens_total'],max_complete_sequence=config['max_complete_sequence'],inherited_isolation_audit=item(C/'cpu-independent-audit.json'),model_loads=0,GPU_calls=0))
    s=read(ROOT/'status.json');s.update(updated_utc=now,stage='FINAL_ROUND_REGISTERED_NO_FURTHER_AUTOMATION',active_run=config['run'],next_action='实现并核查最后14条一次SFT；7更新后完整200开发和300暴露回归、留档，然后停止。',current_automation=read(Q/'automation-stop.json'),final_round=dict(protocol='configs/final_relation_sft_20261009.json',only_one_new_training=True,steps=7,examples=14))
    (ROOT/'status.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(status='PREPARED_NOT_TRAINED',retained=14,by_family=dict(counts),supervised_tokens=config['chosen_tokens_total'],maximum=config['max_complete_sequence']),ensure_ascii=False))
if __name__=='__main__':main()
