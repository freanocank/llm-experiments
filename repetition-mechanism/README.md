# Why did a one-word translation turn into a list of exercises?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

> She crafted a health potion from three green herbs at camp.

We showed Qwen2.5-7B-Instruct eight examples and asked it to translate just *craft* into Chinese. It answered 制作 (“make”). Then it started recycling our examples about a kettle, a bus and an umbrella. The program cut it off after 1,024 new tokens.

We put the same question and examples into a chat message. This time the model stopped after 制作.

## Read the example or follow the experiment

The [WeChat article in Chinese](https://mp.weixin.qq.com/s/Brm3ax4ScRXyiSzznU5tYg) tells the story of *craft*. The follow-up experiment reproduced the [plain-text answer](behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__A/output.visible.txt) and the [chat answer with its end marker](behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__B/output.with_special_tokens.txt). The [draft and appendix](behavioral_baseline/source/README.md) on example counts come from a separate article plan that was later dropped.

| Question | What we observed |
|---|---|
| [Would fewer examples help?](behavioral_baseline/analysis/README.md) | With plain text, Instruct hit the limit for both words with zero, one and eight examples. |
| [Did the assistant introduction make it stop?](behavioral_baseline/docs/README.md) | With the system message left empty, Instruct still stopped after one translation. Adding the introduction to plain text didn't stop it. |
| [Could we change the next token inside the model?](mechanism_study/README.md) | Transferring the internal state from the chat run to the plain-text run made it stop after 制作. The same intervention didn't make it stop after 支持. |
| [What kept a loop going?](mechanism_study/attention_history/runs/README.md) | Blocking access to earlier repetitions disrupted all four loops. Each answer then fell into a different pattern of repetition. |

The other word, *support*, shows how a shorter answer can lose part of the meaning. In “Their support roamed mid and set up two kills,” *support* is a player's role. In plain text the model gave 辅助位 (“support role”) and kept going. In chat it stopped immediately after 支持, a general word for “support” that misses the role.

[Behavioral experiments](behavioral_baseline/README.md) · [Experiments on internal states](mechanism_study/README.md)

[Original loop experiment in Chinese](mechanism_study/attention_history/REPORT.md) · [Repository home](../README.md)
