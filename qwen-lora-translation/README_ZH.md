# 用《上古之王 2》的历史译文微调千问

[English](README.md) | 中文

<!-- directory-readme: v1 -->

拿《上古之王 2》过去的简体中文译文训练千问，再给它一批没见过的英文台词和游戏说明，它能译得多好？我们让 Qwen3.5-4B 和 DeepSeek V4.1 Flash 翻译了两批原文。

**在 300 条常规文本上，千问三项得分都低于 DeepSeek。换成 100 条特意挑出的难例，排名反了过来。** 两次用的都是同一版千问，下文按训练时的随机种子称它为 Seed44。DeepSeek 的成绩取十轮平均。

难题上的分差，有一部分和输出格式有关。我们[回看 DeepSeek 的 1,000 份译文](reports/challenge100-format-ablation-20261012/summary.json)，发现其中 150 份连提示词里的表头也抄了下来。只删掉多余的表头，千问在 COMET 上的领先幅度就从 0.01686 缩小到 0.00983。再把原文、参考和译文里能识别的游戏标记一起去掉，分差只剩 0.00403，三项指标的差值区间都包含零。游戏标记本身也传达含义，所以最后这一步只能用来观察分数对格式有多敏感。

## 两批英译中的得分

| 测试集 | 模型 | COMET | BLEU | chrF |
|---|---|---:|---:|---:|
| [常规，300 条、23 组](reports/independent-test300-20260927/README_ZH.md) | 仅监督微调 | 0.83373 | 46.69 | 57.73 |
| 常规 | Seed44 | 0.83346 | 47.02 | 58.00 |
| 常规 | DeepSeek 十轮均值 | 0.84591 | 48.85 | 59.27 |
| [挑战，100 条、40 组](reports/challenge100-20261012/README_ZH.md) | 千问原版 | 0.82749 | 47.40 | 63.65 |
| 挑战 | 仅监督微调 | 0.85598 | 57.35 | 71.21 |
| 挑战 | Seed44 | 0.86487 | 58.05 | 72.54 |
| 挑战 | DeepSeek 十轮均值 | 0.84801 | 54.86 | 69.78 |

COMET 用评分模型估计译文质量，BLEU 和 chrF 衡量译文与项目参考译文有多相似。三项都是越高越好。挑战集专挑难句，日常翻译中各类句子的比例会有不同。项目原译也有疑点，哪一版漏译、错译更少，还要等[独立人工盲评](evaluation/README_ZH.md)。

常规测试还测了另外两版千问。用随机种子 42 和 43 训练的模型各有一条译文出现了大量重复，长到 COMET 读不完。两份译文都保留了，这两组的 COMET 均值因此留空。表中列的是种子 44 这一次训练的成绩。

## 从历史译文到 Seed44

1. **配对和分组。** 按文件路径和键名配对英中文本，从 75,490 对里初筛出 12,427 条正文候选。同一事件的标题、正文和选项尽量划到同一组，以免相似的句子一半拿来训练、一半拿来考试。[分组方法](data/README_ZH.md)
2. **监督微调（SFT）。** 保持 4 位量化的千问底座不变，用 LoRA 训练额外的小矩阵，让模型学习已有译文。首轮用 [1,006 条](reports/sft-2026-09-22-v2/README_ZH.md)。表中的模型用扩充后的 6,928 条训练。[从一条译文理解 LoRA](docs/06-LoRA逐步教学.md)
3. **比较同一句的不同译法（GRPO）。** 用 1,003 条英文训练，每条生成四版译文，根据四版得分的高低调整模型。训练途中保存了四个版本。用另外 200 条验证题比较后，我们选中了 Seed44 处理完第 500 组时的版本。[查看训练参数](configs/grpo_half_lr_seed44_20260927.json)
4. **选好模型再看挑战题。** 从头到尾用同一套参数。后来又试了[语义偏好训练](reports/seed44-semantic-queue-20261014/closure.json)和[参数平均](reports/seed44-half-mix-queue-20261014/closure.json)，最后仍保留 Seed44。11 月的[格式复核](reports/replay-structure-review-20261117/README_ZH.md)和[术语筛查](runs/2026-11-17_terminology_mix_audit_01/README_ZH.md)分别检查了格式标记和多义词的用法。

GRPO 参考 Balal 和 Güngör 的 [EAMT 2026 论文](https://aclanthology.org/2026.eamt-1.17/)。我们保留了论文的四项奖励权重，质量项改用完整译文的 MetricX 分数换算（40%），其余为 BLEU（30%）、多样性（20%）和长度（10%）。因此 BLEU 既影响训练，也用于最终评分。[原方案与改动](docs/07-实验矩阵与GRPO方案.md)

## 实验材料

[报告索引](reports/README_ZH.md)附有复算上表的 Python 示例。原始语料、模型权重和部分逐条译文[只保存在本机](../.project/artifacts/README.md)。

- [docs/](docs/README_ZH.md) — 按研究问题找设计、故障记录和结果
- [data/](data/README_ZH.md) — 核对语料来源和每次切分的用途
- [prompts/](prompts/README_ZH.md) — 比较直接翻译和附带项目资料的指令
- [configs/](configs/README_ZH.md) — 核对训练参数、测试条件及其修订
- [evaluation/](evaluation/README_ZH.md) — 阅读自动指标和人工评审字段
- [reports/](reports/README_ZH.md) — 核对汇总数值、失败情况和图表
- [runs/](runs/README_ZH.md) — 按批次追溯输入、输出和日志
- [adapters/](adapters/README_ZH.md) — 追溯训练过程中保存的模型版本
- [scripts/](scripts/README_ZH.md) — 查找数据处理、训练、评分与复核程序
- [env/](env/README_ZH.md) — 区分训练环境与两个评分环境
- [resources/](resources/README_ZH.md) — 核对模型版本、术语来源和依赖记录
- [status.json](status.json) — 各阶段状态记录，阅读时留意记录日期
- [.gitignore](.gitignore) — 查看哪些本地文件不进仓库

## 语料署名与许可声明

中文译文来源及署名：**《上古之王2》中文翻译项目及其贡献者**，[ParaTranz 项目 5600](https://paratranz.cn/projects/5600)。[2026-09-21 保存的项目元数据](resources/corpus_research_2026-09-21.json)声明采用 **知识共享署名—非商业性使用 4.0 国际许可（CC BY-NC 4.0）**，见[许可摘要](https://creativecommons.org/licenses/by-nc/4.0/deed.en)和[完整条款](https://creativecommons.org/licenses/by-nc/4.0/legalcode.en)。导出包由项目成员提供。英文原文取自本机安装的 [Elder Kings 2 模组](https://steamcommunity.com/sharedfiles/filedetails/?id=2887120253) 0.20.0.0 版，相应署名与权利归原作者及各自权利人。

本实验拟用于**非商业的项目翻译微调与评测研究**。CC 许可在其授予的权利范围内也可覆盖 AI 训练，但仍须遵守许可条件；仅标注“研究用途”或免费提供，并不自动构成非商业使用。参见 [CC 官方 AI 许可 FAQ](https://creativecommons.org/faq/#artificial-intelligence-and-cc-licenses)。

依据 CC BY-NC 4.0 分享语料时，应保留来源提供的作者署名、版权／许可／免责声明及来源与许可链接，注明修改，遵守非商业条件，不对已授予的权利附加限制。目前加工包括：提取 YML 词条、按文件路径及 key 对齐、候选筛选和结构检查；原始包保留。本实验不代表翻译项目或模组团队对模型及实验结论的认可。

**后续发布约定：**若发布 LoRA adapter 或合并模型，将在模型卡中附上本来源说明、数据版本与加工记录，以及基座模型名称和适用许可。权重的发布许可尚未指定，需结合实际发布内容及相关权利确定。翻译项目的许可只覆盖其许可方有权授予的部分，不能据此认定所有游戏／模组原文均已获授权；本说明也不会自动将权重、实验代码或合成数据统一改为 CC BY-NC 4.0，或授予商用许可。
