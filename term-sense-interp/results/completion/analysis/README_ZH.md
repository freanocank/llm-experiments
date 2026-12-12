# 如果把整个候选译法算进去呢？

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

给一个候选译法计分时，逐个计算每个词元在已有前文下的对数概率，再取平均。用游戏候选的均值减去日常候选的均值。先看同一术语换提示后这个差值变了多少，再对 216 个词求平均。

这项计算给事先指定的文字打分。想看实际译文，另读下面的 30 条样例。有些合理说法没有列入候选，样例里的判断仍是 AI 初评。

### 读结果，对照逐组数据

[paired_recomputed.csv](paired_recomputed.csv) · [结果解读.md](结果解读.md)

### 30 条译文与初评

[build_review.py](build_review.py) · [review30_ai_v1.csv](review30_ai_v1.csv) · [review30_ai_v1.json](review30_ai_v1.json) · [review30_ai_v1.md](review30_ai_v1.md)

### 复算程序、实际输出与校验

[recompute.py](recompute.py) · [recompute.stdout.txt](recompute.stdout.txt) · [verification.json](verification.json)
