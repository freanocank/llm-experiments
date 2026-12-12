# 从首轮 20 个词查到 craft 的译文

[English](README.md) | 中文 · [返回上一级](../README.md)

<!-- directory-readme: v1 -->

先在准备程序里查给 *craft* 指定了哪些译法，再分别跟踪计分和生成。给定的候选是「合成」和「手艺」，模型实际生成了第三个词「制作」。[案例记录](../negative_correct_cases.json)保留了当时的分数和第一行回答。

### 构造输入

[prepare_inputs.py](prepare_inputs.py)

### 计分与生成

[run.py](run.py)
