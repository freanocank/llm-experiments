# 从研究问题找实验记录

[English](README.md) | 中文 · [术语选义](../README_ZH.md) / `results/`

<!-- directory-readme: v1 -->

- **分数和译文对得上吗？** [*craft*](four_questions_20260918/REPORT.md) 译成了「制作」，预先指定的两个候选都没猜中。
- **可以只改内部计算吗？** [*support* 的位置对照](position_controls_20260918/FINAL_REPORT.md)显示，在答案开头前替换能改变译词。后来的[组合替换](support_mechanism_joint_20261016/REPORT.md)继续追查哪些位置一起起作用。
- **能提前找到会变的答案吗？** [96 词实验](runner_up_20261212/README_ZH.md)中，千问有 14 句换了首词元，优先复查分差最小的 85 句能找到 13 句。

## 能从前几次回答预测下一次变化吗？（12 月）

- [paired_senses_20261212](paired_senses_20261212/README_ZH.md) 30 个名词构成 60 对语境。对照两句话的译法，先看哪些命中了对应词表，再查有没有漏掉同义词。
- [alert_shift_20261212](alert_shift_20261212/README_ZH.md) 960 次新生成里，6 次命中另一义词表，全部来自 3 句话。重复命中会夸大覆盖面。
- [alert_transfer_20261212](alert_transfer_20261212/README_ZH.md) 换 60 个新词再测。筛出的 740 次游戏提示输出中，只有 1 次命中另一义词表。
- [runner_up_20261212](runner_up_20261212/README_ZH.md) 再换 96 个新词，按首个译文词元排名前两位的分差排序。可用 7,680 次生成复算。判断是否换了词义，仍要看完整译文。


## 什么让 support 从「支持」变成了「辅助」？（10 月）

- [support_mechanism_20261016](support_mechanism_20261016/README.md) 在 Qwen2.5-7B 基础模型里固定原句，换掉示例。先看模型在两组示例下各答了什么。
- [support_mechanism_scan_20261016](support_mechanism_scan_20261016/README.md) 再测 74 个替换位置。298 条记录中包含两条重复测量的基线。
- [support_mechanism_joint_20261016](support_mechanism_joint_20261016/README.md) 同时替换多个位置。报告汇总前三批共 412 次生成，已经包含上面两批。
- [support_input_paths_20261016](support_input_paths_20261016/README.md) 用 245 次生成比较提示中不同部分的作用。
- [support_sentence_mediation_20261016](support_sentence_mediation_20261016/README.md) 把替换范围缩到原句，查看 191 次生成。
- [support_cue_mediation_20261016](support_cue_mediation_20261016/README.md) 进一步把语境词拆成几组比较，记录 219 次生成。
- [support_natural_cue_20261016](support_natural_cue_20261016/README.md) 后四批共 855 次生成，含本批 200 次。替换 roamed、mid、kills 对应位置的状态，只在一个方向上改变了译词。四批用的是同一个案例。


## 分数变了，回答也变了吗？（9 月）

- [four_questions_20260918](four_questions_20260918/README.md) 20 词初试。把两个指定候选的分数与模型实际生成的第一行放在一起看。
- [replication_20260918](replication_20260918/README.md) 五种模型与提示组合，700 条观察、240 次替换。新增了句子，沿用原来的词。
- [position_controls_20260918](position_controls_20260918/README.md) 在第 14、25 层比较两个位置，共 960 次替换。另对 80 条旧输入重测，作为对照。
- [article_factorial_20260918](article_factorial_20260918/README_ZH.md) 交叉比较两种模型版本和两种输入格式，看模型能否及时结束回答。
- [article_longgen_20260918](article_longgen_20260918/README_ZH.md) 把上限从 32 个词元放宽到 1,024 个。六个特意挑选的例子展示模型接着写了什么，发生频率要看前一项的分组统计。


## 怎样核查早期结果？

- [completion](completion/README_ZH.md) 先读修订后的报告，再查配对比较和对照条件。
- [baseline](baseline/README_ZH.md) 查替换前两个候选各得多少分。
- [logit_lens/](logit_lens/README_ZH.md) 列出各层读数和对照图实际保存的位置。
- [patching](patching/README_ZH.md) 查某次替换发生在哪一层、数值取自哪条输入、用什么做对照。
- [analysis](analysis/README_ZH.md) 将保存的生成结果与分析表对照。
- [documentation_20260917](documentation_20260917/README_ZH.md) 核对实验导读中演示程序的输出。
- [smoke](smoke/README_ZH.md) 用少量样本检查程序能否运行。
- [logs](logs/README_ZH.md) 查运行中断或报错的原因。
- [repair_20260917](repair_20260917) 按修订记录追查旧版代码和测量问题。
- [archive](archive) 回查早期 1.5B 测量，单独核对版本。
- [void](void/README_ZH.md) 查哪些旧结果已被排除，以及后来用了哪批数据。
