# 标记词残差模长实验——已完成

[English](README.md) | 中文

固定 Qwen2.5-1.5B-Instruct，未量化 CPU FP32：60条合成样本、1,782条设计记录、5,243次前向。全部60条干净输出符合中文短答形式代理，但形式达标不认证译义；模型仍有错误，全部保留。

先读[结果解读](analysis_v2/INTERPRETATION_ZH.md)，再看[统计与图表](analysis_v2/README_ZH.md)。缩放会改变候选偏好和部分译词；这两个留出条件没有给出稳定改善译义的证据。词形匹配不是准确率。

36条探索基线在任何干预前通过冻结的形式门槛。选条件只用探索集，随后才生成 mouse/palm/date/club 四个新词目的24条验证句。身份条件复用已标明；六例数值短测、因果前缀、缓存与重算、身份和末层对照均通过。没有训练或新权重下载。7B失败及旧“最后一词”提示的任务失败批次单独保留。

- [冻结协议](frozen/protocol.json)、[对齐样本](frozen/cases.jsonl)、[提示开发过程](frozen/prompt-development-decision.json)。
- [原始记录](results.jsonl)、[选择冻结记录](selection.json)、[任务形式准入](taskability.json)、[运行环境](runtime.json)。
- [独立数值／设计核查](independent-validation-v1.json)：PASS，19,609项检查，不是独立人工语义审核。
- [固定样例完整向量与逐层KV](../../diagnostics/2026-10-17_marked_mechanism_vectors_01/README_ZH.md)。
- [运行清单与字节哈希](run-manifest.json)。完整logit数组为已登记的本地附件。

保留analysis_v1；analysis_v2修正配色一致性并补充原始样例解读，统计量不变。准备提交属于本地审计历史；公开复核使用随批次保存的冻结代码与输入哈希。
