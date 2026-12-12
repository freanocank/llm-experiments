# 为什么只问一个词，模型却又出了一串翻译题？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

> She crafted a health potion from three green herbs at camp.

我们先给 Qwen2.5-7B-Instruct 看八道例题，再让它只翻译这句话里的 *craft*。它答「制作」。接着，它又把前面几道例题里的水壶、公交车和雨伞写了出来，一直写到程序截断输出。

把同样的题目放进聊天消息，它答完「制作」就停了。

## 从公众号文章找到实验

[《Prompt 里只让模型翻译“craft”，为何给出译文后，模型又生成了“公交车”“雨伞”？》](https://mp.weixin.qq.com/s/Brm3ax4ScRXyiSzznU5tYg)

复验时保存了两份原文，可以直接对照[普通文本下的回答](behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__A/output.visible.txt)和[聊天格式下的回答](behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__B/output.with_special_tokens.txt)。原计划单独写一篇讨论示例数量，后来取消了。[旧稿和附录](behavioral_baseline/source/README_ZH.md)仍供查证。

## 同一现象，三个问题

| 想弄清什么 | 在哪里看 | 这次观察到了什么 |
|---|---|---|
| 少给示例，模型还会续写吗？ | [行为实验](behavioral_baseline/README_ZH.md) | 在 *craft* 和 *support* 两道题上，Instruct 用普通文本时，给 0、1、8 个示例都写到了上限。 |
| 译完后为什么没停？ | [译词末尾的状态替换](mechanism_study/README_ZH.md) | 把聊天时的内部状态换给普通文本，模型写完「制作」就停了。换成 *support*，同样的操作没能让它立刻停下。 |
| 已经在重复时，阻止模型回看有用吗？ | [历史屏蔽实验](mechanism_study/attention_history/REPORT.md) | 在所有层屏蔽循环历史后，四个案例都偏离了旧循环，但随后都出现了新的重复。 |

两道题里，*support* 更能说明为什么要把选词和停止分开看。句子里说的是游戏中的辅助角色。模型用普通文本答「辅助位」后又写了一大段，改成聊天格式倒是立刻停了，却只答了「支持」。

[返回仓库首页](../.project/README_ZH.md)
