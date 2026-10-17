# 四问补实验

2026-09-18首轮计算已完成：**Qwen2.5-7B Base，80条观察、54条内部替换。** 先读[结果报告](REPORT.md)。语义判断为Agent非盲辅助初评，独立人工复核与Instruct复验尚未完成。

研究问题与限制见[四问方案](../../docs/参考/四问补实验方案.md)。冻结20词、每词4种输入，首轮80条观察；先配对同一次运行的候选分数和完整译文，再对有合格供体的样本做干预。

| 材料 | 文件 |
|---|---|
| 四问结果与边界 | [REPORT.md](REPORT.md) |
| 完成状态 | [观察](observations.status.json)、[内部替换](patches.status.json) |
| 运行日志 | [observations.log](observations.log) |
| 冻结输入 | [frozen/observations.jsonl](frozen/observations.jsonl) |
| 选词说明与示例构成 | [frozen/selection.json](frozen/selection.json) |
| 预先写下的语义判分说明 | [frozen/rubric.json](frozen/rubric.json) |
| 同次分数与逐token输出 | [observations.jsonl](observations.jsonl) |
| 内部替换与完整输出 | [patches.jsonl](patches.jsonl) |
| 负分而首行合理的案例 | [negative_correct_cases.json](negative_correct_cases.json) |
| 保存数据的一致性验证 | [validation.json](validation.json) |
| 运行身份 | [observations.run.json](observations.run.json) |
| 计分与自替换检查 | [observations.checks.json](observations.checks.json) |
| 运行程序 | [code/run.py](code/run.py) |

这批词是探索性选取，不是随机总体样本；flank、kite、stack有已知标签重叠风险，单列诊断。评分标准由Agent拟定，语义判断须明确标为辅助初评或独立人工复核，不能冒充盲审结果。

两次模型运行均已结束，观察与内部替换分别耗时约180秒、112秒，不含准备和复核。所有60条游戏观察及54条干预输出在首行后都有额外续写，首行语义合理不等于整个回答格式合格。原数据与旧研究结果保持独立；技术小检查另存，不并入80条观察的统计。
