# ace 的分差恢复了 100%，为什么日常译法还领先？

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

给 Qwen2.5-7B 看 *ace* 的两种用法。把游戏候选的首个译文词元分数减去日常候选的，日常句得到 −9.03125，游戏句得到 −4.125。保留日常句提示，在第 25 层计算完、准备回答的位置，换入模型读游戏句时算出的那组数值。

[记录显示](ace_walkthrough.stdout.txt)，替换后的分差恰好是 −4.125。它向上移动了 4.90625，走完了两种语境之间的全部差距，所以叫「恢复 100%」。数值仍为负，日常候选仍领先。要判断译得对不对，还得看真正生成的回答。

## 换成其他词，效果也一样吗？

替换记录原有 220 个词。为与逐层分析比较，按相同规则再去掉 4 个，剩 216 个。在 7B 的第 25 层，把改动幅度控制在相近范围内，同词游戏状态使分差平均上升 5.121，换成另一个词的方向上升 3.690，随机方向上升 0.485。216 个词里，有 146 个词的同词效果更大。其他词也能造成明显变化，所以这组数字还分不开通用游戏语境与单个术语知识。

[完整报告](研究目的与机制证据.md)还查了一种看似矛盾的情况。7B 在中间某层偏向游戏候选，到最后又转向日常候选。这种变化在游戏句里占 161/216，在日常句里反而更常见，达到 186/216。用这条曲线来识别「知道游戏义却没用上」，会把很多日常用法也算进去。

### 复核 ace 的算式

[ace_case.csv](ace_case.csv) · [ace_walkthrough.py](ace_walkthrough.py) · [ace_walkthrough.stdout.txt](ace_walkthrough.stdout.txt)

### 报告与图表

[figures](figures/README_ZH.md) · [研究目的与机制证据.md](研究目的与机制证据.md)

### 未替换时，逐层读到了什么

[early_late_signs.csv](early_late_signs.csv) · [final_output_contrasts.csv](final_output_contrasts.csv) · [lens_conditions.csv](lens_conditions.csv) · [lens_contrasts.csv](lens_contrasts.csv) · [lens_per_term.csv](lens_per_term.csv)

### 同一个词在不同对照下的变化

[patch_contrasts.csv](patch_contrasts.csv) · [patch_modes.csv](patch_modes.csv) · [patch_per_term.csv](patch_per_term.csv) · [sensitivity.csv](sensitivity.csv)

### 分析程序、绘图程序与输出

[analyze.py](analyze.py) · [analyze.stdout.txt](analyze.stdout.txt) · [build_report.py](build_report.py) · [plot.py](plot.py) · [plot.stderr.txt](plot.stderr.txt) · [plot.stdout.txt](plot.stdout.txt)

### 核验记录和旧稿

[document_before](document_before/README.md) · [document_changes.json](document_changes.json) · [figures_manifest.json](figures_manifest.json) · [final_validation.json](final_validation.json) · [verification.json](verification.json)
