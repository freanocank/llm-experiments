# LLM Translation Lab · 大模型翻译实验室

[English](../README.md) | 中文

<!-- directory-readme: v1 -->

同一个英文词，在游戏里和日常对话中可能有不同的意思。模型根据什么选译词？这里收录英中游戏本地化的对照实验，从替换提示中的示例，到直接干预模型内部的计算。

给定 “The monitor collected homework before the lesson began.”，只要求翻译 *monitor*。Qwen2.5-7B 在前四组提示下都答「班长」。换上两组新的游戏示例后，它分别答「监考员」和「监工」。如果只比较「班长」和「显示器」的分数，就会漏掉这两次变化。

## 四个研究方向

| 实验 | 改变什么 | 观察什么 |
|---|---|---|
| [游戏术语选义](../term-sense-interp/README_ZH.md) | 句子语境、提示示例，以及模型读取语境线索的方式 | 实际译词、候选分数和生成的第一个词元。最新一批用 60 个新词检验能否预警译词变化。 |
| [重复生成与停止](../repetition-mechanism/README_ZH.md) | 提示格式、示例数量、前馈网络激活和注意力 | 模型何时重复译文、续写或停止。行为对照与机制干预分别记录。 |
| [残差流干预](../translation_norm_intervention/README_ZH.md) | 指定词元位置上隐藏状态向量的模长或方向 | 1.5B 和 7B 模型的选词、整句翻译与后续层激活。干预效果随位置变化。 |
| [Qwen 翻译微调](../qwen-lora-translation/README_ZH.md) | 项目专用 LoRA 的训练方式、数据筛选和奖励目标 | 固定的 Seed44 检查点在 100 条挑战集的自动指标上领先 DeepSeek，在此前 300 条测试集上仍落后。 |

最新选义实验在 **740 条留出的游戏提示输出中，只有 1 条命中另一义词表**。事件太少，尚不能证明能可靠预警错译。判断译文是否正确，仍需要结合语境进行人工评审。

## 阅读与复核

各研究目录提供方案、运行记录、图表和结论边界。按批次查找可看[实验索引](docs/实验索引.md)。公开历史中的个人路径已替换，[文件指纹对照表](evidence/public-redactions.json)记录原始证据与公开副本的差异。模型权重、大型向量、私有语料导出和评阅材料留在本机，详见[附件可用性](artifacts/README.md)。

在仓库根目录运行以下命令，需要 Git 和 Python 3.10 或更新版本，无需加载模型。

```sh
python3 -B -m unittest discover -s .project/tests -v
python3 -B .project/scripts/check_repo.py
```

这些检查覆盖文件完整性、代码语法和导航。完整数值复算还需要各实验注明的依赖和输入。
