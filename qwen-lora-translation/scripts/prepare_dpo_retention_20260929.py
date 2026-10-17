"""Preregister alpha0/alpha1 on the unchanged27 real preference pairs."""
import copy
import os
import py_compile
import unicodedata
from retention_support_20260929 import *

def main():
    from semantic_dpo_support_v2_20260928 import check_frozen as old_check
    old_check()
    assert not QUEUE.exists() and not PROTOCOL.exists()
    cfg=copy.deepcopy(read(ROOT/'configs/semantic_dpo_v2_20260928.json'))
    oldspec=cfg['arms']['dpo']
    cfg.update(created_utc=utc(), scope='POST_TEST_EXPLORATORY_DPO_CHOSEN_NLL_ABLATION',
        hypothesis='Adding chosen-original-translation mean NLL may preserve content while retaining DPO preference gains; alpha1 versus alpha0, same pairs/order/parent/updates.',
        cached_control_run=oldspec['run'], quality_arms=['anchored'],
        generation_run='runs/2026-09-29_dpo_retention_generation_01',
        SFT_auxiliary_loss={'dpo_control':0.0,'anchored':1.0},
        loss={'dpo_control':'softplus(-beta*((sum_logp_chosen-sum_logp_rejected)-(sum_ref_logp_chosen-sum_ref_logp_rejected)))',
              'anchored':'DPO + alpha * (-sum_logp_chosen / chosen_completion_token_count), alpha=1.0; EOS/newline included, prompt masked. Not a 50:50 contribution: the two losses use different reductions.'},
        selection='Fixed54 endpoint. Step27 diagnostic only. No alpha sweep. Replay alpha0 exactly, then reuse old outputs/scores. Freeze dev decision before generating regression; evaluate alpha1 regardless of gate.')
    cfg.pop('supersedes_attempt',None)
    cfg['arms']={}
    for arm,run,alpha in [('dpo_control','runs/2026-09-29_dpo_control_replay_01',0.0),('anchored','runs/2026-09-29_dpo_retention_01',1.0)]:
        cfg['arms'][arm]={**oldspec,'run':run,'chosen_NLL_alpha':alpha}
        assert not (ROOT/run).exists()
    cfg['evaluation']['primary_contrast']='alpha1 anchored minus exactly reproduced alpha0 DPO; original same-pair SFT and historical controls are secondary cached comparisons.'
    cfg['technical_probe']+=' Added objective decomposition: scalar error<1e-4, all496 gradient tensors max absolute error<=1e-4 AND relative L2<=1e-5. Alpha0 each54 step loss/logp/gradient norm exact; every adapter/Adam tensor and all200 validation losses exact at27/54.'
    cfg['limitations']=[
        '27 assistant-reviewed real pairs, one seed and parent; not human gold or stable-superiority evidence.',
        'Chosen original translations can be wrong. Auxiliary NLL can preserve an error; it is a hypothesis, not a fidelity guarantee.',
        'Alpha1 and beta0.1 fixed before updates; mean NLL and summed-sequence DPO have different scales.',
        'The same pairs and negative tokens are used in both new arms. Cached SFT has a different objective and less negative-token compute.',
        'Dev200 repeatedly explored; old test300 is exposed regression. No regression selection and no challenge100 access.',
        'Local MLX adaptation inspired by DPO plus chosen NLL; not a reproduction of reasoning/RLHF papers or TRL training.'
    ]
    cfg['references']=[
        {'title':'Direct Preference Optimization','url':'https://arxiv.org/abs/2305.18290'},
        {'title':'TRL v0.28.0 DPO Trainer RPO loss','url':'https://huggingface.co/docs/trl/v0.28.0/en/dpo_trainer#rpo-loss','role':'chosen SFT plus DPO, coefficient1 motivates preregistered pilot; no TRL installation'},
        {'title':'Iterative Reasoning Preference Optimization','url':'https://arxiv.org/abs/2404.19733','role':'reasoning application, not game translation'},
        {'title':'Provably Mitigating Overoptimization in RLHF: Your SFT Loss is Implicitly an Adversarial Regularizer','url':'https://arxiv.org/abs/2405.16436','role':'regularization motivation only, not theorem verification here'}
    ]
    package=ROOT/oldspec['package']; verify(cfg['frozen_data'])
    pairs=read(package/'preference-pairs.json'); assert len(pairs)==27
    selected=read_jsonl(package/'canonical/train_sft.jsonl')
    canonical={r['segment_id']:r for r in read_jsonl(ROOT/'data/prepared/ek2-real-v0.1/canonical/train_grpo.jsonl')}
    for p,r in zip(pairs,selected):
        assert r==canonical[p['segment_id']]
        assert p['source']==r['source'] and p['project_target']==r['target']
        assert not p['target_rewrite'] and not r['synthetic']
    norm=lambda s:' '.join(unicodedata.normalize('NFKC',s).casefold().split())
    isolation=[]
    for split,path in [('dev200',package/'canonical/valid.jsonl'),('regression300',ROOT/'data/prepared/ek2-real-v0.1/canonical/test.jsonl')]:
        held=read_jsonl(path)
        for field,fun in [('id',lambda r:r['segment_id']),('group',lambda r:r['leakage_group_id']),('source',lambda r:norm(r['source']))]:
            assert not {fun(r) for r in selected}&{fun(r) for r in held},(split,field)
        isolation.append({'split':split,'rows':len(held),'id_group_normalized_source_overlap':0,'source':item(path)})
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
    from transformers import AutoTokenizer
    from sft_support import serialize_data
    tok=AutoTokenizer.from_pretrained(cfg['base_model'],local_files_only=True,trust_remote_code=False)
    serialized=serialize_data(package,tok,'train_sft')
    for p,r in zip(pairs,serialized):
        assert p['chosen_tokens']==r['tokens'] and p['prefix']==r['prefix']
        assert p['chosen_target_tokens']==r['target_tokens']
        assert p['chosen_tokens'][:p['prefix']]==p['rejected_tokens'][:p['prefix']]
        assert 248046 in p['chosen_tokens'][-2:] and 248046 in p['rejected_tokens'][-2:]
    assert sum(p['chosen_target_tokens'] for p in pairs)*2==3056
    assert sum(p['rejected_target_tokens'] for p in pairs)*2==3032
    QUEUE.mkdir(); save(PROTOCOL,cfg,exclusive=True)
    save(QUEUE/'plan.json',{'protocol':item(PROTOCOL),'order':['dpo_control','anchored'],'GPU_serial':True,
        'finite_queue_only':True,'automatic_monitoring':False,'new_translations':500,
        'phases':['exact control54 replay','anchored54 from same parent with freshAdam','independent training audit',
                  'dev200 generation/full scores','freeze dev gate','regression300 generation/full scores',
                  'independent output audit','semantic cases and curves','append Excel preserving all old notes']},exclusive=True)
    save(QUEUE/'case-review-plan.json',{'registered_utc':utc(),'before_new_quality_outputs':True,
        'selection':'All new syntax-review/large-repetition rows; top and bottom3 changed-output COMET differences vs DPO per split; revisit all prior33 illustrative rows (unchanged texts may be recorded as unchanged). No error-rate or human-gold claim.',
        'coverage':'Separate training-only deterministic sample and descriptive27 versus1003 coverage, never alter this frozen training set.',
        'human_review':'NOT_RUN'},exclusive=True)
    scripts=['retention_support_20260929.py','prepare_dpo_retention_20260929.py','run_dpo_retention_20260929.py',
        'retention_native_valid_20260929.py','decode_dpo_retention_20260929.py','analyze_dpo_retention_20260929.py',
        'verify_dpo_retention_20260929.py','run_dpo_retention_queue_20260929.py']
    for name in scripts:py_compile.compile(str(ROOT/'scripts'/name),doraise=True)
    files=[ROOT/'scripts'/n for n in scripts]+[PROTOCOL,QUEUE/'plan.json',QUEUE/'case-review-plan.json']
    files += [p for p in PREVIOUS_REPORT.iterdir() if p.is_file() and (p.name.endswith('.json') or p.name.endswith('.npz'))]
    prior=ROOT/cfg['cached_control_run']
    files += [prior/'run-manifest.json',prior/'inputs/reference-logps.json',prior/'logs/train_steps.jsonl']
    for step in [27,54]:
        files += [prior/f'outputs/valid_step_{step:04}.json']
        files += list((ROOT/'adapters'/prior.name/f'step-{step:04}').glob('*'))
    save(QUEUE/'freeze.json',{'utc':utc(),'inherited_freeze':item(PREVIOUS_QUEUE/'freeze.json'),
        'files':[item(p) for p in sorted(set(files)) if p.is_file()]},exclusive=True)
    check_frozen()
    save(QUEUE/'preflight.json',{'status':'PASS','scope':'CPU_ONLY_GPU_PROBES_NOT_RUN','utc':utc(),
        'same27_original_targets_and_negatives':True,'same_tokenization_EOS_order':True,
        'chosen_tokens':3056,'rejected_tokens':3032,'heldout_checks':isolation,
        'new_scripts_syntax':'PASS','frozen_sources_verified':True,'challenge_opened':False},exclusive=True)
    save(QUEUE/'state.json',{'stage':'PREPARED_GPU_PROBES_NOT_RUN','utc':utc()},exclusive=True)
    (QUEUE/'README_ZH.md').write_text('''# DPO＋原译保持项对照\n\n同一27对、同父模型G750、同54步、1e-6。alpha0先精确重放，alpha1加入原译平均交叉熵。权重事先固定，不扫参数。只有alpha1新增开发200＋已暴露回归300；纯DPO精确复现后复用旧分数。challenge未读。\n\n这是有限串行队列，不是定时检测。当前阶段见state.json及实际PID、日志；准备通过不等于训练通过。完整公式、探针、来源见configs/dpo_retention_20260929.json。\n''')
    print('CPU_PREFLIGHT_PASS_GPU_NOT_RUN',flush=True)

if __name__=='__main__':main()
