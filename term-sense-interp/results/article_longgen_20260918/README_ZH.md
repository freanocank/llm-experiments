# 如果允许继续写，第 32 个词元之后会发生什么？

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

从早期 *craft* 和 *support* 案例中挑六条，把生成上限放宽到 1,024 个词元。模型每步选得分最高的一项，遇到自身的结束标记可以提前停下。

在普通文本下，Qwen7B 基础模型翻译 *support* 生成到第 146 个词元才结束，翻译 *craft* 时则写满上限。指令模型配聊天格式时，两次都在第 2 个词元就结束了，结束标记也算一个。可把[长度对照](../article_factorial_20260918/REPORT.md)和下面的实际回答一起看。这六例是挑出来的，无法用来估计发生率。

### 读六条完整回答

[observations.jsonl](observations.jsonl)

### 选例与生成设置

[code](code/README_ZH.md) · [frozen](frozen) · [plan.json](plan.json)

### 运行进度

[run.log](run.log) · [status.json](status.json)
