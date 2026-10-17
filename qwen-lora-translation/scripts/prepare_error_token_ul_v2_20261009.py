"""CPU preregistration only: unchanged61 pairs, four explicit erroneous token regions."""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import hashlib, json, os

ROOT=Path(__file__).resolve().parents[1]
Q=ROOT/'reports/error-token-ul-v2-queue-20261009'
P=ROOT/'configs/error_token_ul_v2_20261009.json'
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
item=lambda p:{'path':str(Path(p)),'sha256':sha(p)}
def save(p,x):
    with Path(p).open('x') as f:f.write(json.dumps(x,ensure_ascii=False,indent=2)+'\n')

def main():
    assert not P.exists() and not (Q/'plan.json').exists(),'Already registered; do not overwrite'
    Q.mkdir(exist_ok=True)
    parent=ROOT/'configs/error_span_anchor_20261009.json';a=read(parent)
    pairpath=Path(a['source_pairs']['path']);assert sha(pairpath)==a['source_pairs']['sha256']
    pairs=read(pairpath);byid={p['segment_id']:p for p in pairs};assert len(byid)==61
    mappingpath=ROOT/'reports/error-span-diagnostic-20261009/token-mapping.json'
    old={r['segment_id']:r for r in read(mappingpath)['rows'] if r['arm']=='rejected'}
    cores={
      'EK2-03729e49d96060c364d8':('人类','mortal soldiers','凡人不限定人类；只抑制真实负例此处的人类token，保留边界连带的字。'),
      'EK2-964d0ce2e934a622d2fc':('已经到来',"[ROOT.Char.Custom('WorldDeadline')]",'动态字段返回完整句；额外追加已然谓语无原文依据，不惩罚占位符自身。'),
      'EK2-5428d2afd1ece137c39f':('侍女',"[romance_target.Custom('FemaleMale')] servant",'动态性别不能固定成女性；不惩罚动态字段、仆从概念或EOS。'),
      'EK2-25559f333d531b5ce20d':('没来得及','not even been allowed to land','未获许可不等于没有时间；不惩罚正确的靠岸对象。')
    }
    exclusion={
      'EK2-595784b9dbe8d4782911':'求见方向属于句式和论元问题，首次分歧词可接正确句子，不把它单独标成禁词。',
      'EK2-c78d955f9360afd91369':'旧负例的印章掩盖关系错误涉及整句，印章本身正确，不用宽片段误罚正确对象。',
      'EK2-7098e971ce9cf6114767':'漏译没有对应错误token，邻近熊扮演者描述本身正确，不加局部抑制。',
      'EK2-e321fbb887614e9c288c':'神名遗漏和称号替换混在一起，本小试不把含正确称号语素的整个片段当禁词。'
    }
    rows=[]
    for p in pairs:
        sid=p['segment_id'];row={'segment_id':sid,'mask':[],'original_source':p['source'],
          'original_project_target':p['project_target'],'original_rejected':p['rejected_candidate'],
          'independent_human_gold':False,'rewritten_text':False}
        if sid in cores:
            core,cue,reason=cores[sid];m=old[sid]
            assert p['rejected_tokens']==m['tokens'] and p['prefix']==m['prefix']
            assert cue in p['source'] and p['rejected_candidate'].count(core)==1
            completion=m['completion_text'];assert completion==p['rejected_candidate'].strip()+'<|im_end|>\n'
            offset=len(m['full_text'])-len(completion);start=offset+completion.index(core);end=start+len(core)
            indices=[i for i,(lo,hi) in enumerate(m['completion_offsets']) if lo<end and hi>start]
            assert indices and max(indices)<p['rejected_target_tokens']-2
            lo=min(m['completion_offsets'][i][0] for i in indices);hi=max(m['completion_offsets'][i][1] for i in indices)
            overlap=m['full_text'][lo:hi];assert core in overlap and '[' not in overlap and ']' not in overlap
            row.update(mask=indices,core_text=core,actual_overlapping_text=overlap,source_cue=cue,reason=reason,
                       whole_sequence_token_positions=[p['prefix']+i for i in indices],
                       target_token_ids=[p['rejected_tokens'][p['prefix']+i] for i in indices],
                       full_char_start=start,full_char_end=end)
        else:row['reason']=exclusion.get(sid,'原53不加局部项，继续完整DPO。')
        rows.append(row)
    masks={r['segment_id']:r['mask'] for r in rows}
    orderpath=Path(a['training_order']['path']);assert sha(orderpath)==a['training_order']['sha256'];order=read(orderpath)
    assert order['ids']==[p['segment_id'] for p in (pairs*2)[:88]]
    seq=[byid[sid] for sid in order['ids']];freq=Counter(order['ids'])
    budget={'pairs':61,'steps':44,'exposures':88,'chosen':sum(p['chosen_target_tokens'] for p in seq),
      'rejected':sum(p['rejected_target_tokens'] for p in seq),'unique_local_items':len(cores),
      'unique_local_tokens':sum(len(m) for m in masks.values()),
      'local_item_exposures':sum(bool(masks[p['segment_id']]) for p in seq),
      'local_token_exposures':sum(len(masks[p['segment_id']]) for p in seq),
      'extra_serialized_tokens':sum(len(p['rejected_tokens']) for p in seq if masks[p['segment_id']]),
      'extra_actual_model_input_tokens':sum(len(p['rejected_tokens'])-1 for p in seq if masks[p['segment_id']]),
      'masked_item_exposure_counts':{sid:freq[sid] for sid in cores}}
    assert budget['chosen']==7961 and budget['rejected']==7788
    save(Q/'focus-mask.json',{'status':'PREREGISTERED_ORIGINAL_REJECTED_CORE_MASKS','completion_index_zero_based':True,
         'mapping_source':item(mappingpath),'rows':rows,'budget':budget,'all8_selection_rationale':exclusion})
    cfg={k:a[k] for k in ['initializer','initializer_sha256','base_model','rank','layers','scale','learning_rate',
        'DPO_beta','numerical_policy','optimizer','seed','steps','diagnostic_step','selected_endpoint','selection',
        'package','training_order','source_pairs']}
    refpath=ROOT/'runs/2026-10-08_deployment_round2_dpo_v2_01/inputs/reference-logps.json'
    ref=read(refpath);assert len(ref['rows'])==61 and read(ref['pairs']['path'])==pairs and ref['parent']['sha256']==a['initializer_sha256']
    cfg.update(reference_cache_source=str(refpath.relative_to(ROOT)),reference_cache_sha256=sha(refpath),created_utc=datetime.now(timezone.utc).isoformat(),status='PREREGISTERED_MASKS_PREPARED_GPU_NOT_RUN',
       hypothesis='Lower conditional probability of four explicit wrong token regions under their original deployed-negative histories. Reference-prefix CE and repeated exposure did not improve overall quality; current replay only establishes literal path gaps, not a proven cause.',
       primary_control={'protocol':item(ROOT/'configs/deployment_round2_v2_20261008.json'),'report':'reports/deployment-round2-v2-20261008','run':'runs/2026-10-08_deployment_round2_dpo_v2_01'},
       auxiliary_objective='L_DPO + 0.1 * mean_t[-log(1-p_theta(rejected_t | original_source_prompt, original_rejected_<t))] at fixed four-item masks; all other pairs use original DPO.',
       local_alpha=0.1,alpha_sweep=False,
       actual_comparison='Primary control is ordinary61; same complete pairs and88 order, freshG750,44 updates. The added objective includes a fixed four-region mask policy. Not an isolated comparison against old eight-region chosen CE, not equal compute.',
       no_diagnostic_prefix_project_training=True,negative_replacement=False,new_synthetic_reference=False,
       focus_masks=item(Q/'focus-mask.json'),budget=budget,effective_batch_size=2,micro_batch_size=1,
       accumulation='Differentiate full DPO and full-negative-context local UL separately. Add raw component gradients, average two examples, then one global clip1.',
       stable_value='logsumexp(all_vocab_logits)-logsumexp(vocab_logits_except_actual_wrong_token) at selected positions. Do not clamp probabilities/logits, truncate contexts or manufacture scores.',
       independent_formula='-log(-expm1(logp_bad)); also softplus(z_bad-logsumexp(z_other)). All finite and fixed absolute/relative gradient1e-5,loss1e-4.',
       gradient_identity='grad UL = -p_bad/(1-p_bad) * grad CE per selected token; detach coefficient, use stable exp(z_bad-logsumexp(other)). Mean over selected tokens.',
       technical_gate=['Complete200 initial native loss reproduces frozenG750.','OriginalDPO same differentiable reference/log2 and short/long probes.','alpha0 no-mask/short/long/two-example combined gradient equals original; zero mask does not execute an extra forward.','All4 UL values agree with independent formula, all496 adapter gradients agree with weighted-CE identity, finite and correct negative logit derivative.','Two raw example gradient averages agree before clip.','Save/reload/resetG750+freshAdam/first step all496 LoRA and Adam exact replay.'],
       failed_gate_policy='Preserve complete inputs/logits/checkpoints/errors; stop updates; repair a separately versioned implementation without relaxing tolerance.',
       inference='Original frozen source/module/key prompt, native TF32=1 greedy max512; no glossary or extra context.',
       evaluation='Fixed44 endpoint,22 diagnostics only. Full200 COMET/BLEU/chrF then frozen dev gate; full exposed300 afterward. Reuse all earlier outputs andDeepSeek10 API caches. Full57 previous cases plus all new extremes and structural suspects; same27 training greedy with old caches, never independent accuracy.',
       semantic_risks=['Lowering one wrong phrase may simply select another error or omission.','Whole native tokens may carry adjacent harmless characters; record boundary and check regression.','Four masked cases chosen for source-grounded local contradiction, not scalar rank or probability; not comprehensive semantic coverage.','Teacher-forced training FP32 graph differs from native generation; report both, do not claim exact training/inference logits.'],
       run='runs/2026-10-09_error_token_ul_dpo_v2_01',generation_run='runs/2026-10-09_error_token_ul_generation_v2_01',
       report='reports/error-token-ul-v2-20261009',result_key='error_token_ul61_dpo',
       literature={'title':'Neural Text Generation with Unlikelihood Training','url':'https://arxiv.org/abs/1908.04319','read_utc':datetime.now(timezone.utc).isoformat(),'basis':'equations3and7,negative-candidate objective','adaptation':'Our DPO plus manually source-checked semantic-error masks is not their repetition-focused experiment or an EAMT reward reproduction.'},
       evidence=[item(ROOT/'reports/greedy-prefix-branch-diagnostic-20261009'/f) for f in ['summary.json','independent-audit.json','semantic-review.json']],
       frozen_data=read(ROOT/'configs/deployment_round2_v2_20261008.json')['frozen_data'],
       limits='Real authorized text only. Preserve original complete dictionaries/tokens/prompts/references. No downloads/API expense. Challenge bodies sealed. Dev/regression exposed, no independent superiority claim.')
    save(P,cfg);save(Q/'plan.json',{'protocol':item(P),'status':cfg['status'],'budget':budget,'next':'Independent full61 CPU token/source/mask check, then compatible runner and numerical probes; no GPU started.'})
    save(Q/'state.json',{'status':cfg['status'],'utc':cfg['created_utc'],'pid':None,'GPU_probes':0,'formal_updates':0,'quality_outputs':0})
    print(json.dumps({'status':cfg['status'],'budget':budget,'masks':[{k:r[k] for k in ['segment_id','core_text','actual_overlapping_text','mask']} for r in rows if r['mask']]},ensure_ascii=False))

if __name__=='__main__':main()
