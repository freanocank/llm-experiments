# How scores, internal states and translation choices fit together

English | [中文](README_ZH.md) · [Word sense](../README.md) / `results/`

<!-- directory-readme: v1 -->

- **Did the scores predict the translation?** For [*craft*](four_questions_20260918/REPORT.md), the model wrote 制作 (*make*). Neither of the two candidates we scored matched.
- **Can an internal change alter the word?** For [*support*](position_controls_20260918/README.md), replacing a vector just before the answer changed the translation. Replacing it on the line naming the word did not.
- **Which answers might change next?** In the [96-noun study](runner_up_20261212/README.md), checking the 85 closest calls found 13 of 14 sentences where Qwen’s first token changed.

The [English walkthrough](../docs/README.md) shows how to calculate the scores and gives three commands for checking the saved results. Many of the original September and October reports are in Chinese. The December studies also have English summaries.

## September · What did the model write?

### A score can improve while the answer gets worse

In the [20-term pilot](four_questions_20260918/README.md), Qwen2.5-7B Base produced 80 observations and 54 responses to internal changes. We compared the first token of a proposed game translation with the first token of an everyday one. Among the 17 original game sentences where the everyday candidate was ahead, an AI reviewer judged four first lines plausible, 12 unsuitable and one uncertain.

- [*Craft*](four_questions_20260918/REPORT.md) was a false alarm. The model wrote 制作 (“make”), which fits a sentence about brewing a potion. We had only scored 合成 (“combine”) and 手艺 (“skill”).
- *Kite* went the other way. After we copied in a state from a different word, the game candidate gained 0.6875 points relative to the everyday candidate. The model changed a plausible 风筝 (“kite”, drawing an opponent along) to 眩晕 (“stun”).

The [follow-up across five settings](replication_20260918/README.md) kept the same 20 terms and added two game sentences per term. That gave 700 observations and 240 interventions. All five settings reproduced the *craft* discrepancy. Compare [the first lines for *support*](replication_20260918/runs/README.md) across the five runs.

### The position matters

In the [position experiment](position_controls_20260918/README.md), we repeated 80 earlier inputs to save vectors and ran 960 interventions at blocks 14 and 25. For *support*, Qwen2.5-7B Base went from 支持 (“help”) to 辅助 (“the support player”) when we copied a vector from either of two other game sentences at the answer position after block 25. The other six combinations of source, layer and position left 支持 intact. *Support* was the only eligible error for this repair test.

### Stopping after one line is a separate skill

The [four-way comparison](article_factorial_20260918/README.md) crossed Base and Instruct with plain text and chat formatting. With Instruct, the number of answers that continued onto another line fell from 118 of 120 to 6 of 120 with chat formatting. Yet the preliminary count of first lines that fit the intended sense also fell, from 61 to 51. In [six selected examples](article_longgen_20260918/README.md) we raised the limit from 32 tokens to 1,024 to see how long the model would keep writing.

## October · Why did *support* change?

> Their **support** roamed mid and set up two kills.

### Four new examples, then two

With eight everyday examples, Qwen2.5-7B Base wrote 支持. Replacing the last four examples with *heal*, *cooldown*, *mana* and *armor* changed its answer to 辅助. Neither prompt supplied the answer to *support*.

The [first 52 responses](support_mechanism_20261016/README.md) tested which examples and internal changes mattered. A [wider search](support_mechanism_scan_20261016/README.md) tested 74 additional places in the computation, producing 298 records including two repeated baselines. Another [62 responses](support_mechanism_joint_20261016/README.md) tested changes at several places together. The [combined report](support_mechanism_joint_20261016/REPORT.md) covers all 412.

### Which words in the sentence carried the effect?

For the next tests it was enough to replace *kitchen* and *library* with *heal* and *cooldown*. Both prompts were 177 tokens long. The sentence and answer positions lined up exactly. The next four batches produced 855 responses on this same case.

| What changed | Responses | Why it mattered |
|---|---:|---|
| [How the sentence could use the examples](support_input_paths_20261016/README.md) | 245 | Blocking the sentence’s access to the examples made the model revert to 支持. |
| [Which part of the sentence supplied the states](support_sentence_mediation_20261016/README.md) | 191 | Restoring the states at *support* alone did not bring back 辅助. |
| [Which groups of words were restored](support_cue_mediation_20261016/README.md) | 219 | With access still blocked, restoring states at *roamed*, *mid* and *kills* across layers brought back 辅助. Restoring the state at *two* was optional. |
| [A single layer with normal access to the prompt](support_natural_cue_20261016/README.md) | 200 | Swapping the states at those three words changed the answer in one direction. |

In the [last experiment](support_natural_cue_20261016/REPORT.md), *roamed* occupied two tokens, so we changed four positions together. We tried each layer separately. Copying from the everyday-example run into the game-example run turned 辅助 into 支持 at **13 of 28 layers**. Copying in the opposite direction produced 辅助 at **none of the 28**. Of 112 random changes of similar size, one produced 支持. The [layer table](support_natural_cue_20261016/analysis/natural_cue_layers.csv) includes a tie in the two candidate scores at layer 6 and another in that one random switch. These counts describe different interventions on one sentence.

## December · Which answers are likely to change next?

We moved from one sentence to new vocabulary and two base models, Qwen2.5-7B and Yi-1.5-9B. The first three studies used reference lists for each sense. A match means the generated text appears on a list. A reviewer might accept additional synonyms.

1. **[Do examples help distinguish senses?](paired_senses_20261212/README.md)** We wrote two pairs of contrasting contexts per noun for 30 nouns. The 60 pairs appeared with two sets of examples, giving 120 comparisons per model. After two everyday examples were replaced with game examples, the number of pairs in which both answers matched their respective lists rose from 69 to 78 for Qwen and 57 to 65 for Yi.
2. **[Can a score warn us before a word changes?](alert_shift_20261212/README.md)** The models produced 960 new responses. We checked two new sets of game examples on 152 eligible model–sentence combinations. Six answers matched the list for the other sense. They came from just three sentences, one each for *race*, *server* and *gear*.
3. **[Does the warning work on 60 new words?](alert_transfer_20261212/README.md)** This study added 3,840 responses. Only one of 740 eligible answers under new game examples matched the competing list. Using the full history of score gaps and using only the latest gap both found that one case, leaving little evidence to choose between the methods.
4. **[What if we let the model choose both candidates?](runner_up_20261212/README.md)** The next study used 96 new nouns, four sentences per noun, ten example sets and two models, for 7,680 responses. We kept sentences with four identical initial translations and the same clear winner for the first translation token. We ranked those sentences by the average gap between first and second place across the whole vocabulary, smallest gap first.

Why try the whole vocabulary? In the preceding [*monitor* example](alert_transfer_20261212/研究报告.md), the sentence concerned a student collecting homework. The preset candidates were 班长 (“class monitor”) and 显示器 (“display”). In all four early prompts the runner-up was actually 监, a token that can begin several different words. When it took the lead on two later prompts, Qwen wrote 监考员 (“exam proctor”) and 监工 (“foreman”). The two preset candidates would have missed both alternatives.

| Model | Initially stable sentences | Smallest-gap quarter | Changed first token under at least one of three new game prompts | Changes found in that quarter |
|---|---:|---:|---:|---:|
| Qwen2.5-7B | 339 | 85 | 14 | 13 |
| Yi-1.5-9B | 315 | 79 | 39 | 28 |

Using only the fourth prompt to rank the sentences found 13 changes for Qwen and 26 for Yi. A changed opening can signal a different sense or simply a different wording. The [sentence table](runner_up_20261212/outcomes.csv) and [reproduction instructions](runner_up_20261212/REPLICATION.md) let you check the ranking. The study measured stability. Reviewers have yet to rate these translations for quality.

## Where to find the earlier measurements

| If you want to… | Open |
|---|---|
| Trace a number in the walkthrough to its prompt and output | [Teaching examples](documentation_20260917/README.md) |
| Compare scores before and after a change | [Original scores](baseline/README.md) and [replacement records by term](patching/README.md) |
| Find layer scores and plots | [`logit_lens/`](logit_lens/README.md) points to the tables and figures stored with the original runs. |
| Check which measurements were corrected | [Revised analysis](completion/README.md) and [earlier calculations](analysis/README.md) |
| Investigate a failed or incomplete run | [Small test runs](smoke/README.md) and [execution logs](logs/README.md) |
| Identify a superseded file | [Repair records](repair_20260917), [older 1.5B measurements](archive) and [exclusion reasons](void/README.md) |
