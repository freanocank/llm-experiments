# 只换输入格式，回答会变成什么样？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

两个任务分别让模型翻译制药语境里的 *craft* 和游戏角色语境里的 *support*。我们对比 Qwen2.5-7B 的基础版（Base）和指令版（Instruct）。两批实验都逐词元保留了模型写出的内容，包括换行、额外例题和结束标记。先看[两批实验的结果](docs/行为实验总览.md)。

## 1. 改变示例数量

两个词 × 两个模型 × 两种输入格式 × 三种示例数量（0、1、8），得到 24 条回答。指令版用普通文本时，六次都达到 1,024 个新词元的上限。用聊天格式时，六次都只给一个译词就结束。基础版则会在聊天格式下抄写题目，甚至把指令也抄一遍。

- [实验输入和逐条生成](experiment/README_ZH.md) · [24 条结果简表](experiment/results_table.md) · [完整补测材料](evidence_package_20260919/README.md)
- [24 份回答逐条查阅](analysis/README_ZH.md) · [按词比较长度](figures/README_ZH.md) · [运行与核查脚本](scripts/README_ZH.md)
- [原始对照与旧稿](source/README_ZH.md) · [当时的交付记录](DELIVERY_MANIFEST.json)

## 2. 究竟是系统提示写了什么，还是消息的组织方式？

聊天模板里有一句话，告诉模型它是个乐于助人的助手。会不会是这句话让模型及时停下？

我们保留八个示例，把这句话加到普通文本开头，指令版还是会续写。反过来，在聊天格式里保留系统消息但清空正文，两道题都只答了一个词。

[复验报告](system_prompt_crossover_20260919/主四组复验与交叉对照_报告.md)记录了 16 条回答，其中 8 条沿用了第一批的输入。另有 4 次短测试专门核对程序。从[批次目录](system_prompt_crossover_20260919/README_ZH.md)可以查原件。要引用具体数字，见[引用说明](docs/README_ZH.md)。

要看「制作」之后的下一个词元是怎么变的，转到[内部状态实验](../mechanism_study/README_ZH.md)。

[返回上一级](../README_ZH.md)
