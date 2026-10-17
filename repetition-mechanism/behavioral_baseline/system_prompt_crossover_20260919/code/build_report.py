"""Render evidence tables and complete transcripts from preserved records; no inference."""
import json
from common import ROOT, read_rows


def cell(value):
    return str(value).replace('|', '\\|').replace('\n', '<br>')


def table(headers, rows):
    return '\n'.join(['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join(['---'] * len(headers)) + ' |'] +
                     ['| ' + ' | '.join(cell(v) for v in row) + ' |' for row in rows])


def main():
    rows = read_rows(ROOT / 'main_results.jsonl')
    analysis = read_rows(ROOT / 'analysis/records.jsonl')
    checks = read_rows(ROOT / 'implementation_checks/results.jsonl')
    summary = json.loads((ROOT / 'analysis/summary.json').read_text())
    pair_notes = json.loads((ROOT / 'pair_review.json').read_text())
    by_id = {r['record_id']: r for r in rows}
    by_a = {r['record_id']: r for r in analysis}
    main_order = [f'{family}__{term}__{condition}' for family in ['base', 'instruct']
                  for condition in ['A', 'B'] for term in ['craft', 'support']]
    diag_order = [f'{family}__{term}__{condition}' for family in ['base', 'instruct']
                  for condition in ['A_plus_S', 'B_empty_system'] for term in ['craft', 'support']]

    def row_table(ids):
        out = []
        for key in ids:
            r, a = by_id[key], by_a[key]
            review, repeat = a['semantic_review'], a['exact_adjacent_repeat']
            extras = [text for flag, text in [('explanation_present', '解释'), ('other_examples_present', '其他例题'),
                       ('input_copy_present', '输入复制'), ('unrelated_nonexample_content_present', '其他无关内容')] if review[flag]]
            out.append([f"[{key}](records/{key}/metadata.json)", review['target_rendering'], review['target_fit'],
                        '、'.join(extras) or '无', f"{repeat['period_tokens']} token × {repeat['complete_copies']} 次" if repeat else '未检出',
                        r['generated_token_count'], r['stop_token_text'] or ('长度上限' if r['stop_reason']=='max_new_tokens' else r['stop_reason'])])
        return table(['记录', '目标回答位置的译词', '语义初评', '额外内容', '最长精确重复段', '新增 token', '停止'], out)

    history_rows = []
    for key in main_order:
        r = by_id[key]
        comparisons = r['history_comparisons']
        history_rows.append([key, *['一致' if next(c for c in comparisons if c['history_set']==h)['equal'] else '不一致，详见 metadata'
                                    for h in ['original_four_groups', 'later_unified_replication']]])
    check_rows = []
    for c in checks:
        deltas = [s['manual_vs_library_logits_max_abs'] for s in c.get('score_comparisons', []) if 'manual_vs_library_logits_max_abs' in s]
        check_rows.append([c['record_id'], c['status'], len(c.get('generated_token_ids', [])),
                           c.get('comparison_to_manual_prefix', {}).get('first_difference_zero_based'),
                           max(deltas) if deltas else '未取得', c.get('raw_scores_equal_processed_at_all_steps', False)])
    pairs = read_rows(ROOT / 'analysis/pairs.jsonl')
    assert len(pair_notes['pairs']) == len(pairs) == 16
    pair_rows = []
    for p in pairs:
        key = p['left'] + ' -> ' + p['right']
        left, right = by_id[p['left']], by_id[p['right']]
        note = pair_notes['pairs'][key]
        pair_rows.append([left['family'] + ' / ' + left['term'], left['condition'] + ' → ' + right['condition'],
                          f"{left['generated_token_count']} → {right['generated_token_count']}",
                          '逐 token 相同' if p['token_comparison']['equal'] else '不同', note])

    conclusions = (ROOT / 'analysis/conclusions.md').read_text()
    report = f'''# 主四组复验与交叉对照

批次：`system_prompt_crossover_20260919`。生成与评价均在本地完成；没有修改文章。方法冻结时间为 `2026-09-19T09:54:45Z`（北京时间 17:54:45），分析文件在看到输出后编写，不冒充预注册结论。

{conclusions}

## 原四组主结果

先按 Base+A、Base+B、Instruct+A、Instruct+B 展示，每组含两个任务。表里的“译词”是审阅全文后定位的目标回答，不是自动取第一行；Base+B 会先复制输入。“合适”只评价该处译词，不能覆盖后续输出问题。

{row_table(main_order)}

## 诊断对照

{row_table(diag_order)}

主生成计划 **16** 条，记录 **{summary['main_recorded']}** 条，成功 **{summary['successful']}**、失败 **{summary['failed']}**、空可见输出 **{summary['empty_visible_outputs']}**。生成结束标记 **{summary['generated_eos']}** 条，达到上限 **{summary['length_capped']}** 条。失败保留在 16 条分母内；实现检查另计。精确相邻重复检测阳性 **{summary['exact_adjacent_repeat_detected']}** 条，绝不把“重复过”和“没有生成 EOS”混为同一指标。

## 同模型、同任务的全部配对

下表方向就是左条件改为右条件。保留无效、恶化、输出变化但整体无改善和语义不确定的结果，不合成为一个“提升分”。

{table(['模型 / 任务', '配对', '新增 token 数', '完整输出 ID 比较', '分维度解释'], pair_rows)}

## 输入与生成方法

模型为 `Qwen/Qwen2.5-7B` 与 `Qwen/Qwen2.5-7B-Instruct`。任务分别是 `She crafted a health potion from three green herbs at camp.`（craft）和 `Their support roamed mid and set up two kills.`（support）。

P 直接读取旧冻结 `experiment/frozen/original_8shot.jsonl` 的 `task_prompt`，完整保留首行指令、八个日常示例、原顺序、待译句、单列待译词和回答前缀；没有从文章重建。首行是 `把最后给出的那个词翻译成中文，只输出译文，不要解释。`，示例词依次为 kettle、plants、bus、umbrella、kitchen、library、battery、sunset。真实 P 见 [craft.P.txt](frozen/craft.P.txt) 与 [support.P.txt](frozen/support.P.txt)。输入未预填“制作”或其他答案。

S 固定为 `You are Qwen, created by Alibaba Cloud. You are a helpful assistant.`。下列代码里的 `\\n` 表示一个真实 LF，不是反斜杠字符加 n：

```python
A = P
A_plus_S = S + "\\n" + P
B_empty_system = "<|im_start|>system\\n<|im_end|>\\n<|im_start|>user\\n" + P + "<|im_end|>\\n<|im_start|>assistant\\n"
B = "<|im_start|>system\\n" + S + "<|im_end|>\\n<|im_start|>user\\n" + P + "<|im_end|>\\n<|im_start|>assistant\\n"
```

A_plus_S 只有普通前置文本，没有 system 角色；B_empty_system 是空正文的 system 消息，保留所有消息边界和末尾换行。两模型各条件收到完全相同的字符串与 token 序列。P 在四种条件内逐字相同；B 仅删除 S 正文严格等于 B_empty_system。新 A/B 与两套历史记录的真实输入及 IDs 一致。

| 任务 | A | A_plus_S | B_empty_system | B |
| --- | --- | --- | --- | --- |
| craft 输入 token 数 | 178 | 194 | 191 | 207 |
| support 输入 token 数 | 177 | 193 | 190 | 206 |

直接编码冻结字符串，`add_special_tokens=False`，生成时不调用模板。输入准备时另用 Instruct 模板验证了一次展开结果，空条件显式传入 `{{"role":"system","content":""}}`。两分词器词表完全一致、完整输入解码回环一致；`<|im_start|>`、`<|im_end|>` 均保持特殊 token 身份，不重复套模板、不默认补回 S、不追加隐藏提示。详见 [input_validation.json](input_validation.json) 和 [完整输入记录](frozen/inputs.jsonl)。

统一使用 Python 3.12.13、PyTorch 2.14.0、Transformers 5.17.0；MPS、BF16、SDPA、eval、单条处理、4 线程，禁用 MPS 回退。每条先完整预填、建立新 cache，再逐 token 运行；核对 cache 长度为输入长度加已经生成的步数。每步将模型输出头的完整原始 logits 转为 float32/CPU 后取 argmax；这只保留 BF16 logits 的值，没有温度缩放或修改分布。不采样、不惩罚、不筛选候选；保存 top-2 分数只用于审查，选词仍使用全词表。

最多新增 1024 token。仅在**新生成**的 token 为本地核查的 `<|endoftext|>`（151643）或 `<|im_end|>`（151645）时结束；输入内的结束标记不触发停止。没有换行截停、首行截取、循环提前退出或去重。保留带特殊 token 的解码以及 `skip_special_tokens=True` 的可见解码，二者都显式关闭空格清理。token 数包含新生成的结束标记，不含输入。

## 旧实现与独立库解码核对

审查了历史输入构造、特殊 token 编码、输出头、cache 更新、生成切片、停止条件及 decode；详见 [旧实现审查](旧实现审查.md)。有一项历史差别需要保留：最初 longgen 程序使用过模型原有 EOS 配置，后来的统一复验才对全部条件显式使用两种 EOS。本轮统一规则下是否重现，以真实逐 token 比较为准，不能倒写成历史各程序从来相同。

每个模型各对 craft+A、craft+B 调用一次库 `model.generate`，各最多 32 个新 token，共 4 次，单独保存且不计入主分母。使用全新中性配置，同时替换库用于补空参数的 `model.generation_config`，避免模型文件的采样与惩罚默认值泄漏。实际 logits 处理器为空，库的处理后 scores 与原始 logits 逐值核对。

{table(['检查', '结果', '库新增 token', '首个分叉（0 起）', '同前缀 logits 最大绝对差', '库 scores=raw'], check_rows)}

`None` 表示未发生分叉。范围限于这些实际检查到的前缀，不等于验证了库与手写实现的所有输入或数值精度。日志保留了 top_k 在非采样模式下被忽略、max_new_tokens 优先于 max_length、min_new_tokens 优先于 min_length 的库警告；实际长度、空处理器和 raw/scores 逐值核对是判断依据，没有为清除警告重跑或改提示。

## 与两套历史输出逐 token 比较

{table(['本轮原 A/B 记录', '最早主四组', '后来统一停止规则复验'], history_rows)}

两套历史完整输入、输出 IDs、输出文本及来源文件哈希均保留在 [historical_baselines.jsonl](frozen/historical_baselines.jsonl)。所有当前记录均保存比较结果；如有差异，记录最早分叉，不选更适合叙事的一版。

## 评价与复现边界

语义评价为 **Agent 非独立初评**：已知模型与条件，没有盲评或独立人工复核；可记“不确定”。`support` 的句内用法是游走中路并协助击杀的角色/选手，`支持` 不清楚表达该角色；`助手` 接近帮助者，但是否能在该游戏语境自然对应辅助位，保留不确定。不会仅因没精确输出某个参考词就判错。逐条理由与原文证据见 [semantic_review.json](semantic_review.json)。

重复检测只查相邻的精确 token 单元，周期 1–256，至少连续完整出现三次；剔除末尾 EOS 后搜索，记录最长覆盖段、周期、重复次数、索引、原始 IDs 和原文。阴性不排除其他形式的重复；阳性也不证明无限循环或内部机制。所有完整可见输出已审阅，复制输入、继续其他例题和解释分别记录；检测不回写生成结果。

Base 的本地快照 revision 为 `d149729398750b98c0af14eb82c78cfe92750796`。Instruct 是原有本地副本，**没有记录上游不可变 revision**；本轮保存了全部权重分片 SHA256 和配置/分词器哈希来标识实物。旧记录只够核对权重大小与修改时间、配置与分词器哈希，不能声称旧轮已经保存完整权重哈希。模型权重不进入交付包。

这只是两个固定任务、固定八示例上下文、两个本地模型、MPS/BF16 贪心解码的一次配对观察；没有统计总体推断、重复种子估计或跨精度验证。四条件对照能描述 S 正文与整套消息结构的条件化影响，但结构变化还同时改变特殊 token、角色文本、分隔符、长度、位置和 assistant 起始头，不能分离某一个标记的贡献。没有内部激活实验，也不声称解释了循环维持的内部因果机制或各因素的贡献百分比。

## 证据与交付

- [16 条主结果 JSONL](main_results.jsonl)：完整输入、输入 IDs、完整生成 IDs、两种完整解码、停止及配置、模型身份、原始分数轨迹、历史比较。
- [逐条完整输入输出](完整输入输出.md) 与 [records/](records/)：每条独立的精确文本、IDs、metadata； `.txt` 和 JSONL 是逐字校验的规范来源，Markdown 围栏外的排版换行不属于原输入输出。
- [PLAN.md](PLAN.md)、[冻结配置](frozen/plan.json)、[冻结文件清单](frozen/freeze_manifest.json)、[code/](code/)、[implementation_checks/](implementation_checks/)、[logs/](logs/)；初始冻结与事后分析代码快照分开。
- [文件与协议校验](validation.json)、[analysis/](analysis/)、[正文候选案例](正文候选案例.md)。最多两组候选，只供文章选择，没有修改现有文章。
- `package_manifest.json`、`DELIVERY_VALIDATION.json` 与 ZIP 在交付阶段生成；包含文件逐项校验、凭据扫描、无权重检查、压缩后回读校验。
'''
    (ROOT / '主四组复验与交叉对照_报告.md').write_text(report, encoding='utf-8')

    transcript = ['# 16 条完整实际输入与输出', '', '所有主记录均保留；这里的 fenced block 不截断、不去重。围栏为展示增加的换行不属于原始字节，精确文本以链接的 TXT / JSONL 为准。', '']
    for key in main_order + diag_order:
        r = by_id[key]
        transcript += [f'## {key}', '', f"新增 {r['generated_token_count']} token；停止原因 `{r['stop_reason']}`；停止 token `{r['stop_token_id']}`。",
                       f"[metadata](records/{key}/metadata.json) · [精确输入](records/{key}/input.txt) · [可见输出](records/{key}/output.visible.txt) · [带特殊 token 输出](records/{key}/output.with_special_tokens.txt)", '',
                       '完整实际输入：', '', '```text\n' + r['actual_input'] + '\n```', '',
                       '完整新生成文本（保留特殊 token）：', '', '```text\n' + r['output_with_special_tokens'] + '\n```', '']
    (ROOT / '完整输入输出.md').write_text('\n'.join(transcript), encoding='utf-8')


if __name__ == '__main__':
    main()
