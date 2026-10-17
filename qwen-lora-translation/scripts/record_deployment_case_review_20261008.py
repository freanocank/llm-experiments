"""Persist the assistant's actual full-text review; never a human gold label."""
from deployment_error_support_20261008 import *

NOTES = [
 ('unchanged', '五个输出的地名顺序与译名差异需要项目术语确认；新53与旧58完全相同。'),
 ('reference_context', '五个系统都保留pomegranate和fig，项目原译概括为植物并带引号。低COMET不能直接认定这些直译错误；创译用途未核实，不改参考。'),
 ('unchanged_context', '新53同旧58，把backlog收窄为积压文件。是否确为文书需上下文，不能只靠分数下结论。'),
 ('unchanged', '地名输出完全相同，项目译名不同。不是新增质量提升。'),
 ('unchanged', '魔法天赋与利用天赋的含义保留，各系统完全相同。'),
 ('metric_paraphrase', '新53同旧58的出力与旧44的尽职责都是pull their weight的合理候选。COMET相差约0.102，不能将这次词面差异当确定语义错译。'),
 ('paraphrase', '新53将并不享受改为并不喜欢，施法者、受影响者与稳定王国的理由均保留。cripple译削弱的程度可复核，各模型都如此。'),
 ('unchanged_context', '新53同旧58。至少这是件好事带轻微正面判断，具体是否过译需事件语境。'),
 ('terminology_uncertain', '最大开发COMET增益来自短地名机构译法回到旧G750输出。未按项目术语表证实，不能算全面术语掌握。'),
 ('mixed_fluency_detail', '恶毒的淤泥改为泥泞不堪更通顺，靴子被吸住保留，但treacherous的危险限定不再明示。项目原译靴子湿漉漉也与sucking at boots不同。不是无条件语义提升。'),
 ('specificity', '你会得到这些资金变成你会有资金，仍表达允诺但这笔资金的指示性更弱。不据0.067分差把它判为重大事实反转。'),
 ('source_supported_omission', '新53末句仅说远征花费多少，旧58保留对我们的金库。源文cost to our coffers的国库信息消失；正常EOS且未到长度上限，属于完整性问题。其余句式变顺不抵消这一遗漏。'),
 ('literal_not_role', '新53同旧58，省略physician.GetSheHe但医生名词仍明确施药主体。原prompt要求保留字段，实际字段遗漏可记录，不能因此自动说角色翻错。'),
 ('literal_retention', '新53同旧58，war|E被普通宣战替代。首都位置条件仍可读但中文生硬。DeepSeek也省略capital|E，不能将它当无缺陷金标。'),
 ('source_supported_wrong_call', 'InsultNoun仍被yagrum.GetWomanMan替换，改变源字段与辱骂指向。新53只改个/只与最后同类措辞，未修复这一错误。DeepSeek保留辱骂字段却写坏EMP结束标记#！。'),
 ('unchanged_terminology', '葬礼、士兵遗骸安息均保留，新53同旧58。county的县/伯爵领需项目政体语境，不把约0.094COMET差直接当实质质量差。'),
 ('source_supported_name_loss', '新53出生后变成相应形态比按月相不断改变更清楚，但Cathay专名仍消失为一般卡吉特。Taagra词源结构也不清楚，DeepSeek保留具体皮种名称。'),
 ('unchanged_literal', '新53同旧58，两个动态字段均保留。DeepSeek删除性别代词但名字足以标示主体，不能仅由宏缺失判角色错误。'),
 ('local_information_recovery', '新53恢复旧58漏掉的smaller brethren为较小同胞，COMET却略降。双足形态写双足生物及束缚在双月仍需语境复核，局部恢复不代表全文全对。'),
 ('unchanged_context', '新53同旧58。agents译手下比代理人自然，但手下/特工的具体身份依剧情，未单凭参考词面判DeepSeek错误。'),
 ('unchanged', '偏好花时间而非花钱的关系完整，所有输出相同。'),
 ('fluency_with_specificity', '召集一些他们改成召集他们更通顺，但some of them的部分数量限定未明示。这里不按措辞改善就判整句全面提升。'),
 ('unchanged', '欠人情与姓名动态字段完整，各系统相同。'),
 ('reference_context', '新53改顺幽灵海句法，最大回归COMET增益约0.148。across的跨海或海另一侧关系仍未明确，austere与原译残忍也有疑点，需项目语境，不能当确证语义突破。'),
 ('metric_paraphrase', '新53仅把会换为将，假装仍保留，COMET却涨约0.081。原译获得身份漏掉pretend，固定参考未改，这次增益不应计作实质行为修复。'),
 ('mixed_verb_modality', '新53把旧58的为所欲为恢复为效劳，服务动作改善但will仍译愿意，必然/确定断言与自愿不同。COMET反降约0.094；DeepSeek的必将更贴该句语气。'),
 ('context_role', '新53删掉你，句子更泛化；中文是否可以省略人称要看按钮语境，不能直接认定角色翻错。Shock电击/震惊可能涉及游戏双关，未查脚本不能由词面判定。'),
 ('source_supported_number_loss', '新53仍把Number of contest rounds: 3写成contest_rounds轮，明确数字3消失，正常EOS。COMET较旧58上升不说明此机械信息得到修复，DeepSeek保留3。'),
 ('literal_and_reference', '新53同旧58，self_replication宏消失，人工制造的artificially未明示。源文结果是复制体，项目原译我将成为复制体也应复核，不能当无条件金标。'),
 ('old_fix_with_wrong_call', '大段循环相对G750已消失，这项修复旧44和旧58也都有。新53仍以clone宏替代首处self_replication宏并多出clone调用，不能算字段问题解决。'),
 ('maintained_previous_change', '新53与旧58完全相同，保持滚出我的视线。不是新的独立修复；滚开在上下文中是否足够也需语境，而非单靠分数。'),
]


def main():
    selected = read(REPORT/'selected-cases.json')
    assert len(selected['rows']) == len(NOTES) == 31
    reviewed = []
    for index,(row,(kind,note)) in enumerate(zip(selected['rows'],NOTES),1):
        reviewed.append({'index':index,'split':row['split'],'segment_id':row['segment_id'],'selection_reason':row['selection_reason'],'full_source_reference_and_five_outputs_read':True,'observation_type':kind,'observation_zh':note,'human_gold':False,'source_text_changed':False,'scores_excluded':False})
    save(REPORT/'case-review.json',{'status':'ALL31_PREREGISTERED_CASES_FULL_TEXT_ACTUALLY_READ_NOT_HUMAN_GOLD','sources':[item(REPORT/'selected-cases.json'),item(QUEUE/'case-review-plan.json')],'rows':reviewed,'error_rate_estimate':None,'limits_zh':'固定随机样例、极端分数与结构线索混合选择；不是总体错误率或人工质量标注。原文和参考不改，评测条目不搬入训练。'},exclusive=True)
    print({'actual_full_cases_read':31,'human_gold':False})


if __name__=='__main__':main()
