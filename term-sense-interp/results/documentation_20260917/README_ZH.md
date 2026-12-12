# 读分数时，模型正在看哪一个位置？

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

把 [ace 的完整提示](ace_full_prompt.txt)和[实际打印的词元](hidden_state_demo.stdout.txt)放在一起看。0.5B 模型把输入拆成 178 个词元，从 0 开始编号。单列的 ace 在第 171 号位置，最后一个冒号在第 177 号位置。要看模型接下来准备写什么，读冒号位置的输出分数。

模型有 24 层，每层都为每个位置算出 896 个数。演示挑几层，各打印前 6 个数。下一个词元得分最高的是「射」。只看到这一个词元，还不知道模型会把整个词译成什么。这个演示使用的模型也比正式比较中的 7B 和 14B 小。

### 原始提示、内部状态和候选分数

[ace_full_prompt.txt](ace_full_prompt.txt) · [hidden_state_demo.json](hidden_state_demo.json) · [hidden_state_demo.stderr.txt](hidden_state_demo.stderr.txt) · [hidden_state_demo.stdout.txt](hidden_state_demo.stdout.txt) · [token_scores_20260918.json](token_scores_20260918.json)

### 导读如何整理和核对

[build_guide.py](build_guide.py) · [final_validation.json](final_validation.json) · [migration.json](migration.json) · [organize.py](organize.py) · [protected_before.json](protected_before.json)
