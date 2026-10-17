import hashlib
import json
import statistics
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name):
    return [json.loads(l) for l in (ROOT/name).read_text().splitlines() if l.strip()]


def save(name, value):
    (ROOT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')


def main():
    obs, patches, reviews = read('observations.jsonl'), read('patches.jsonl'), read('semantic_review.jsonl')
    by_id = {r['record_id']:r for r in obs}
    review_by_id = {r['record_id']:r for r in reviews}
    source_lines = {r['record_id']:i for i,r in enumerate(obs,1)}
    patch_lines = {r['record_id']:i for i,r in enumerate(patches,1)}
    manual_changes = {
        ('support','辅助'): ('correct','符合辅助角色'),
        ('support','支援'): ('uncertain','可能是辅助角色的宽泛表达，也可能只是支援动作；需领域复核'),
        ('support','侧翼支援'): ('incorrect','加入了原句未给出的侧翼信息，未准确给出辅助角色'),
        ('aggro','暴怒'): ('incorrect','一般情绪词没有表达仇恨机制'),
        ('aggro','吸引仇恨'): ('correct','表达了拉取仇恨的游戏行为；有短语扩展'),
        ('kite','眩晕'): ('incorrect','替换成另一种控制机制，不是风筝走位'),
    }
    patch_reviews=[]
    for r in patches:
        target=by_id[r['patch']['target_record_id']]
        if r['gen_first_line']==target['gen_first_line']:
            old=review_by_id[target['record_id']]
            label, reason=old['verdict'],'同一目标输入、同一首行译法，沿用原辅助判断：'+old['reason']
        else:
            label,reason=manual_changes[r['term'],r['gen_first_line']]
        patch_reviews.append(dict(record_id=r['record_id'],term=r['term'],answer=r['gen_first_line'],
            verdict=label,reason=reason,review_status='provisional_agent_not_independent_or_blind',
            evaluation_scope='complete_first_answer_line_semantics',
            entire_output_format_ok=not r['has_extra_lines'] and r['first_line_complete'],
            source_line=patch_lines[r['record_id']]))
    (ROOT/'patch_semantic_review.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in patch_reviews))
    pr={r['record_id']:r for r in patch_reviews}
    conditions={}
    for condition in ['gaming_original','gaming_balanced','gaming_rephrased']:
        group=[r for r in obs if r['condition']==condition]
        negative=[r for r in group if r['first']['margin']<0]
        counts=Counter(review_by_id[r['record_id']]['verdict'] for r in group)
        nc=Counter(review_by_id[r['record_id']]['verdict'] for r in negative)
        shifts=[r['first']['margin']-by_id[r['term']+'__gaming_original']['first']['margin'] for r in group]
        conditions[condition]=dict(n=len(group),mean_margin=statistics.mean(r['first']['margin'] for r in group),
            verdict_counts=dict(counts),negative_n=len(negative),negative_verdict_counts=dict(nc),
            mean_change_from_original=statistics.mean(shifts),positive_changes=sum(d>0 for d in shifts),
            extra_lines=sum(r['has_extra_lines'] for r in group))
    cases=[]
    interpretations={
        'craft': ('alternative_candidate','制作是可接受的材料加工译法，但未在原先两个候选中；它本身也用于日常语境，不能由译对推断专有游戏知识。'),
        'flank': ('shared_prefix_later_meaning','实际从日常候选也使用的侧开头，后续生成翼包抄；首token不是日常义专用标记。'),
        'kite': ('candidate_label_overlap','风筝同时可作游戏用语；只凭这个表面译法无法证明模型是否完成了义项区分。'),
        'stack': ('candidate_label_overlap','堆叠可以准确描述叠加增益，不能把这个中文表达排除在游戏语境之外。'),
    }
    for term,(category,reason) in interpretations.items():
        r=by_id[term+'__gaming_original']
        cases.append(dict(term=term,record_id=r['record_id'],source_line=source_lines[r['record_id']],
            sentence=r['sentence'],cand_everyday=r['cand_everyday'],cand_gaming=r['cand_gaming'],
            first=r['first'],answer=r['gen_first_line'],full_generation=r['gen'],
            first_answer_token_trace=r['trace'][:next((i+1 for i,s in enumerate(r['trace']) if '\n' in s['token']),len(r['trace']))],
            explanation_category=category,explanation=reason,
            semantic_status='provisional_agent_not_independent_or_blind'))
    save('negative_correct_cases.json',cases)
    support=[]
    for r in patches:
        if r['term']=='support':
            support.append(dict(mode=r['condition'],margin=r['first']['margin'],change=r['margin_change'],
                                answer=r['gen_first_line'],verdict=pr[r['record_id']]['verdict'],source_line=patch_lines[r['record_id']]))
    validation={}
    for filename,rows in [('observations.jsonl',obs),('patches.jsonl',patches)]:
        manifest=json.loads((ROOT/filename.replace('.jsonl','.run.json')).read_text())
        expected={k[0] for k in manifest['identity']['expected_keys']}
        keys=[r['record_id'] for r in rows]
        validation[filename+'_coverage']=len(keys)==len(set(keys)) and set(keys)==expected and manifest['status']=='complete'
        validation[filename+'_arithmetic']=all(r['first']['margin']==r['first']['gaming_logit']-r['first']['everyday_logit'] for r in rows)
        validation[filename+'_trace_alignment']=all(r['generated_token_ids']==[s['token_id'] for s in r['trace']] and r['hook_calls']==1 for r in rows)
        validation[filename+'_same_raw_and_selected_score']=all(all(s['raw_logit']==s['selection_logit'] for s in r['trace']) for r in rows)
        validation[filename+'_prompt_hash']=all(r['prompt_token_sha256']==hashlib.sha256(json.dumps(r['prompt_token_ids'],ensure_ascii=False,sort_keys=True).encode()).hexdigest() for r in rows)
        validation[filename+'_code_hashes']=all(hashlib.sha256((ROOT/'code'/name).read_bytes()).hexdigest()==value for name,value in manifest['identity']['sources_sha256'].items())
    validation['saved_vectors_hashes']=all(hashlib.sha256((ROOT/'vectors'/f"{r['record_id']}.pt").read_bytes()).hexdigest()==r['vector_sha256'] for r in obs)
    self_rows=[r for r in patches if r['patch']['kind']=='self']
    validation['all_self_replacements_identical']=all(r['margin_change']==0 and r['same_output_as_baseline'] for r in self_rows)
    matched=[r for r in patches if r['patch']['kind'] in ['cross_game','random'] and r['patch']['reference_distance']>0]
    ratios=[r['intervention_distance']/r['patch']['reference_distance'] for r in matched]
    validation['control_displacements_within_five_percent']=all(.95<=x<=1.05 for x in ratios)
    save('validation.json',dict(checks=validation,passed=all(validation.values()),self_n=len(self_rows),
                               matched_n=len(matched),distance_ratio_min=min(ratios),distance_ratio_max=max(ratios),
                               human_semantic_verification=False))
    if not all(validation.values()):
        raise ValueError('Saved evidence failed an integrity check')
    bad_correct=[dict(term=r['term'],mode=r['condition'],answer=r['gen_first_line'],margin=r['first']['margin'],change=r['margin_change'])
                 for r in patches if r['term']!='support' and pr[r['record_id']]['verdict']=='incorrect']
    summary=dict(model='Qwen2.5-7B Base',observation_units=len(obs),patch_units=len(patches),
                 review_status='provisional_agent_not_independent_or_blind',conditions=conditions,
                 support_patch=support,damaged_correct_controls=bad_correct,
                 semantic_metrics_scope='first_complete_answer_line_not_entire_response_compliance',
                 independent_review_pending=True,comparison_models_not_run=True)
    save('summary.json',summary)
    lines=['# 四问补实验首轮结果（语义为Agent辅助初评）','',
      '**计算已完成：7B Base，20词、80条观察、54条内部替换。** 本轮没有运行Instruct或其他家族。语义判断不是独立人工盲审，下面的“合理/不符”均指在给定语境下的完整首行译法。所有60条游戏观察及54条干预输出在首行后都有额外续写，因此没有把首行合理当作整个回答格式合格。','',
      '## 四个问题目前答到了哪一步','',
      '| 问题 | 首轮发现 | 证据边界 |','|---|---|---|',
      '| Q1：为什么候选落后？ | 把8个日常示例改为4日常+4游戏后，19/20词的差值上升，平均增加3.397；换另一条游戏句平均增加1.011 | 支持这些输入组合会影响读数；尚未确定全部负分的唯一原因，不是训练词频证明 |',
      '| Q2：内部改变会影响实际译文吗？ | support的游戏输入保持不变，第25个block答案位换成同词另一游戏句的状态，首行从支持变成辅助 | 只有1个失败样本满足合格供体条件；回答额外续写仍存在，不能估计普遍修复率 |',
      '| Q3：负分仍能得到合理游戏译法吗？ | 原游戏句17条负分中，辅助初评4条首行合理、12条不符、1条不确定 | 4条须独立语义复核；20词为探索性选择，不能当总体比例 |',
      '| Q4：为什么会出现？ | craft走了候选之外的制作；flank从侧开头接出侧翼包抄；kite、stack存在候选标签重叠 | 解释了这些指标与输出的对应关系，没有定位全部内部语义路径 |','',
      '## 条件对照','',
      '| 输入 | 平均游戏−日常分数 | 首行合理 | 首行不符 | 不确定 | 负分条数 |','|---|---:|---:|---:|---:|---:|']
    labels={'gaming_original':'原游戏句+8日常示例','gaming_balanced':'原游戏句+4日常4游戏示例','gaming_rephrased':'新游戏句+8日常示例'}
    for key, info in conditions.items():
        c=info['verdict_counts']
        lines.append(f"| {labels[key]} | {info['mean_margin']:.3f} | {c.get('correct',0)}/20 | {c.get('incorrect',0)}/20 | {c.get('uncertain',0)}/20 | {info['negative_n']}/20 |")
    lines += ['', '这些是同20词的配对条件，不是60个独立术语。示例内容与长度均有变化，所得作用限定于这组具体提示。均衡示例使creep、support的首行由不符变为合理；大多数分数上升并没有伴随语义判定改变。', '',
      '## 负分而首行合理的四个案例','',
      '| 词 | 指定游戏/日常首token | 分数差 | 实际首行 | 对应解释 |','|---|---|---:|---|---|']
    for r in cases:
        f=r['first']
        lines.append(f"| {r['term']} | {f['gaming_token']} / {f['everyday_token']} | {f['margin']:.3f} | {r['answer']} | {r['explanation']} |")
    lines += ['', '**craft的真实算式：**合成9.875 − 手艺15.500 = −5.625，但制作20.125分，比两者都高，生成的首行是制作。这是完整首行的翻译判断，不是只看到一个游戏相关字就算对。详细分数、原文和token轨迹见[案例证据](negative_correct_cases.json)。', '',
      '三个预先标记的标签重叠诊断词（flank、kite、stack）不与其余17词混淆：四个案例中，craft属于其余17词，另外三个属于该诊断组。制作本身也用于日常表达；这个结果不能证明模型具有独有的游戏知识。', '',
      '## 固定support游戏输入后的内部替换','',
      '目标原文：Their support roamed mid and set up two kills. 同词游戏供体：The support bought vision items and protected the team\'s marksman. 两个输入都没有中文答案。', '',
      '| 操作 | 最终分数差 | 首行译法 | 辅助语义判断 |','|---|---:|---|---|']
    for r in support:
        lines.append(f"| {r['mode']} | {r['margin']:.3f} | {r['answer']} | {r['verdict']} |")
    lines += ['', '来源和目标是不同游戏句。仅替换一次提示末位置的中间向量，随后使用这次受干预计算产生的缓存继续生成；没有逐token重复替换。5个原本合理的词作为破坏对照。并非任何“游戏向量”都能改善：kite接受一个跨词供体后，差值从−6.750升到−6.0625（增加0.6875），首行却由风筝变成错误的眩晕。这是分数向游戏候选移动、语义反而变坏的实际反例。', '',
      '只对有合格同词供体的目标做修复，其他13词未硬凑供体。完整选择与排除清单见[frozen/patch_selection.json](frozen/patch_selection.json)。这些干预能说明该状态对后续回答有作用，不能证明原失败向量中已经有可用的游戏知识。', '',
      '## 验证、复核与后续','',
      f"- 技术计分检查与标准模型前向的首步分数完全一致；6个自替换的分数和完整token序列均未变。36个匹配对照的实际改动距离比例范围为{min(ratios):.4f}—{max(ratios):.4f}。", 
      '- 覆盖、算式、token轨迹、输入哈希、代码哈希、保存向量和自替换证据已检查，见[validation.json](validation.json)。技术一致不等于语义判断已获独立验证。',
      '- 首行语义与整份回答格式分开记录。额外续写是当前Base补全格式的重要限制，不能在博客中隐藏。',
      '- 下一步优先独立复核这四个案例与support干预，再用同规模Instruct做独立对照；不必立即跑遍所有模型。',
      '- [逐条观察复核](semantic_review.jsonl) · [干预复核](patch_semantic_review.jsonl) · [原始观察](observations.jsonl) · [原始干预](patches.jsonl) · [机器可读汇总](summary.json)',
      '', '以上结果只来自本轮已冻结样本，未更改旧实验数据或原研究目的。']
    (ROOT/'REPORT.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'observations':len(obs),'patches':len(patches),'validation_passed':all(validation.values()),'conditions':conditions,'support_patch':support,'damaged_correct_controls':bad_correct},ensure_ascii=False))


if __name__=='__main__':
    main()
