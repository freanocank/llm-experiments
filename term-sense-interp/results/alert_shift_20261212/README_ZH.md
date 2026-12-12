# 译词不变时的分差能否预警

[English](README.md) | 中文

<!-- directory-readme: v1 -->

[研究报告](研究报告.md) · [可筛选的译词对照](译词预警实验.html)

两款基础模型各 480 条新生成。入选 152 组，来自 85 句。两套游戏示例在同样三句上命中另一义词表，无法据此认定预警有效。未做新一轮人工判定。

## 输入和结果

- [运行前方案](protocol.md)、[新示例](packs.txt)、[输入准备](prepare.py)、[贪心生成](generate.py)与[本地锁定清单](lock.json)。复用相邻目录中的旧题、模型定义与解码器。
- Qwen 的[旧分数和入选记录](qwen_features.jsonl)、[新输入](qwen_inputs.jsonl)、[输出目录](qwen_run01/README_ZH.md)、[进度日志](qwen_run01.log)。
- Yi 的[旧分数和入选记录](yi_features.jsonl)、[新输入](yi_inputs.jsonl)、[输出目录](yi_run01/README_ZH.md)、[进度日志](yi_run01.log)。
- [逐项对照](outcomes.csv)、[主分析](estimates.json)、[分组区间](supplement.json)与[运行和校验清单](run-manifest.json)。表中 baseline、updated 表示风险方向的 −M、−P，页面显示 M、P。
- [逐条校验](validate.py)、[分析](analyze.py)、[分组补算](supplement.py)、[独立复算](crosscheck.py)、[对照页生成器](explorer.py)及[模板](viewer.html.in)。

## 复核

在本目录运行。前两行只依赖 Python 标准库。后两行用项目环境，分析依赖 NumPy，最后一行额外使用本地分词器。不会重新推理或替换已有结果。重新开展实验请另建批次和运行目录。

```sh
python3 -B crosscheck.py
python3 -B explorer.py
../../.venv/bin/python -B analyze.py && ../../.venv/bin/python -B supplement.py
../../.venv/bin/python -B validate.py
```

[返回批次目录](../README_ZH.md)
