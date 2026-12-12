# Why does a one-word translation turn into more translation exercises?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Given *She crafted a health potion from three green herbs at camp*, Qwen2.5-7B-Instruct was asked to translate only *craft*. With eight examples in a plain prompt, it answered 制作 (make), then continued with exercises about a kettle, a bus and an umbrella until it hit the token limit. With the same task in chat format, it stopped after 制作.

## From the article to the outputs

The [WeChat article on the craft example (Chinese)](https://mp.weixin.qq.com/s/Brm3ax4ScRXyiSzznU5tYg) describes this behavior. Compare the replication’s [plain-text output](behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__A/output.visible.txt) with its [chat output, including the stop token](behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__B/output.with_special_tokens.txt). A separate article on example counts was cancelled. Its [draft and appendix](behavioral_baseline/source/README.md) remain available for reference.

## Three questions about the same behavior

| Question | Evidence | What happened |
|---|---|---|
| Does the model continue with fewer examples? | [Behavioral tests](behavioral_baseline/README.md) | For both *craft* and *support*, Instruct reached the limit with 0, 1 and 8 examples in plain text. |
| What affects the choice to stop after a word? | [State replacement](mechanism_study/README.md) | One intervention changed the next token in both directions for *craft*. The same pattern did not hold for *support*. |
| Does blocking access to repeated text stop a loop? | [History masking (Chinese)](mechanism_study/attention_history/REPORT.md) | With the history masked across all layers, all four cases left the original cycle and developed new repetitions. |

All of these tests concern two words. The many input variants and interventions provide repeated comparisons on those words. Translation quality, stopping and repetition are separate outcomes.

[Back to the repository](../README.md)
