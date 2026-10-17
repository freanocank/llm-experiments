# 扩大数据量 SFT 队列

[English](README.md) | 中文

<!-- directory-readme: v1 -->

等待备用语料完整评分后冻结新数据，随后训练并评分从基座开始和继续 SFT 的 rank8 两组。

- [events.jsonl](events.jsonl)
- [plan.json](plan.json)
- [run_sft_expansion_queue.py](run_sft_expansion_queue.py)
- [state.json](state.json)
