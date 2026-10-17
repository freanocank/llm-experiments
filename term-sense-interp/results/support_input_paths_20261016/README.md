# support 输入与信息路径：245项

2026-10-16，245/245生成完成，3480/3480项独立程序验收通过。

- [冻结设计](frozen/design.json)、[冻结输入](frozen/records.jsonl)。
- [原始记录](runs/qwen7b_base_plain/records.jsonl)、[运行身份](runs/qwen7b_base_plain/records.run.json)、[状态](status.json)。
- [路径与自然输入分析](analysis/summary.json)、[路径表](analysis/path_effects.csv)、[自然输入表](analysis/behavior.csv)。
- [独立程序验收](evidence/independent_verification.json)、[隐藏条件的Agent义项初评](evidence/sense_review.json)。
- 综合解释见[四轮续研报告](../support_natural_cue_20261016/REPORT.md)。

同长A/B的目标句与回答区完全对齐。每层锁定SDPA布尔下三角mask，仅prefill切指定注意力连接，后续生成恢复正常。三个严格隔离对照的28层区域状态与首步读数逐值一致。局部demo切边仍可能经其他demo位置转发；层段阻断显示敏感范围，不等同语义识别时间。

已知执行边界：冻结runner先保存控制行再检查，恢复时会跳过已有行。当前一次正常运行未触发失败恢复；最终独立程序重新验收控制内容，全部通过。若今后恢复这个tag，先独立复核已有控制行，或在新tag修复；后续句子中介引擎已在跳过前重新验收。
