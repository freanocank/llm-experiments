"""Record the root assistant's actually completed full-text reading, not human gold."""
from deployment_priority_support_20261009 import *

CASE_NOTES = '''两版相同。湾至内海的词序依原文，参考顺序不同；专名相似程度不单独判错。
两版相同。原文石榴及无花果完整保留，参考泛化为植物；COMET低不等于具体果实误译。
两版相同。积压工作缩成文件可能过窄，需界面上下文，非本轮变化。
两版相同。专名及海岸至内海顺序保持。
两版相同。魔法天赋及利用它的指令保留。
两版相同。封臣应出力的意思保留。
不喜欢这样做改成对此毫无兴趣，把不以此为乐弱化成无兴趣；不属于明确提升。
两版相同。something被具体化为好事，需上下文，不作新增错译。
神圣卫队变神盾卫，盾未在源文明确出现。专名/组织名称需项目核定，不以大分差代替判断。
恶毒的淤泥改为泥泞不堪，消除了危险地面被道德化的措辞问题；吸住靴子的过程保留。
两版相同。拨款承诺保持，语句可更自然。
发明变最伟大的东西更泛，国库coffers的限定仍漏；小分数上涨不代表关键漏译修复。
新译保留医生代词调用；旧译已经以医生为明确主语。新译对喝光、长久凝视和这件事的表达更简略，不能只按字段判全面改善。
两版相同。[war|E]链接仍被字面宣战替代，自动规则可标出实际字符串缺失。
两版都用yagrum性别调用替换finder的InsultNoun，变量根错误未修；同类/位面的词语变化不修该问题。
新译恢复最年长最高级；氏族跟随领袖和领袖带领氏族语义相容，属于有限细节改善。
结束改终结，COMET升约0.091，核心意思基本相同，不作重大纠错证据。
两版相同。faith字段仍漏，邪恶的限定从信仰滑向人物。
两版相同。氏族信奉教派被写成教团追随氏族，关系反转仍在；lycanthrope译黑化也未修。
新译以而不是？收尾，instead的转折没有完整落点，明显不自然；旧译补为敌也需上下文确认。
干涸/干裂及轰鸣/隆隆作响调整，吸水不及和水流形成保留；分差不单独指向实质错误。
两版相同。控制泪沼、整合入黑沼泽保留。
新译删faith和unless后的state_faith，例外条件主体不再明确；COMET微升也要保留退化。
两版相同。葬礼及受敬仰士兵遗骸得安息的信息保留。
两版均把Cathay具体形态泛化为卡吉特，词源关系不清；新译根据月相而改变形态还可能模糊出生后确定形态的时点。
两版相同。任意洞数和动态代词保留。
新译补回敌方前线和较小同胞两个限定，虽COMET降低仍是有原文依据的局部补全；双足范围及被束缚措辞仍可改进。
两版相同。派手下寻找奶酪巨人保留。
两版相同。宁花时间不花钱的取舍保留。
或许现在是时候变也许是时候，召集一些他们仍不自然；没有新的明确角色变化。
两版相同。欠人情及对象调用保留。
两版相同。在幽灵海被培育仍生硬，across的彼岸关系不清；参考austere译残忍本身不能当唯一真值。
会改将，COMET升约0.081，假装含义与trait调用都未变；不是重大语义修复。
两版相同。必将服役被译愿意效劳，强制/必然弱化为意愿，问题仍在。
两版相同。shock双关需法术界面上下文，参考电击不自动证明震惊不可行。
两版相同。比赛轮数3仍被漏掉。
改外行人的话更自然，但self_replication链接仍漏，不称结构修复。
两版均把self_replication调用换成clone并重复clone；简化句法没有修调用。
两版相同。白费时间及赶人命令保留。
两版相同。首领与残部外交往来保留。
两版相同。shouldn't的职责/应该预期仍弱化成实际是否处理。
两版相同。没有30%的阈值表述仍易歧义，不是本轮变化。
两版相同。奥法/外交技能图标均漏，保留失败全文。
仅命运似乎的词序变化，claim权利宣称及尾部段落标记仍未补足。
两版相同。奥法/谋略技能图标均漏。
免费帮忙改免费做这件事，消去不必要的帮忙限定，更贴原文但不是角色修复；参考完全匹配带来大分升。
两版相同。班达尔子民统一艾斯维尔的叙述保持。
两版相同。请专家来已保留send for召来的意思。
两版相同。宫廷宏大使人物显得渺小的关系保持。
只增加领地内，跪在自身所有格面前与希望自身调用饶自身的错误仍在；我饶命的主体未恢复。
奥克变兽人、众所周知变所有人可见，专名与可见性更清楚；无尽与不屈的力量含义仍有差别。
旧译魄灵教变原文Peryite未本地化，不能只凭COMET下跌认定比错误神名更差；项目术语仍未遵循。
噬脑虫变蠕虫，都没有准确采用项目sload名称；不能把相似度或词形改变当实质修复。'''.splitlines()

DIAG_NOTES = '''flock羊群可作宗教比喻，不仅凭字面判错；基本角色与改信/团结关系未变。
求见方向仍未可靠修复。邀请我参加改请求我觐见，仍可能把我写成觐见者，不能按出现请求就算正确。
全文相同；习俗、投泥原因和泥手线索保留。
家族树隐喻仍直译，高精灵限定仍弱化；新增也/还没有解决这些问题。
全文相同，狼被熊阻止的具体修复保持。
亲密行为与公开丑闻条件保持，亲吻省嘴唇不单独算重大漏译。
是不是变难道，违背神意和死后惩罚关系保持。
唯一的慰藉变唯一的安慰；失败、痛苦与未在场关系保持。
全文相同；语序僵硬但攻击者、被救者和冲上前者未变。
全文相同，FemaleMale后的仆人保持，不再硬编码侍女；握手表达略弱仍在。
最好的替代质量最好的，质量隐含于皮革；交易双方保留。
删且，不改变继承人已死与另选继任者时序。
局部改善：已经到来变会到来，去除了过去时断言，但WorldDeadline本就是完整未来句，追加会到来仍有拼接问题；把宗教职位改留给自己并漏AltPriestTermPlural仍错，不算完整修复。
转折和重生句更清楚，原名词序仍生硬；姓名不同不独立判错。
全文相同；印章与智慧应是解决障碍的工具，仍误作雇主封存的东西可由智慧解决。
mortal soldiers仍为人类士兵，种族范围缩窄未修，亡灵换不死不能替代纠错。
禁止靠岸仍为没来得及靠岸。残兵败将改小股船员去掉军事败退，但阿拉贡人和不知如何维持仍不当；未修核心禁令。
迷路条件保留。很长时间找不到变需很长时间找到，是近义表达。
神名仍完整，但G750本来就完整，不能算新学会。本轮另修复了信徒的路被牺牲，恢复与信徒相遇的人被献祭的角色关系。
代价改花大价钱更明确是价格；其他制作/交易主体保持，专名仍需项目术语。
仅逗号变化；保护和攻击对象不变。
全文相同；只有傻瓜或专家的限定保持，拟人表达仍直译。
阿莱西亚和全部力量更贴原文，原专名亚历山大被消除；guidance仍泛化为帮助，非新8目标。
统一、亲自实现及选择繁荣/扩张保留，语序更自然。
全文相同；领主政制与请求帮助对象保留。
全文相同；脱离帝国和不与同胞为敌保持。
仅波兹莫加人，禁农和多种获取资源方式保持；masters熟练程度弱化仍在。'''.splitlines()

def main():
    assert read(REPORT/'raw-token-readback.json')['status']=='PASS'
    cases=read(REPORT/'selected-cases.json')['rows']
    assert len(cases)==len(CASE_NOTES)==53
    save(REPORT/'case-review.json',{'status':'ALL53_SOURCE_REFERENCE_UNIFORM61_PRIORITY61_ACTUALLY_READ','utc':utc(),'human_gold':False,'sampling':'Prior49 plus top2 per direction per split and all structure candidates; not random error accuracy','other_systems':'Full cached translations retained, not claiming all were reread in this pass','rows':[{'case_index':i,'segment_id':r['segment_id'],'split':r['split'],'observation_type':'unchanged' if r['translations']['priority61_dpo']==r['translations']['deployment61_dpo'] else 'changed_full_text_review','observation_zh':note,'full_source_reference_uniform61_priority61_actually_read':True,'human_review':'NOT_RUN'} for i,(r,note) in enumerate(zip(cases,CASE_NOTES),1)],'sources':[item(REPORT/'selected-cases.json')]},exclusive=True)
    diag=ROOT/'reports/deployment-priority-greedy-diagnostic-20261009'
    assert read(diag/'independent-token-audit.json')['status']=='PASS'
    raw=read_jsonl(diag/'generated-candidates.jsonl');selected=set(read(diag/'plan.json')['selected_new8'])
    assert len(raw)==len(DIAG_NOTES)==27
    decisions={2:'specific_error_unresolved',5:'specific_error_absent_maintained',10:'specific_error_absent_maintained',13:'partial_tense_improvement_other_errors_remain',15:'specific_error_persists',16:'specific_error_persists',17:'specific_error_persists',19:'specific_name_absent_but_G750_already_correct_new_role_repair'}
    review=[{'index':i,'segment_id':r['segment_id'],'selected_into_new8':r['segment_id'] in selected,'decision':decisions.get(i,'unselected_same_pool_diagnostic'),'reason_zh':note,'full_source_reference_uniform61_priority61_actually_read':True,'human_review':'NOT_RUN'} for i,(r,note) in enumerate(zip(raw,DIAG_NOTES),1)]
    save(diag/'semantic-review.json',{'status':'ALL27_FULL_TEXT_ACTUALLY_READ','utc':utc(),'rows':review,'selected_specific_errors':{'absent_maintained':3,'partial':1,'unresolved_or_persists':4},'not_independent_accuracy':True,'name_caveat':'G750 already had full name; old44 negative omitted it. Do not count name as newly learned.','new_meaningful_changes':'Molag victim-role repaired; WorldDeadline tense partially changed but placeholder and religious recipient still wrong.','human_gold':False,'sources':[item(diag/'generated-candidates.jsonl'),item(ROOT/'reports/deployment-round2-greedy-diagnostic-v2-20261008/generated-candidates.jsonl')]},exclusive=True)
    oldfit={r['segment_id']:r for r in read(ROOT/'runs/2026-10-08_deployment_round2_dpo_v2_01/outputs/training-pair-fit.json')['rows']}
    newfit={r['segment_id']:r for r in read(ROOT/'runs/2026-10-09_deployment_priority_dpo_01/outputs/training-pair-fit.json')['rows']}
    joined=[{'segment_id':sid,'uniform61':oldfit[sid],'priority61':newfit[sid],'semantic':next(x for x in review if x['segment_id']==sid)} for sid in read(diag/'plan.json')['selected_new8']]
    save(diag/'preference-vs-generation-diagnostic.json',{'utc':utc(),'rows':joined,'scope':'TRAINING_SIDE_POSTHOC_NOT_GENERALIZATION','interpretation':'Full-sequence likelihood and greedy semantic correction are different outcomes; no proof that repeated exposure alone solves the error.','sources':[item(ROOT/'runs/2026-10-09_deployment_priority_dpo_01/outputs/training-pair-fit.json'),item(ROOT/'runs/2026-10-08_deployment_round2_dpo_v2_01/outputs/training-pair-fit.json')]},exclusive=True)
    print('RECORDED53_EVALUATION_CASES_AND27_TRAINING_SIDE_FULL_REVIEWS')

if __name__=='__main__':main()
