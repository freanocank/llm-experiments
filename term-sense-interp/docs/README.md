# Follow one translation from prompt to answer

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The [September walkthrough](实验导读.md) is in Chinese. Follow *ace* through the prompt and the model, then try *craft* to see where a two-word comparison breaks down.

1. **What did the model see?** Compare the [full prompt](../results/documentation_20260917/ace_full_prompt.txt) with section 1.2. Locate the examples, the sentence, the term on its own line and the blank for the answer.
2. **Where was the score read?** Section 2 and the [saved examples](附件/README.md) compare scores at the term and at the end of the prompt. Only the latter position immediately precedes the first translation token.
3. **What did the model write?** In section 3, the score for 合成 was below 手艺, but the model wrote 制作. In sections 4.5–4.7, compare the generated first line before and after an intervention.

Use [methods](参考/README.md) to check definitions, [earlier drafts](历史/README.md) to trace a change, and the [study index](../results/README.md) for the October and December experiments.
