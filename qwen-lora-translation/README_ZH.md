# 千问项目翻译微调实验

[English](README.md) | 中文

**2026-10-17 现状：**固定 Seed44 已完成[100 条挑战集对照](reports/challenge100-20261012/README_ZH.md)：COMET 0.86487／BLEU 58.05／chrF 72.54，在这组题目上领先 DeepSeek 十轮均值；此前 300 条对照仍落后。不据此主张全面胜出，独立人工语义评价尚未完成。

SFT、MetricX GRPO 和后续控制实验按批次归档。[后续语义优化](reports/seed44-semantic-queue-20261014/closure.json)未晋升，保留 Seed44 作为比较模型。现状见[结构化状态](status.json)和[报告目录](reports/README_ZH.md)。阅读或维护仓库不会启动训练。下方方法说明和有日期的设计记录保留了较早阶段。

<!-- directory-readme: v1 -->

研究问题：**一个已经过后训练的千问模型，学习某个游戏项目的历史译文后，能否更好地翻译该项目的新文本？** 语言方向为英译简体中文。

**2026-09-22 已完成首轮真实语料 SFT。** 使用 Qwen3.5-4B MLX 4-bit 和现有 MLX-VLM 0.7.1，1,006条真实文本训练一遍。选中第1,006步，验证交叉熵从1.61814降至1.34422；适配器新模型重载通过，基座权重未变。见[训练结果](reports/sft-2026-09-22-v2/README_ZH.md)和[简短训练记录](docs/08-训练记录.md)。随后完成原版／SFT／DeepSeek Flash三组200条验证集对照：[结果与逐条样例](reports/validation-2026-09-22-v2/README_ZH.md)。COMET为0.8168／0.8294／0.8466，BLEU为37.00／41.67／46.35；valid参与过checkpoint选择，只作开发预览。正式test尚未运行，GRPO进度见上方执行记录。训练复用已有环境，评分另建隔离环境并在用户同意后准备COMET。所有本地组保持同一4-bit基座，不预设量化无损。

**本轮只使用《上古之王2》的真实项目语料。** 早前370条合成数据仅保留存档，不用于本轮训练、验证、测试、挑战题、项目外对照或共享项目资料。

**已记录六个系统×两种资料条件，共 12 个评测条件：**千问原版、SFT、SFT＋GRPO（无／有多样性奖励）、直接 GRPO、DeepSeek V4.1 Flash；各自比较不提供／提供同一份项目资料。所有条件都必须报告 COMET 和 BLEU，中文 corpus BLEU 使用 SacreBLEU 的 `zh` 分词，共享冻结的测试集及参考译文。详见[实验矩阵与 GRPO 方案](docs/07-实验矩阵与GRPO方案.md)和[评测约定](evaluation/README_ZH.md)。对照结构已记录，真实分集已冻结；SFT已执行；共享资料包已冻结但尚未生成对应译文；GRPO继续执行，正式测试尚未进行。

本实验的翻译 GRPO 方法参考 Balal 与 Güngör 的 EAMT 2026 论文 [Diversity-Aware Literary Machine Translation with Multi-Reward Policy Optimization](https://aclanthology.org/2026.eamt-1.17/)。直接 GRPO 是我们新增的对照；本实验属于任务改编，不宣称完整复现。算法原始出处与改动在矩阵文档中另有说明。原论文完整奖励为 COMET 0.4、BLEU 0.3、多样性 0.2、长度 0.1；当前v5将质量项统一改为完整文本MetricX映射，系数不变且不搜索权重。关闭多样性的C/F不重分配该权重。MetricX与COMET不等价；BLEU仍参与奖励，整体质量提升还须结合独立人工盲评证据。

真实语料方案以**同一项目、不同事件／剧情组**为主。用户的中文包已与本机《上古之王 2》英文配对：75,490 条路径＋键名直接匹配，初筛 12,427 条正文候选。最新入口：[标注与分集结果](reports/curation-2026-09-22/README_ZH.md)：SFT 1,006条、GRPO 1,003条、验证200条、普通测试300条、挑战100条，已完成规则筛选和分组导出。原文译文未改写，语义正确性及历史源文版本对应关系仍未认证。配对报告中的早期合成 control 提案已停用，以当前真实语料配置为准；跨游戏只作为后续可选扩展。

## 语料署名与许可声明

中文译文来源及署名：**《上古之王2》中文翻译项目及其贡献者**，[ParaTranz 项目 5600](https://paratranz.cn/projects/5600)。[2026-09-21 保存的项目元数据](resources/corpus_research_2026-09-21.json)声明采用 **知识共享署名—非商业性使用 4.0 国际许可（CC BY-NC 4.0）**，见[许可摘要](https://creativecommons.org/licenses/by-nc/4.0/deed.en)和[完整条款](https://creativecommons.org/licenses/by-nc/4.0/legalcode.en)。导出包由项目成员提供。英文原文取自本机安装的 [Elder Kings 2 模组](https://steamcommunity.com/sharedfiles/filedetails/?id=2887120253) 0.20.0.0 版，相应署名与权利归原作者及各自权利人。

本实验拟用于**非商业的项目翻译微调与评测研究**。CC 许可在其授予的权利范围内也可覆盖 AI 训练，但仍须遵守许可条件；仅标注“研究用途”或免费提供，并不自动构成非商业使用。参见 [CC 官方 AI 许可 FAQ](https://creativecommons.org/faq/#artificial-intelligence-and-cc-licenses)。

依据 CC BY-NC 4.0 分享语料时，应保留来源提供的作者署名、版权／许可／免责声明及来源与许可链接，注明修改，遵守非商业条件，不对已授予的权利附加限制。目前加工包括：提取 YML 词条、按文件路径及 key 对齐、候选筛选和结构检查；原始包保留。本实验不代表翻译项目或模组团队对模型及实验结论的认可。

**后续发布约定：**若发布 LoRA adapter 或合并模型，将在模型卡中附上本来源说明、数据版本与加工记录，以及基座模型名称和适用许可。权重的发布许可尚未指定，需结合实际发布内容及相关权利确定。翻译项目的许可只覆盖其许可方有权授予的部分，不能据此认定所有游戏／模组原文均已获授权；本说明也不会自动将权重、实验代码或合成数据统一改为 CC BY-NC 4.0，或授予商用许可。

## 阅读顺序与目录

想先理解训练怎么发生，可以看[LoRA逐步教学](docs/06-LoRA逐步教学.md)：用真实语料说明分词、损失、梯度和适配器保存；其中训练代码是未执行的教学伪代码。

按这个顺序看即可：

1. [实验矩阵与 GRPO 方案](docs/07-实验矩阵与GRPO方案.md)：六个系统、四轮问题、奖励候选与论文来源；[真实语料方案](docs/05-真实语料与项目内测试.md)说明如何按事件／剧情组分集。
2. [标注与分集结果](reports/curation-2026-09-22/README_ZH.md)：查看实际数据、字段用途、处理方法与未核实项；本地微调前后自比，再与 DeepSeek V4.1 Flash 比较，早期合成 control 提案已停用。
3. [素材与下载清单](docs/02-素材与下载清单.md)：已有模型、缺哪些工具、各模型大小、是否需要下载。
4. [实验设计](docs/01-实验设计.md)与[操作顺序](docs/03-操作顺序.md)：对照原则和下一步。

| 目录／文件 | 放什么 |
|---|---|
| [docs/](docs/README_ZH.md) | 实验设计、素材清单和执行顺序 |
| [configs/](configs/README_ZH.md) | 实验／LoRA／评测提案，以及输入字段规范 |
| [prompts/](prompts/README_ZH.md) | 翻译提示词与思考模式开关草案 |
| [data/](data/README_ZH.md) | 本轮真实项目候选；历史合成数据与格式示例仅存档 |
| [env/](env/README_ZH.md) | 训练环境说明、独立评分环境和版本锁定 |
| [resources/](resources/README_ZH.md) | 公开下载元数据；本机盘点保存位置 |
| [scripts/](scripts/README_ZH.md) | 数据准备、SFT、三组生成、评分和图表；GRPO完整文本MetricX训练与独立COMET评测 |
| [adapters/](adapters/README_ZH.md) | 已保存的短测／正式适配器、配置与选择记录 |
| [runs/](runs/README_ZH.md) | 逐批保存的原始输出、冻结输入、日志及失败记录 |
| [evaluation/](evaluation/README_ZH.md) | 必报指标、评分约定与人工 A/B 盲评字段规范 |
| [reports/](reports/README_ZH.md) | 数据处理报告、SFT统计和文章图表 |
| [status.json](status.json) | 准备、运行、评分分别处于什么状态 |
| [.gitignore](.gitignore) | 本地环境、checkpoint 与项目原始素材的忽略规则 |
| [README.md](README.md) | 英文入口 |

首轮准备：**已选定的 4B＋MLX 训练工具＋COMET-DA＋SacreBLEU＋真实项目数据**；API 对照为 DeepSeek V4.1 Flash。COMET 主权重约 2.32 GB，配套文件和 Python 依赖另计；XCOMET-XL 暂缓。

在本目录执行 `python3 scripts/preflight.py` 可重新盘点本机文件。它不联网、不调用模型；文件存在不能替代训练成功或质量提升的证据。GRPO 修订运行器的50条完整短测与独立重载已验证，现有 SFT 依赖提案不代表已有可用的 GRPO 环境。

**工作入口：**[Excel实验记录与译文评价](reports/workbook-2026-09-22/README_ZH.md)，含200条并排译文、可填写评价、训练日志与可编辑图表。按用户追加要求，新增[纯SFT轮数对照](docs/09-纯SFT轮数对照.md)：已完成的B为第1轮，另比较2／3／4轮。原GRPO对照初始化不变。
