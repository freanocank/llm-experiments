from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

OUT=Path(__file__).resolve().parent


def ci(x):
    return f"{x['mean']:+.3f} [{x['interval95'][0]:+.3f}, {x['interval95'][1]:+.3f}]"


def number(x):
    return f'{float(x):+.3f}'


def main():
    f=json.loads((OUT/'findings.json').read_text())
    v=json.loads((OUT/'validation.json').read_text())
    m=json.loads((OUT/'review/method.json').read_text())
    labels=json.loads((OUT/'review/labels.json').read_text())
    rows=list(csv.DictReader((OUT/'patch_outcomes.csv').open()))
    assert v['passed'] and m['counts']['pending']==0
    verdicts=Counter(x['verdict'] for x in labels.values())
    inherited=sum(x['label_origin']=='carried_from_replication_20260918' for x in labels.values())
    primary={r['block']:r for r in f['primary_position_comparison'] if r['scope']=='all20'}
    lines=['# 位置对照：结果与验收','',
      '**本轮80条重复基线＋960次内部替换已完成，技术验收通过。** 这是既有20词的探索性位置对照，语义为Agent非独立、非盲初评，尚未完成人工输出审核。',
      '', '**主要发现：**第25个block换回答位置的同词状态，平均候选分数上升；换术语行位置，平均变化接近零。support只有这一后段回答位置的两个来源把“支持”换成“辅助”。但20词的同词来源没有显示稳定超过跨词对照的候选分数优势，不能把效果称为术语专属知识的转移。',
      '', '## 1. 这轮补上了什么', '',
      '输入和模型保持相同，比较两个位置：最后独立英文术语行的末token，以及提示末尾准备回答的token。每个位置检查第14、25个block。英文源句中词语的出现位置没有做替换，不要把这两种“术语位置”混在一起。',
      '', '每个词用原游戏句作目标，另两条游戏句作来源，并保留同词日常来源、自替换、跨词及随机方向对照。每组有两个同词游戏来源；针对每个来源各用两个跨词方向和两个随机重复。',
      '', '80条基线为了保存两个位置、两个层的向量而重复计算，与上一轮的输入、完整输出和候选表一致。18条相同设置的旧干预也精确一致；这些重复核对不算独立新证据。',
      '', '## 2. 先看分数：两个位置有什么区别', '',
      'D＝预设游戏候选首token分数−预设日常候选首token分数。ΔD＝替换后的D−替换前的D。正值表示预设游戏候选相对上升，不等于正确率或“理解程度”。每词先对两个来源的ΔD求平均，再对20词比较。',
      '', '| 替换层 | 术语行位置平均ΔD及95%区间 | 回答位置平均ΔD及95%区间 | 配对差：术语位置−回答位置 |',
      '|---|---:|---:|---:|']
    for block in [14,25]:
        r=primary[block]
        lines.append(f"| 第{block}个block | {ci(r['term'])} | {ci(r['answer'])} | {ci(r['term_minus_answer'])} |")
    lines += ['', '区间的算法：把这20个词有放回地抽5000次，每次重新算平均数，取中间95%的结果。两个来源、多个随机方向和重复层位均在词内，不能当作新增独立样本。每组区间分别计算，没有为同时看多组作修正，也不能消除原来挑选这20词的偏差；它不是模型95%的正确率。',
      '', '不同位置的自然替换距离并未统一，因此幅度差同时受注入状态的差别影响，不能直接宣布哪一位置“储存更多游戏知识”。下面的跨词与随机对照，在各自位置内匹配同词替换的距离。',
      '', '| 层／位置 | 同词游戏平均ΔD | 同词日常平均ΔD | 同词游戏−跨词对照及95%区间 | 同词游戏−随机对照及95%区间 | 游戏替换平均距离 |',
      '|---|---:|---:|---:|---:|---:|']
    groups={(r['block'],r['position'],r['kind']):r for r in f['groups']}
    controls={(r['block'],r['position']):r for r in f['control_contrasts'] if r['scope']=='all20'}
    for block in [14,25]:
        for position,zh in [('term','术语行'),('answer','回答')]:
            g=groups[block,position,'same_game'];d=groups[block,position,'same_daily'];c=controls[block,position]
            lines.append(f"| {block}／{zh} | {g['effect']['mean']:+.3f} | {d['effect']['mean']:+.3f} | {ci(c['same_minus_cross'])} | {ci(c['same_minus_random'])} | {g['distance']['mean']:.3f} |")
    lines += ['', '距离就是两条向量之间的直线距离。跨词方向也可能携带新的答案偏好；随机方向不等于跨词方向，两种对照分别报告。同词日常来源没有与游戏来源统一距离，作为方向诊断，不能单靠它证明纯义项作用。',
      '', '**对照限制：**四个层／位置组合的“同词游戏−跨词”区间均包含0。这组证据没有稳定分开同词与跨词作用；这也不等于证明二者完全相等。第25层回答位置相对随机方向的优势，不能替代相对跨词方向的检验。旧大样本实验从日常目标输入替换为游戏状态，本轮的目标本来就是游戏句，词表也不同，结果须分批解释。',
      '', '**候选重叠敏感性：**排除原先标记的flank、kite、stack后，余下17词的术语位置−回答位置配对差为：']
    for r in f['primary_position_comparison']:
        if r['scope']=='exclude_overlap17':lines.append(f"- 第{r['block']}个block：{ci(r['term_minus_answer'])}。")
    lines += ['', '主结果保留全部20词，不能因为方向不理想而挑词。逐词正负变化、两个来源和全部对照见[逐词效果](term_effects.csv)与[位置配对差](position_contrasts.csv)。',
      '', '## 3. 再看译义：有多少合格的修复尝试', '',
      '只有“目标原来译错，来源句本身译对”才进入合格修复分母。按既有Agent初评，目前仍只有support满足这两个条件。其他词的供体往往也不合适，或目标本来就正确／不确定。扩大到20词并没有自动得到20种可检验的失败修复。',
      '', '| 层／位置 | 合格尝试 | 涉及术语数 | 改后合理 | 改后不符 | 改后不确定 |',
      '|---|---:|---:|---:|---:|---:|']
    for block in [14,25]:
        for pos,zh in [('term','术语行'),('answer','回答')]:
            g=groups[block,pos,'same_game'];c=g['eligible_outcomes']
            lines.append(f"| {block}／{zh} | {g['eligible_attempts']} | {len(g['eligible_terms'])} | {c.get('correct',0)} | {c.get('incorrect',0)} | {c.get('uncertain',0)} |")
    lines += ['', '这些是同一个词的重复干预，不是多个独立失败词，不能据此估计普遍修复率。所有同词游戏替换共有160条，其余情况并未从实验记录删除。',
      '', '**support的完整同词对照：**目标始终为 `Their support roamed mid and set up two kills.`，基线首行“支持”；两个游戏来源都输出“辅助”。',
      '', '| 层 | 位置 | 来源 | 替换后首行 | ΔD | Agent初评 |', '|---|---|---|---|---:|---|']
    zh_verdict={'correct':'合理','incorrect':'不符','uncertain':'不确定'}
    for r in rows:
        if r['term']=='support' and r['kind']=='same_game':
            lines.append(f"| {r['block']} | {'术语行' if r['position']=='term' else '回答'} | {'s1' if '_s1_' in r['source_id'] else 's2'} | {r['answer']} | {number(r['delta_D'])} | {zh_verdict[r['after']]} |")
    lines += ['', '完整输出另含首行后的续写。首行译义改善只适用于该位置的术语译法，不等于整段输出格式合格或整句翻译质量提高。',
      '', '在support的第25层回答位置，4次跨词替换输出“仇恨”或“侧翼支援”，4次随机替换仍是“支持”。这个词中，合理译义的改善出现在同词来源；但它仍是单个词，不能用来替代20词的总体分数对照。',
      '', '## 4. 保留反例与语义不确定', '',
      f"本轮共有{len(f['negative_counterexamples'])}条‘ΔD为正、首行却从合理变不符’的Agent初评案例。"]
    for r in sorted(f['negative_counterexamples'],key=lambda r:(r['term'],r['block'],r['position'],r['record_id']))[:4]:
        lines.append(f"- `{r['record_id']}`：{r['baseline_answer']} → {r['answer']}；D {number(r['baseline_D'])} → {number(r['D'])}，变化{number(r['delta_D'])}。")
    lines += ['', '反例及负方向结果全部保存在[逐条干预表](patch_outcomes.csv)，上面仅列示例，不用挑出的案例替代总体统计。',
      '', f"1020条游戏观察与干预映射为{len(labels)}个去重的‘原句＋首行’案例，其中{inherited}个沿用上一轮相同案例的Agent初评，{len(labels)-inherited}个在本轮新增初评。去重案例初评为合理{verdicts['correct']}、不符{verdicts['incorrect']}、不确定{verdicts['uncertain']}；这不是模型准确率。20条日常基线不按游戏义判分。", 
      '', '按照用户要求，所有术语均接受符合句意的同义表达。farm的刷兵／刷野都可指资源发育，kite的风筝／放风筝／拉扯都需结合主动被动关系判断。新出现的ace“击倒／击败”、carry“包揽”等宽泛译法保留不确定，不因没有命中原候选就判错。',
      '', '审阅者已知道实验，不能称为独立或盲审。来源、理由及未确定案例见[标签](review/labels.json)、[审核方法](review/method.json)、[案例材料](review/anonymous_cases.jsonl)。用户的精简Excel用于审核术语与输入，不自动认可这些输出标签。',
      '', '用户已表示输入表“大体上没有什么问题”，并保存12项游戏译法补充。原件、稳定ID与日常译法建议见[审核归档](../../outputs/export-01/support/human_review_20260918/审核说明.md)。这些意见没有覆盖原候选或改写原D；已匹配的新认可词形在现有输出初评中本就被接受，未发现这部分的直接判分冲突。',
      '', '## 5. 对原四问增加了什么', '',
      '| 原问题 | 收尾时可支持的回答 |', '|---|---|',
      '| 为什么预设游戏候选落后？ | 上一轮同句示例对照证实输入设置能改变读数；候选选取也影响测量。当前位置实验检验注入状态的作用，不单独证明训练词频或全部落后的原因。 |',
      '| 内部变化能否影响实际译文？ | 能观察到固定输入下，指定位置的状态替换改变后续生成；两个位置、两层与匹配对照提供了更明确的实验范围。D是结果读数，不能说改变D本身就是原因。 |',
      '| D为负仍能译对吗？ | 能。旧批次craft的原D为−5.625，仍输出制作；本轮重复基线与旧结果一致。 |',
      '| 为什么负分能译对？ | D只比较两个指定开头，实际输出可选第三种合理译法；首token不等于整串意义，原候选还可能同义重叠。 |',
      '', '对原“是否知道／是否调用”的问题，当前仍只有局部干预证据，不能直接分出所有错误属于哪一类。能换出合理译法，也可能受到答案倾向的直接注入、不同位置状态分布、数值精度与提示格式等因素影响。',
      '', '## 6. 验收与收尾范围', '',
      f"- 80条重复基线和960条替换覆盖完整，无重复或漏键；冻结输入、代码、辅助程序及来源哈希通过。",
      f"- 320个向量均为3584维BF16且有限，哈希一致。80次自替换分数及完整输出一致；640个匹配对照实际距离比为{v['matched_distance_ratios']['minimum']:.6f}～{v['matched_distance_ratios']['maximum']:.6f}，在事前0.95～1.05范围内。",
      f"- 每条替换只在预填充中调用一次，记录的改动位置符合设计；技术负对照在最终block术语位置作非零替换，分数及完整输出均不变。",
      f"- 80条基线的28层读数完整，末层投影最大分数误差{v['max_lens_error']:.6f}；{len(v['topk_argmax_exact_ties'])}条topk列表顺序与argmax不同，均为同分并列，不是选择了更低分token。",
      f"- {f['output_scope']['extra_lines']}/1040条有额外续写，{f['output_scope']['stopped_at_limit']}/1040条到32个新token的上限。首行完整：{f['output_scope']['all_first_lines_complete']}。不能称为生产翻译系统验收通过。",
      '- 权重身份检查采用本地解析路径、大小和修改时间；配置与分词器采用SHA-256，没有把权重元信息检查说成独立来源认证。',
      '- 首次派生验收因新旧数据对同词供体字段的存法不同，漏配6条旧干预。已修正汇总匹配，原要求的18条均通过精确核对；失败记录与修正前脚本保存在progress/analysis_fix_20260918。未修改推理代码、冻结输入、原始输出或验收门槛。',
      '', '用户已决定收尾：不增加思维链模型，不追加新模型或为得到理想结果继续换层、换词。现有三方向跨模型证据见[上一轮最终报告](../replication_20260918/FINAL_REPORT.md)。独立人工复核、真实项目收益与广泛机制推广仍未完成。',
      '', '复算入口：先运行本目录analyze.py，在新增案例完成明确标注的语义初评后再运行write_report.py。两者只更新派生结果，不重启模型；code、frozen及runs不改写。',
      '', '[技术验收](validation.json) · [完整统计](findings.json) · [分析来源](analysis_provenance.json) · [完整输出](all_outputs.csv)']
    (OUT/'FINAL_REPORT.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(dict(report='FINAL_REPORT.md',review_cases=len(labels),independent_human_review=False),ensure_ascii=False))


if __name__=='__main__':
    main()
