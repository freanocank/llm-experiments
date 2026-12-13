# 只换输入格式，回答会变成什么样？

[English](README.md) | 中文 · [重复生成](../README_ZH.md) / `behavioral_baseline/`

<!-- directory-readme: v1 -->

**同样两道题，格式一换，回答的长度也变了。** 让 Qwen2.5-7B-Instruct 只翻译 *craft* 或 *support*。给 0、1、8 个示例，普通文本下六次都写满 1,024 个词元，聊天格式下六次都只答一个词。

## 两批实验怎么查

- **第一批，24 条回答。** 先看 [`analysis/`](analysis/README_ZH.md) 的逐条对照和 [`figures/`](figures/README_ZH.md) 的长度图。原始输入与输出在 [`experiment/`](experiment/README_ZH.md)，另有[结果简表](experiment/results_table.md)。
- **第二批，16 条回答。** [`system_prompt_crossover_20260919/`](system_prompt_crossover_20260919/README_ZH.md) 交叉比较消息格式和系统提示正文。其中 8 条沿用第一批输入。
- **原稿与复核。** [`docs/`](docs/README_ZH.md) 收录[行为总览](docs/行为实验总览.md)和引用说明。[`source/`](source/README_ZH.md) 存放旧稿，[`scripts/`](scripts/README_ZH.md) 保存核查脚本。另见 [`evidence_package_20260919/`](evidence_package_20260919/README.md) 和[交付清单](DELIVERY_MANIFEST.json)。

## 基础版也会这样吗？

第一批同时测了基础版和指令版。两个词、两种模型、两种格式、三种示例数量，合计 24 条。基础版有时会在聊天格式下抄写题目，甚至把指令也抄一遍。

## 是系统提示里的那句话让模型停下来的吗？

聊天模板里有一句话，告诉模型它是个乐于助人的助手。保留八个示例，把这句话加到普通文本开头，指令版还是会续写。在聊天格式里保留系统消息但清空正文，两道题都只答了一个词。

[复验报告](system_prompt_crossover_20260919/主四组复验与交叉对照_报告.md)另列了 4 次核对程序的短测试。

要看「制作」之后的下一个词元是怎么变的，转到[内部状态实验](../mechanism_study/README_ZH.md)。
