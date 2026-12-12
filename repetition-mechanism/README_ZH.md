# 为什么只问一个词，模型却又出了一串翻译题？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

把 *She crafted a health potion from three green herbs at camp.* 交给 Qwen2.5-7B-Instruct，只要求翻译 *craft*。同样给八个示例，模型在普通文本后先答「制作」，然后把水壶、公交车、雨伞等例题又写了出来，直到生成上限。换成聊天格式，它答完「制作」就停了。

## 从公众号文章找到实验

[《Prompt 里只让模型翻译“craft”，为何给出译文后，模型又生成了“公交车”“雨伞”？》](https://mp.weixin.qq.com/s/Brm3ax4ScRXyiSzznU5tYg)

要看文中这种现象怎么发生，先对照[普通文本下的回答](behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__A/output.visible.txt)和[聊天格式下的回答](behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__B/output.with_special_tokens.txt)。这两份记录来自复验。关于示例数量的独立文章已取消，[旧稿和附录](behavioral_baseline/source/README_ZH.md)仍供查证。

## 同一现象，三个问题

| 想弄清什么 | 在哪里看 | 这次观察到了什么 |
|---|---|---|
| 少给示例，模型还会续写吗？ | [行为实验](behavioral_baseline/README_ZH.md) | 在 *craft* 和 *support* 两道题上，Instruct 用普通文本时，给 0、1、8 个示例都写到了上限。 |
| 译完后为什么没停？ | [译词末尾的状态替换](mechanism_study/README_ZH.md) | 一次内部状态替换改变了 *craft* 后的下一步。*support* 没有出现相同的双向变化。 |
| 已经在重复时，阻止模型回看有用吗？ | [历史屏蔽实验](mechanism_study/attention_history/REPORT.md) | 在所有层屏蔽循环历史后，四个案例都偏离了旧循环，但随后都出现了新的重复。 |

这批研究一直围绕两个词。多换一次输入、一次干预或一套程序，增加的是对照次数。判断结果时要分清三个问题，译词合不合适、模型有没有停、输出有没有重复。

[返回仓库首页](../.project/README_ZH.md)
