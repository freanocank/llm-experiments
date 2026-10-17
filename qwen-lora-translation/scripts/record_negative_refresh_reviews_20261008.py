"""Record the assistant's actual full-text reading; never human gold labels."""
from negative_refresh_support_v2_20261008 import *

case_notes = [
('unchanged_terms','刷新与原53DPO逐字相同，地名音译与项目表不同，未据此判错或算提升。'),
('creative_reference','五输出都保留石榴和无花果，参考概括植物；用途未核实，低分不能直接定错。'),
('unchanged_context','刷新与原DPO相同，将积压工作收窄为文件；文书上下文未核实。'),
('unchanged_terms','各输出相同，地名译法和参考次序差异保留。'),
('unchanged','各输出相同，魔法天赋和利用指令保留。'),
('lexical_score_sensitivity','刷新仍用出力，原G/SFT用尽职责；pull their weight两者均可，0.10分差不能独立定错。'),
('unchanged','刷新同原DPO，否定乐趣与迫于王国稳定均在；cripple译削弱的强度问题并非本次新修复。'),
('unchanged_context','至少有点收获译好事，依赖上下文；刷新没有改变。'),
('unchanged_terms','刷新回到原DPO译名，不能把SFT神盾卫的分差当已证实术语学习。'),
('minor_rephrase','仅把浅滩变为水域的连接方式变化；保留泥浆吸住靴子，参考湿漉漉不等义。'),
('unchanged_scope','刷新仍为你会有资金，原文the funds具体款项的指称弱化，未修复。'),
('partial_improvement_residual_omission','无需控制杆且在锻莫城市之外的双条件更清楚；但our coffers仍省略，不能称全文修复。'),
('unchanged_literal_flag','各模型省略physician.GetSheHe但医生主语明确；语义指代未丢，不等于动态字段完整通过。'),
('unchanged_literal_omission','小模型仍省war字段；DeepSeek省capital字段。都须保留真实缺项，不按分数当合格。'),
('unchanged_wrong_dynamic_role','刷新仍用yagrum.GetWomanMan替代finder.InsultNoun；DeepSeek保留调用但#!写成#！。'),
('unchanged_migration_ambiguity','刷新同原DPO从艾琳诺带领；SFT把from附在先知来源，DeepSeek明确离开，不能按SFT高分说关系无误。'),
('lexical_score_sensitivity','终结改结束，下降0.091但基础句意未明显改变；语气效果需实际情境。'),
('unchanged_role_omission','仍省faith|E，使被视为邪恶的对象从信仰压缩到角色；DeepSeek保留从属关系。'),
('new_role_reversal_despite_score_gain','源文是骇角氏族追随牛头人教，刷新却说教团追随氏族，角色反转；黑狼化人也未准确表达兽化。COMET上升不证明改善。'),
('new_incomplete_sentence','instead译成悬空的而不是？，句子不完整；DeepSeek改为…呢保留替代含义，原DPO额外为敌需上下文。'),
('unchanged','葬礼、受尊敬士兵遗骸和终于安息均保留；county译法需游戏语境。'),
('minor_rephrase_residual_entity','刷新仅增加而字；Cathay仍泛成卡吉特，出生月相决定形态表达保留，未修复类别名。'),
('unchanged','刷新保持两动态调用；DeepSeek省代词字段，中文可省主语但不能宣称字面结构完整。'),
('clearer_temporal_attachment','刷新明确生理特征与出生时双月形态相关；双足范围和较小同胞不变，措辞仍生硬。'),
('unchanged_lexical','保留原DPO手下，相对代理人更贴情境；不是本次新增收益。'),
('unchanged','宁愿耗时而不花钱的取舍准确，五输出相同。'),
('minor_rephrase','最有希望改最有潜力，人物筛选关系不变，不据微小分差判重大修复。'),
('unchanged','欠人情和helper动态字段保留。'),
('new_fluency_degradation','在幽灵海培育缺少自然的被修饰对象，较旧译不通顺；across海那边关系各小模型也不清，参考austere译残忍有疑点。'),
('unchanged_reference_issue','刷新仍保留pretend假装，与原译获得身份有差异；原文假装不能因原译缺失而当模型错误。'),
('unchanged_modal_error','will在强制效劳语境仍译愿意；DeepSeek必将保留强制情态，项目原译属创译另需语境。'),
('restored_agent','刷新恢复你这一施事；shock是电击或震惊需游戏双关语境，不能仅与原译一致定性。'),
('unchanged_number_omission','三轮数字3仍漏；DeepSeek保留，未因正常EOS判为完整。'),
('unchanged_literal_omission','刷新仍漏self_replication字段，普通中文自复制意义尚有；参考我将成为副本也有主客体疑点。'),
('stability_retained_residual_field','刷新与原DPO全文相同且没有SFT短循环，但开头仍把self_replication换成clone调用；不能说完全正确。原G超长失败和SFT四重重复原样保留。'),
('unchanged','浪费时间和逐客命令保留。'),
('lexical_score_sensitivity','首领改领袖，主体和外交往来不变；COMET差不作为独立实质改善证据。'),
('unchanged_modal_omission','刷新仍为不处理这些，should的应该语气缺失；SFT和DeepSeek保留。'),
('unchanged_threshold','30%数字和地形字段保留；没有30%的中文仍不如未达到30%清楚，但不是新增退化。'),
('unchanged_icon_omission','两技能图标仍省略；DeepSeek保留，技能词面相近不等于格式正确。'),
('unchanged_claim_omission','刷新仍省claim宣称及段末换行；DeepSeek正文保留统治权但泄露Module等提示头，错误均保留。'),
('unchanged_icon_omission','Arcana和Intrigue图标仍漏，DeepSeek保留；不得用指标掩盖。'),
('more_literal_not_major_fix','免费帮忙改免费做这件事，更接近源文但原句未明确多大实质错误；分差0.089不等于重大修复。'),
('lexical_score_sensitivity','狡诈勇气改诡计胆识，统一艾斯维尔事实不变；子民/之子涉及设定需核实。'),
]

diag_notes = [
('FIXED','ruler|E和c_shalgora格式保持正确，原入选格式错误仍已修复。','NONE_CONFIRMED'),
('FIXED','盈缺保留，两个孩子各对应一月更明确；从未如此接近被弱化为今晚更近，鬃毛术语仍待核实。','RESIDUAL_MAXIMALITY_AND_TERMINOLOGY'),
('OBSERVATION','恢复了GetAnimalType动态调用；新加一个HerHis且最佳击败目的压缩，不能称全文无误。','RESIDUAL_ADDED_CALL_AND_COMPRESSION'),
('OBSERVATION','合作提议、双方获益和冒犯可能均保留，只换连接措辞。','NONE_CONFIRMED'),
('OBSERVATION','与旧DPO相同；对手策略有效压成对手有效，未新增修复。','TACTIC_SUBJECT_COMPRESSED'),
('FIXED','无法承担测试费用、无昂贵材料不可制造条件均保留，几乎不可能改不可行；fellow Alteration master仍压为同僚。','RESIDUAL_MASTER_DETAIL_OMITTED'),
('OBSERVATION','除非合格继承者的条件保留；把普通Tributaries额外替成动态字段仍在。','ADDITIONAL_DYNAMIC_CALLS'),
('FIXED','此次恢复第二个动物调用与在该动物周围的范围条件，旧负例的明确范围遗漏已修复。','NONE_CONFIRMED'),
('OBSERVATION','与旧DPO相同，邪灵泛为邪恶的东西，长手指细节省略；动态主客体均保存。','SPIRIT_DETAIL_GENERALIZED'),
('FIXED','原入选GetSheHe主语调用保持修复；安息被剥夺仍错成安息之地无人问津，不是全文正确。','DENIED_REST_AS_NEGLECTED_RESTING_PLACE'),
('OBSERVATION','两个独立政治实体和历史统一关系保留，主要措辞变化；两个半壁河山较生硬。','FLUENCY_ONLY'),
('OBSERVATION','与旧DPO相同；最后考虑各路径后果压成考虑每一步，细节仍弱化。','CONSEQUENCES_COMPRESSED'),
('FIXED','study仍译书房，原选错误修复保持；墨水问句泛为弄脏、Regards省略，全文仍有压缩。','RESIDUAL_DETAIL_OMITTED'),
('OBSERVATION','四次龙名调用、参战到厌倦以及主人身份均保留，仅时间措辞变化。','NONE_CONFIRMED'),
('FIXED','stores仍正确译储藏室而非商店；躺在补给旁是新增姿态，羽毛比喻生硬仍在。','RESIDUAL_ADDED_POSE'),
('OBSERVATION','许可骑乘、感激与全部动态调用保留，较旧译仅措辞调整。','NONE_CONFIRMED'),
('OBSERVATION','拒绝与感谢保留，仅叹号变化；yours faithfully译忠实朋友增加关系，旧问题未修复。','ADDED_FRIEND_RELATION'),
('OBSERVATION','与旧DPO相同，宴会结束/不再陪伴人物和牛的反转语气保留。','NONE_CONFIRMED'),
('OBSERVATION','与旧DPO相同，选举人列表和双票权完整。','NONE_CONFIRMED'),
('OBSERVATION','与旧DPO相同，仍活着/毒性不足/轻微疹子和尾换行完整。','NONE_CONFIRMED'),
('OBSERVATION','改浮出水面更直接，巨兽吞船/绝望事件完整，术语译名不单独判错。','NONE_CONFIRMED'),
('PERSISTS','刷新后仍为他对教义的不同解读，解释者和教义所有者继续混淆；尾段every action有恢复，目标错误未修复。','INTERPRETER_OWNERSHIP_ERROR'),
('OBSERVATION','活人廷臣和不死仆从对比、四否定与结尾顿悟保留，只有代词微变。','NONE_CONFIRMED'),
('OBSERVATION','与旧DPO相同，圣物权杖和决定奉献关系保留；原译匍匐与源knees有差别，未据词面评分。','NONE_CONFIRMED'),
('OBSERVATION','歌词意象和顺序在，曲子改诗歌；角落俱乐部生硬及诗性不足仍需项目语境判断。','RESIDUAL_TERMINOLOGY_STYLE'),
('PERSISTS','仍译为授予那些愿意为家园和武装服务的人，授予住房武器给侍奉者的论元结构未修复。','GIFT_RECIPIENT_ARGUMENT_ERROR'),
('OBSERVATION','与旧DPO相同，神赐发束和朝圣奖励关系在；未给性别时新增他，需要游戏上下文确认。','GENDER_CONTEXT_REQUIRED'),
('OBSERVATION','与旧DPO相同，鹰身女妖袭击和地点调用保留。','NONE_CONFIRMED'),
('OBSERVATION','与旧DPO相同，分裂状态和必须统一条件完整。','NONE_CONFIRMED'),
('OBSERVATION','与旧DPO相同，奖励抗亡灵者/剥夺叛逆者意志并永远服役关系保留。','NONE_CONFIRMED'),
]

def main():
    cases=read(REPORT/'selected-cases.json')['rows'];assert len(cases)==len(case_notes)==44
    save(REPORT/'case-review.json',{'status':'ALL44_FULL_SOURCE_REFERENCE_AND_FIVE_OUTPUTS_ACTUALLY_READ_NOT_HUMAN_GOLD','utc':utc(),'source_sha256':sha(REPORT/'selected-cases.json'),'human_gold':False,'population_error_rate':None,'rows':[{'index':i,'segment_id':r['segment_id'],'split':r['split'],'selection_reason':r['selection_reason'],'observation_type':n[0],'observation_zh':n[1],'full_source_reference_and_five_outputs_actually_read':True,'human_gold':False} for i,(r,n) in enumerate(zip(cases,case_notes),1)],'limits_zh':'固定旧40+新极端及全部结构候选，非随机总体错误率。新增追随关系反转虽COMET升也记录为退化。'},exclusive=True)
    out=ROOT/'reports/negative-refresh-greedy-diagnostic-20261008';raw=read_jsonl(out/'generated-candidates.jsonl');assert len(raw)==len(diag_notes)==30
    selected=set(read(out/'plan.json')['selected_into_new9']);reviews=[]
    for i,(r,n) in enumerate(zip(raw,diag_notes),1):
        assert (r['segment_id'] in selected)==(n[0] in ['FIXED','PERSISTS'])
        reviews.append({'output_index':i,'segment_id':r['segment_id'],'decision':{'FIXED':'ORIGINAL_SELECTED_ERROR_FIXED','PERSISTS':'ORIGINAL_SELECTED_ERROR_STILL_PRESENT','OBSERVATION':'FULLTEXT_OBSERVATION'}[n[0]],'reason_zh':n[1],'remaining_error_or_uncertainty':n[2],'full_source_reference_and_output_actually_read':True,'human_gold':False})
    fixed=[x['segment_id'] for x in reviews if x['decision']=='ORIGINAL_SELECTED_ERROR_FIXED'];persistent=[x['segment_id'] for x in reviews if x['decision']=='ORIGINAL_SELECTED_ERROR_STILL_PRESENT'];assert (len(fixed),len(persistent))==(7,2)
    save(out/'semantic-review.json',{'status':'ALL30_FULL_SOURCE_REFERENCE_AND_OUTPUTS_ACTUALLY_READ_NOT_HUMAN_GOLD','utc':utc(),'raw_output_sha256':sha(out/'generated-candidates.jsonl'),'posthoc_training_side_not_independent':True,'human_gold':False,'original_selected_specific_error_fixed':7,'original_selected_specific_error_persists':2,'fixed_ids':fixed,'persistent_ids':persistent,'selected_only9_not_full_corpus_error_rate':True,'selected_specific_fix_not_fulltext_error_free':True,'rows':reviews,'conclusion_zh':'同9已见错误7个具体修复2个仍在，原DPO6/3。实际刷新2负例只有动物范围新修复，教义解释者仍错。30条均实际全读，不是独立准确率。'},exclusive=True)
    print('44 cases and30 diagnostic readings recorded;7 specific fixes2 persist;not human gold')

if __name__=='__main__':main()
