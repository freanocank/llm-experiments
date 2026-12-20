# Experiments by research question

[Repository overview](../../README.md) · [中文实验索引](实验索引.md)

Each of the six projects brings several experiments together. A single run can support more than one article, and one article can draw on several runs. The sections below link each question to its evidence. The last section pairs published WeChat articles with the relevant experiments.

## Data and code

Each row links one result on the homepage to the records behind it and the code used to check it.

| Project | What to inspect | How to check it |
|---|---|---|
| Repetition | [24 answers and their lengths](../../repetition-mechanism/behavioral_baseline/analysis/README.md) | [Count tokens and repeated text](../../repetition-mechanism/behavioral_baseline/experiment/analyze.py) |
| Word sense | [Translations after each vector swap](../../term-sense-interp/results/position_controls_20260918/patch_outcomes.csv) | [Compare the two positions](../../term-sense-interp/results/position_controls_20260918/analyze.py) |
| Fine-tuning | [300 regular items](../../qwen-lora-translation/reports/independent-test300-20260927/summary.json) and [100 hard items](../../qwen-lora-translation/reports/challenge100-20261012/summary.json) | [Recalculate the ten-run means](../../qwen-lora-translation/reports/README.md#recalculate-the-comparisons-from-the-published-scores) |
| Vector scaling | [Translations before and after scaling](../../translation_norm_intervention/extension_reports/2026-10-17/selected-case-review.csv) | [Summarize the changes](../../translation_norm_intervention/extension_reports/2026-10-17/summarize.py) |
| NetHack | [First moves in 24 rooms](../../nethack-agent-interp/runs/2026-12-12_nle_confirm_09/outputs/results.md) | [Count direction changes](../../nethack-agent-interp/runs/2026-12-12_nle_confirm_09/inputs/score.py) |

[Full file catalog (plain text, 2.35 MB)](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/.project/docs/file-catalog.md) · [GitHub file page](file-catalog.md) · Search by filename or run ID.
| Selection | [Matched and observed rates](../../selector-bias/summary.json) | [Check the question-mark comparison](../../selector-bias/test_analysis.py) · [Follow-up controls](../../selector-bias/factors/README.md) |

## Local agent timing

[Context compaction and prefix caching](agent-compaction-20261215/README.md) covers 73 timing records and a follow-up with two audit tasks. The [offline checks](agent-compaction-20261215/isolated-20261215/README.md) compare predicted waits with completed sessions and record two stopped runs.

## Two questions from one run

The [NetHack direction experiment](../../nethack-agent-interp/runs/2026-12-12_qwen35_4b_cues_01/README.md) recorded 80 decisions on eight maps. Two comparisons use different parts of the same run.

- **Do correct directions help? (32 decisions)** The agent chose the open square on five of eight maps with the map alone and on all eight with a correct direction label. The other 16 trials used an unknown label, a simplified map or a label alone.
- **What if the label contradicts the map? (48 decisions)** We tried three wrong directions on each map, placing each label before and after the map. The agent followed the wrong label in all 48 conflicts.

The [decision log](../../nethack-agent-interp/runs/2026-12-12_qwen35_4b_cues_01/outputs/decisions.jsonl) contains both sets of trials. [Drafts 2 and 3](../../nethack-agent-interp/reports/README.md) each use one set, with the same eight maps in both.

## 1 · Why keep writing after one translation?

In a later replication, the [plain-text response](../../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__A/output.visible.txt) and [chat response](../../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__B/output.with_special_tokens.txt) both began with 制作 (*make*). The chat response ended there. The plain response went on to translate *kettle*, *bus* and *umbrella*. The extra words came from the examples in the prompt.

[Compare all 24 responses](../../repetition-mechanism/behavioral_baseline/analysis/README.md). The study used two words, two model variants, two prompt formats and three different numbers of examples. The [next experiment](../../repetition-mechanism/mechanism_study/analysis/README.md) gives the model the answer up front. What does it write next?

[Related article in Chinese](https://mp.weixin.qq.com/s/Brm3ax4ScRXyiSzznU5tYg)

## 2 · What changes the translation of *support*?

*Their support roamed mid and set up two kills.* The model translated *support* as 支持 (*assistance*) or 辅助 (*a player role*), depending on the examples. We then kept the prompt fixed and copied internal values from one run to another. Seven rounds of experiments follow this one sentence.

Start with the [English account of the word-sense experiments](../../term-sense-interp/results/README.md). The original Chinese reports cover [which examples mattered](../../term-sense-interp/results/support_mechanism_20261016/README.md), [what happened when several values changed together](../../term-sense-interp/results/support_mechanism_joint_20261016/README.md) and [which words in the sentence mattered](../../term-sense-interp/results/support_natural_cue_20261016/README.md).

### Can the second choice tell us which translations will change?

A comparison of two handpicked translations for *craft* missed the word the model actually produced. A [later study of 96 nouns](../../term-sense-interp/results/runner_up_20261212/README.md) took the top two candidates from the model itself. See how often a small gap between their scores preceded a change in the first token.

[Related article in Chinese](https://mp.weixin.qq.com/s/AVt4BvhKmAWiXCQspMEFkA)

## 3 · Does the same fine-tuned translator win on both tests?

Seed44 scored below the average of ten DeepSeek runs on [300 test passages](../../qwen-lora-translation/reports/independent-test300-20260927/README_ZH.md) and above it on [100 deliberately difficult examples](../../qwen-lora-translation/reports/challenge100-20261012/README_ZH.md). COMET, BLEU and chrF all showed the same reversal. Both score tables are in Chinese. The [English guide](../../qwen-lora-translation/docs/README.md) explains how the tests differ.

Two runs can flag the same number of passages for different reasons. In a [formatting check](../../qwen-lora-translation/reports/replay-structure-review-20261117/README.md), each of two training runs triggered warnings on six of 500 texts. Only four texts triggered warnings in both runs.

## 4 · Does restoring the original answer fix a translation?

When asked for the fruit *date*, one model answered 葡萄 (*grape*). Restoring an internal vector could bring that answer back. The [seven runs](../../translation_norm_intervention/runs/README.md) show how the researchers settled on a prompt. The [follow-ups](../../translation_norm_intervention/extension_reports/2026-10-17/README.md) compare translating a single word with translating the whole sentence. The 1,620 records come from repeated tests on 60 sentences.

## 5 · Will the NetHack agent reach the right square?

The [six early questions](../../nethack-agent-interp/reports/README.md) include the direction experiment above. In the [twelve studies in the game engine](../../nethack-agent-interp/runs/README.md), we could also check where the agent ended up. Start with studies 9–12. An intervention changed some first moves, but it produced no arrivals in 48 two-step attempts in study 11.

## Reading the records

A run marked `complete` finished executing. A `PASS` tells you which checks succeeded, such as matching file hashes or reproducing a table. For questions about translation quality, look for the criteria and the people or metrics that judged the translations.

[Public files and verification](公开范围.md) · [Local-only artifacts](../artifacts/README.md) · [Experiment registry](../experiments.json)

## Published WeChat articles and related experiments

Both articles are in Chinese. The links include follow-up experiments on the same examples.

| Article | Experiment | Follow-up |
|---|---|---|
| [Why did a translation of *craft* lead to buses and umbrellas?](https://mp.weixin.qq.com/s/Brm3ax4ScRXyiSzznU5tYg) | [The 24 responses](../../repetition-mechanism/behavioral_baseline/analysis/README.md) | [Chat format and system instructions](../../repetition-mechanism/behavioral_baseline/docs/README.md) |
| [Can you change a translation while keeping the prompt fixed?](https://mp.weixin.qq.com/s/AVt4BvhKmAWiXCQspMEFkA) | [Changing the state before the answer](../../term-sense-interp/results/position_controls_20260918/README.md) | [Seven studies of the same sentence](../../term-sense-interp/results/README.md) |
