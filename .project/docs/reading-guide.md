# Find an experiment by article or question

[Repository overview](../../README.md) · [中文实验索引](实验索引.md) · [File catalog](file-catalog.md)

The repository has **five research projects**. Each directory follows a question through several experiments. An article might tell the story of one unexpected answer, while several studies revisit the same example to find out why it happened.

## Start with a WeChat article

Both articles are in Chinese. The links below take you to the examples and the English summaries of the research.

### [Why did a translation of *craft* lead to buses and umbrellas?](https://mp.weixin.qq.com/s/Brm3ax4ScRXyiSzznU5tYg)

In a later replication, the [plain-text response](../../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__A/output.visible.txt) and [chat response](../../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__B/output.with_special_tokens.txt) both began with 制作 (*make*). The chat response ended there. The plain response went on to translate *kettle*, *bus* and *umbrella*. The extra words came from the examples in the prompt.

[Compare all 24 responses](../../repetition-mechanism/behavioral_baseline/analysis/README.md). The study used two words, two model variants, two prompt formats and three different numbers of examples. The [next experiment](../../repetition-mechanism/mechanism_study/analysis/README.md) gives the model the answer up front. What does it write next?

### [Can you change a translation while keeping the prompt fixed?](https://mp.weixin.qq.com/s/AVt4BvhKmAWiXCQspMEFkA)

*Their support roamed mid and set up two kills.* The model translated *support* as 支持 (*assistance*) or 辅助 (*a player role*), depending on the examples. Researchers then kept the words on the screen fixed and copied internal values from one run to another. Seven rounds of experiments follow this one sentence.

Start with the [English account of the word-sense experiments](../../term-sense-interp/results/README.md). The original Chinese reports cover [which examples mattered](../../term-sense-interp/results/support_mechanism_20261016/README.md), [what happened when several values changed together](../../term-sense-interp/results/support_mechanism_joint_20261016/README.md) and [which words in the sentence mattered](../../term-sense-interp/results/support_natural_cue_20261016/README.md).

## Follow a result into another experiment

### Can the second choice tell us which translations will change?

A comparison of two handpicked translations for *craft* missed the word the model actually produced. A [later study of 96 nouns](../../term-sense-interp/results/runner_up_20261212/README.md) took the top two candidates from the model itself. See how often a small gap between their scores preceded a change in the first token.

### Does the same fine-tuned translator win on both tests?

Seed44 scored below the average of ten DeepSeek runs on [300 test passages](../../qwen-lora-translation/reports/independent-test300-20260927/README_ZH.md) and above it on [100 deliberately difficult examples](../../qwen-lora-translation/reports/challenge100-20261012/README_ZH.md). COMET, BLEU and chrF all showed the same reversal. Both score tables are in Chinese. The [English guide](../../qwen-lora-translation/docs/README.md) explains how the tests differ.

Two runs can flag the same number of passages for different reasons. In a [formatting check](../../qwen-lora-translation/reports/replay-structure-review-20261117/README.md), each of two training runs triggered warnings on six of 500 texts. Only four texts triggered warnings in both runs.

### Does restoring the original answer fix a translation?

When asked for the fruit *date*, one model answered 葡萄 (*grape*). Restoring an internal vector could bring that answer back. The [seven runs](../../translation_norm_intervention/runs/README.md) show how the researchers settled on a prompt. The [follow-ups](../../translation_norm_intervention/extension_reports/2026-10-17/README.md) compare translating a single word with translating the whole sentence. The 1,620 records come from repeated tests on 60 sentences.

### Will the NetHack agent reach the right square?

Two of the [six early questions](../../nethack-agent-interp/reports/README.md) use the same 80 decisions. One asks whether correct direction labels help. The other asks what happens when a label contradicts the map. The [twelve studies in the game engine](../../nethack-agent-interp/runs/README.md) have their own numbering. Start with studies 9–12 to follow a direction from its score to the agent’s first move and finally to the square it reaches.

## Reading the records

A run marked `complete` finished executing. A `PASS` tells you which checks succeeded, such as matching file hashes or reproducing a table. For questions about translation quality, look for the criteria and the people or metrics that judged the translations.

[Public files and verification](公开范围.md) · [Local-only artifacts](../artifacts/README.md) · [Experiment registry](../experiments.json)
