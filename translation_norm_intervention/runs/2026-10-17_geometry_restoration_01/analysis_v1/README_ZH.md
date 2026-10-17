[English](README.md) | 中文

# 模长与方向恢复（1.5B）

本批完成60条合成样本、1068条设计记录；独立设计／数值核查24020项通过。

| 条件 | 分组 | 输出变化 | 首token KL均值 |
|---|---|---:|---:|
| readout_n15_direction，L3 × 2.0 | 沿用验证词 | 7/24 | 0.488083 |
| readout_n15_direction，L7 × 0.5 | 沿用验证词 | 8/24 | 0.136212 |
| readout_n15_full，L3 × 2.0 | 沿用验证词 | 7/24 | 0.488567 |
| readout_n15_full，L7 × 0.5 | 沿用验证词 | 8/24 | 0.136134 |
| readout_n15_none，L3 × 2.0 | 沿用验证词 | 7/24 | 0.500618 |
| readout_n15_none，L7 × 0.5 | 沿用验证词 | 8/24 | 0.14175 |
| readout_n15_norm，L3 × 2.0 | 沿用验证词 | 7/24 | 0.500991 |
| readout_n15_norm，L7 × 0.5 | 沿用验证词 | 8/24 | 0.141664 |
| source_n3_direction，L3 × 2.0 | 沿用验证词 | 6/24 | 0.506867 |
| source_n3_full，L3 × 2.0 | 沿用验证词 | 0/24 | 6.87767e-12 |
| source_n3_none，L3 × 2.0 | 沿用验证词 | 7/24 | 0.500618 |
| source_n3_norm，L3 × 2.0 | 沿用验证词 | 2/24 | 0.00569773 |
| source_n7_direction，L7 × 0.5 | 沿用验证词 | 6/24 | 0.107547 |
| source_n7_full，L7 × 0.5 | 沿用验证词 | 0/24 | 8.93172e-12 |
| source_n7_none，L7 × 0.5 | 沿用验证词 | 8/24 | 0.14175 |
| source_n7_norm，L7 × 0.5 | 沿用验证词 | 4/24 | 0.0470134 |

![对照](comparison.png)

沿用已暴露的样本，不是新的独立测试集；未开展独立人工语义认证。输出文字改变和首token分布改变不等于质量提升。整句任务不使用词级候选首词评分；词形匹配只作辅助。恢复实验的最终读出对照只恢复首token读出，不恢复所有历史KV；局部恢复也不证明方向只编码词义。

[逐条输出与空白人工评价列](all-output-review.csv) · [分条件统计](condition-summary.csv) · [按词汇总](per-lemma.csv) · [变化输出](changed-outputs.json) · [独立核查](../independent-audit.json)
