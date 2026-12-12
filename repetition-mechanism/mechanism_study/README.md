# Why did the model keep writing after 制作?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The [behavioral study](../behavioral_baseline/README.md) saved 24 answers to two translation questions. We used those cases to ask whether we could change the next token after a translation and whether we could break a loop once it had started. The later 16 system-message comparisons were separate.

## At the end of the translation

Fix the answer prefix to 制作 or 支持 and inspect the next token. Reading out predictions at successive layers shows where the two formats differ. To test whether a difference can change the output, we also transferred the internal state at the last position from one format to the other, separately after blocks 7, 14, 21 and 25.

For Instruct with *craft* and eight examples, swapping the state after block 25 changed the decision in both directions.

| Receiving input | State from | Probability of ending next | What happened |
|---|---|---|---|
| Plain text | Chat | 0.0871% → 99.2854% | Stopped immediately |
| Chat | Plain text | 99.9987% → 0.0070% | Added 或 and 手工制作 on separate lines, then stopped |

The reverse swap delayed stopping by a few tokens. It did not induce a loop. The same two-way change was absent for *support*. The [first report](REPORT.md) discusses the other sites. The [table of 288 trials](analysis/patch_results.csv) includes 48 self-swaps and 144 random controls. The [comparison across words](analysis/README.md) also shows where the effect failed to appear.

## Once a loop has started

| Test | Observation | Details |
|---|---|---|
| Vary the number of previous repetitions in seven short loops | In five cases, the mean token probability for the next cycle fell at least once as the count rose | [History and probabilities](analysis/README.md) |
| Suppress selected units in the feed-forward network | One of six candidate interventions broke the old pattern. None produced an end token. Some random controls were poorly matched in strength | [Unit selection and precision audit](neuron_pilot/README.md) |
| Block attention to repeated history at every layer | All four cases soon left the old pattern and developed new repetitions | [Layer groups](attention_history/runs/README.md) · [Archive](attention_history/README.md) · [Report](attention_history/REPORT.md) · [Selected heads only](attention_history/head_followup/README.md) |

## Check the first study

- Start with the [plan](PLAN.md) and [methods](docs/README.md). See the [reading notes](references/README.md), [review of original outputs](behavior_audit.jsonl) and [source manifest](source_manifest.json) for background and case selection.
- [Frozen files](frozen/) retain the versions used at the time. The [code guide](code/README.md) explains each step. The input path in `code/common.py` was adjusted when the directories moved.
- Trace [individual runs](runs/README.md) to [tables](analysis/README.md) and [figures](figures/README.md). The [supporting checks](support/README.md), [validation](validation.json), [delivery manifest](delivery_manifest.json) and [completion record](COMPLETION.json) cover the first study. Each follow-up has its own records.

[Back to the parent guide](../README.md)
