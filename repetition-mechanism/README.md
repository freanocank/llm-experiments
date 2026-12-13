# Why did a one-word translation turn into a list of exercises?

English | [中文](README_ZH.md) · [Repository home](../README.md) · `repetition-mechanism/`

<!-- directory-readme: v1 -->

We asked Qwen2.5-7B-Instruct to translate just *craft* or *support*. Would it stop after one word? We tried each word with zero, one and eight examples.

**All six plain-text responses hit the 1,024-token limit. All six chat responses stopped after one translation.**

## Project directory

- [`behavioral_baseline/`](behavioral_baseline/README.md)  **What did the model write?** Compare the [24 answers](behavioral_baseline/analysis/README.md) from Base and Instruct across prompt formats and example counts.
- [`mechanism_study/`](mechanism_study/README.md)  **Could we make it stop?** We changed the model’s state after the first word and tried interrupting loops already in progress. All four disrupted loops gave way to new ones.

## How a bus and an umbrella followed the word “make”

> She crafted a health potion from three green herbs at camp.

We showed the model eight examples and asked it to translate just *craft* into Chinese. It answered 制作 (“make”). Then it started recycling our examples about a kettle, a bus and an umbrella. The program cut it off after 1,024 new tokens.

We put the same question and examples into a chat message. This time the model stopped after 制作.

The [WeChat article in Chinese](https://mp.weixin.qq.com/s/Brm3ax4ScRXyiSzznU5tYg) tells the story of *craft*. The follow-up experiment reproduced the [plain-text answer](behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__A/output.visible.txt) and the [chat answer with its end marker](behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__B/output.with_special_tokens.txt). The [draft and appendix](behavioral_baseline/source/README.md) on example counts come from a separate article plan that was later dropped.

## Which changes made it stop?

| Question | What we observed |
|---|---|
| [Would fewer examples help?](behavioral_baseline/analysis/README.md) | With plain text, Instruct hit the limit for both words with zero, one and eight examples. |
| [Did the assistant introduction make it stop?](behavioral_baseline/docs/README.md) | With the system message left empty, Instruct still stopped after one translation. Adding the introduction to plain text didn't stop it. |
| [Could we change the next token inside the model?](mechanism_study/README.md) | Transferring the internal state from the chat run to the plain-text run made it stop after 制作. The same intervention didn't make it stop after 支持. |
| [What kept a loop going?](mechanism_study/attention_history/runs/README.md) | Blocking access to earlier repetitions disrupted all four loops. Each answer then fell into a different pattern of repetition. |

The other word, *support*, shows how a shorter answer can lose part of the meaning. In “Their support roamed mid and set up two kills,” *support* is a player's role. In plain text the model gave 辅助位 (“support role”) and kept going. In chat it stopped immediately after 支持, a general word for “support” that misses the role.

[Original loop experiment in Chinese](mechanism_study/attention_history/REPORT.md)
