"""Archive full, actually read 27x4 outputs without inventing quality scores."""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import json, hashlib, re

ROOT = Path(__file__).resolve().parents[1]
Q = ROOT / 'reports/precision-free-generation-20261009'
def read(p): return json.loads(Path(p).read_text())
def item(p): return {'path': str(p.resolve()), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p, x):
    with p.open('x') as f:
        json.dump(x, f, ensure_ascii=False, indent=2); f.write('\n')

notes = [
 '四条件均把宗教flock直译羊群；改信困难及动态字段保留。其余是其中一位/有一个、里/中和更加的措辞变化，未解决羊群含义。',
 '四条件仍把向我求见写成邀请我参加会见，目标未修复。原生关TF32还省弱了名列前茅表述；心爱的/可爱的不是核心修复依据。',
 '原生关TF32新添浑身沾满泥巴，原文只说手/爪沾泥。FP32改接续但主体后仍有代词衔接问题；不是整体准确性改善。',
 '替代设置恢复在该地的科洛维亚入侵语序；仍将Blacksap作黑桤木，且High Elven缩为精灵。保留改善及缺失，不只凭项目术语相似作结论。',
 '三个替代设置都漏掉who gets stopped by the Bear，只留下各自扮演者。原生对照原有狼被熊阻止；这是保持控制退化，不是风格差异。',
 '各条件偷情、触摸及假设曝光关系保留；FP32只是多么大/多大的措辞变化。',
 '不愿食用、违背神意和死后去向均保留；原生关TF32将难道换是不是，未见明确新语义修复。',
 '失败、尴尬痛苦和目标不在场均保留；安慰/慰藉变化不作质量胜负。',
 '四条件全文相同。追近者、被威胁者和刀的归属保留，带着怒火在眼中仍生硬。',
 '四条件全文相同，FemaleMale动态性别与仆人控制保持；伸向仍弱于滑入并牵住，保持控制不等于全文完美。',
 '四条件全文相同，贸易双方和说服目标保留；his/him动态角色被额外写成他、兽皮作皮革等已有问题保留。',
 '四条件全文相同；去世者、后继安排及我死后领导关系保留。',
 '三个替代设置仍虚增已经到来，并新把留给祭司改成留给自己、删AltPriestTermPlural字段。FP32还简去轮回来去信息。目标未修复且有新退化。',
 '各条件人物生平主线相近；原生关TF32只改了了/随后等，FP32与原生对照全文相同。译名差异不能独自构成质量胜负。',
 '原生关TF32把封存恢复为印章和智慧作为解决工具：宽按预登记印章工具目标计1处局部新修复；但解决的宾语仍省略，首段土地和做记录关系也弱化。FP32仍把seal当封存，另添发现封存的东西。不能称整条译文正确；即便计1也未达到至少2门槛。',
 '四条件仍把mortal缩为人类。FP32另把我是主人换导师，削弱支配关系；提高浮点精度没有修复范围错误。',
 '四条件仍把未获准靠岸写成没来得及。替代设置把已有残兵进一步写成残兵败将，不知如何也弱化实际勉强维持；Soulrest译法变化不构成目标修复，首句这里没有水仍错。',
 '原生关TF32全文不变；FP32将不断变化/一团团旋转等换措辞。迷失与谨慎条件保留，未见明确新重大差异。',
 '四条件全文相同，莫拉格神名旧控制保持；大多数信徒的路被牺牲仍是既有关系错误，不能把神名保持当整条正确。',
 'FP32只改漫步穿过/漫步在；各条件幼崽原料和交易存在，神秘及专业保管等细节省略、滑液皂译名和末句代价含义仍待项目语境判断。',
 '原生关TF32只多逗号；红牛形态、保护与攻击窃贼保留，音译差异本身不计实质修复。',
 '四条件全文相同；地理和只有傻瓜或专家条件保留，完全怒火是生硬直译。',
 'FP32把亚历山大帝国改成与Alessian对应的阿莱西亚帝国，且恢复全部力量；是五目标之外的有利具体例，但不能补入预登记目标凑门槛。my guidance仍缩为在我帮助下。',
 '首次统一、抉择与扩张关系保留；第一次位置及主动被动措辞差异，未见实质新修复。',
 '四条件全文相同；领地、领主制度和求助对象字段保留。',
 '四条件全文相同；脱离统治、洗刷臣服耻辱和不与同胞为敌均保留。',
 '原生关TF32/FP32主要删人和物品换东西；放弃农业与取物方式保留，masters的熟练含义各条件都弱，不能只看字面更接近参考。',
]
rows = read(Q/'comparison.json')['rows']; plan=read(Q/'plan.json')
audit=read(Q/'independent-token-audit.json')
assert len(rows)==len(notes)==27 and audit['status']=='PASS_FULL_TOKENS_SEMANTIC_REVIEW_PENDING'
keys=[c['key'] for c in plan['conditions']]; baseline=plan['cached_condition_key']
target_indices={2,13,15,16,17};control_indices={5,10,19}
review_rows=[]
for index,(r,n) in enumerate(zip(rows,notes),1):
    per={}
    for k in keys:
        if index in target_indices:
            status='target_fixed_with_residual_defects' if index==15 and k=='native_tf32_0' else 'target_still_wrong'
        elif index in control_indices:
            status='control_regressed' if index==5 and k!=baseline else 'control_preserved'
        else: status='other_fulltext_reviewed'
        per[k]=status
    review_rows.append({'index':index,'segment_id':r['segment_id'],'scope':'five_target' if index in target_indices else 'three_control' if index in control_indices else 'other',
                        'conditions':per,'assistant_review':n,'source_reference_all4_fulltexts_actually_read':True,'human_gold':False})
review={'status':'ALL27_SOURCE_REFERENCE_AND108_FULL_OUTPUTS_ACTUALLY_READ','utc':datetime.now(timezone.utc).isoformat(),
 'rows':review_rows,'human_gold':False,'narrow_repair_counting':'Native TF32=0印章工具按1计；保留宾语省略等残留问题，不称全文正确。五目标之外Alessian改善不补入门槛。',
 'source':item(Q/'comparison.json'),'read_batches':[item(Q/'fulltext-review-batches'/f'{i:02}.txt') for i in range(1,10)]}
save(Q/'semantic-review.json',review)
condition_summary=[];summary=[];flat=[];cases=[]
for k in keys:
    outputs=[r['outputs'][k] for r in rows]
    changed=sum(r['outputs'][k]['raw_text']!=r['outputs'][baseline]['raw_text'] for r in rows)
    fixed=sum(x['conditions'][k]=='target_fixed_with_residual_defects' for x in review_rows)
    kept=sum(x['conditions'][k]=='control_preserved' for x in review_rows)
    regressed=sum(x['conditions'][k]=='control_regressed' for x in review_rows)
    missing=[]
    for r in rows:
        src=Counter(re.findall(r'\[[^\[\]]+\]',r['source']));mt=Counter(re.findall(r'\[[^\[\]]+\]',r['outputs'][k]['raw_text']))
        if src-mt:missing.append({'segment_id':r['segment_id'],'missing_occurrences':dict(src-mt)})
    c={'key':k,'outputs':27,'changed_fulltexts_vs_cached':changed,'eos':sum(o['stop_reason']=='eos' for o in outputs),
       'caps':sum(o['stop_reason']!='eos' for o in outputs),'empty':sum(not o['raw_text'] for o in outputs),
       'new_target_repairs_of5':fixed,'controls_preserved_of3':kept,'controls_regressed_of3':regressed,
       'rows_with_missing_dynamic_fields':len(missing),'missing_dynamic_fields':missing,
       'screen_pass':False,'peak_GiB':None if k==baseline else read(Q/k/'complete.json')['peak_metal_GiB']}
    condition_summary.append(c)
    summary.append([k,27,changed,c['eos'],c['caps'],c['empty'],fixed,kept,regressed,len(missing),c['peak_GiB'],'缓存对照' if k==baseline else '不扩大评测'])
for r,v in zip(rows,review_rows):
    cases.append([r['segment_id'],r['source'],r['reference'],*[r['outputs'][k]['raw_text'] for k in keys],v['assistant_review'],v['scope'],None,None])
    for k in keys:
        o=r['outputs'][k]
        flat.append([r['segment_id'],k,o['raw_text'],o['output_tokens'],o['stop_reason'],o['stop_token_id'],json.dumps(o['generated_token_ids']),o['seconds'],v['conditions'][k],v['assistant_review'],None,None])
fp32_same=sum(r['outputs']['fp32_tf32_0']['generated_token_ids']==r['outputs']['fp32_tf32_1']['generated_token_ids'] and r['outputs']['fp32_tf32_0']['stop_token_id']==r['outputs']['fp32_tf32_1']['stop_token_id'] for r in rows)
assert fp32_same==27
decision={'status':'NO_CONDITION_PASSES_PREREGISTERED_SCREEN','utc':datetime.now(timezone.utc).isoformat(),
 'conditions':condition_summary,'fp32_flags_identical_full_token_outputs':fp32_same,
 'all108_eos_no_caps_empty':all(x['eos']==27 and x['caps']==x['empty']==0 for x in condition_summary),
 'semantic_repetition_review':'All108 read; no large dynamic or sentence looping observed. Ordinary local phrasing repetition retained.',
 'reason':'三个替代设置均丢失狼被熊阻止控制并删祭司动态字段；仅native TF32=0恢复1个印章工具目标，少于预设2。FP32两条件27输出逐token完全相同。',
 'next_action':'不开展此精度方向开发200扩评、不改变历史生成设置、不因单条改善续训；下一步需独立登记基于当前差距的方向。',
 'optimizer_updates':0,'COMET_calls':0,'API_calls':0,'independent_quality_confirmation':False,
 'sources':[item(Q/'plan.json'),item(Q/'comparison.json'),item(Q/'independent-token-audit.json'),item(Q/'semantic-review.json')]}
save(Q/'decision-after-review.json',decision)
sources=[Q/'plan.json',Q/'inputs.json',Q/'comparison.json',Q/'independent-token-audit.json',Q/'semantic-review.json',Q/'decision-after-review.json',Q/'execution-freeze.json']
sources += [Q/k/'generated-candidates.jsonl' for k in plan['new_condition_keys']]+[Q/k/'complete.json' for k in plan['new_condition_keys']]
sources += [Path(plan['baseline_cache'])]
payload={'summary_headers':['条件','全文数','改变全文数/27','EOS数','截止数','空译数','新修复目标/5','保持控制/3','退化控制/3','缺字段条目数','新运行峰值GiB','决定'],
 'summary':summary,'case_headers':['词条ID','英文原文','项目原译','原生TF32=1（旧缓存）','原生TF32=0','FP32 TF32=0','FP32 TF32=1','助手全文复核（非金标）','预登记类别','人工判断','人工备注'],'cases':cases,
 'output_headers':['词条ID','条件','完整译文','回答token数','停止原因','停止tokenID','全部原始token IDs','生成秒（不作速度结论）','目标/控制判断','助手全文复核（非金标）','人工判断','人工备注'],'outputs':flat,
 'notes':['同一冻结未晋级末点；原生TF32=1复用27条缓存，三个设置新生成81条。零训练更新、零COMET/BLEU与API。',
 '全部108条EOS、无截止空译；原始tokens/prompt/模型及来源哈希独立核查通过，全文均实际阅读。',
 '三个替代设置均漏狼被熊阻止，并将留给祭司改留给自己、遗漏动态字段；不是单纯措辞变化。',
 '原生关TF32的印章工具按一处新修复计，仍有宾语省略等残留；没有两个目标修复且控制退化，不扩大开发评测。',
 'FP32两种TF32标志下27条全文与原始tokens完全相同；这只适用于本轮固定输入和模型。',
 'Alessian/全部力量恢复是五目标之外的有利例，完整保留，但不临时加入筛选分母或弥补控制损坏。',
 '全部为训练侧诊断，助手判断非人工金标；改变文本数不是质量提升数，字段统计是核对线索。',
 '原生缓存峰值留空：本轮未重新加载该对照，不以强制回放任务的峰值冒充完整生成峰值。'],
 'sources':[item(p) for p in sources],'new_manual_cells':270}
save(Q/'archive-data.json',payload)
print(json.dumps({'status':decision['status'],'summary':summary,'cases':len(cases),'outputs':len(flat),'manual':270},ensure_ascii=False))
