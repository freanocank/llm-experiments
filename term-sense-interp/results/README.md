# How to check a finding

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

To follow one example, start with [craft](four_questions_20260918/REPORT.md). The model generated 制作, which was missing from the two words being scored. For a change in the generated answer itself, follow [support](support_mechanism_joint_20261016/REPORT.md).

## Can earlier answers predict a change? · December

- [paired_senses_20261212](paired_senses_20261212/README.md) Compare two contexts for each sense contrast across 60 pairs. Matching the reference list leaves some synonyms uncounted.
- [alert_shift_20261212](alert_shift_20261212/README.md) Six hits on the competing list among 960 generations came from just three sentences.
- [alert_transfer_20261212](alert_transfer_20261212/README.md) Try the rule on 60 new terms. Only one of the 740 selected game-prompt outputs matched the competing list.
- [runner_up_20261212](runner_up_20261212/README.md) Rank sentences by the gap between the two leading first translation tokens. Check 7,680 generations on 96 new words. A changed token alone cannot establish a meaning change.


## What moved support from 支持 to 辅助? · October

- [support_mechanism_20261016](support_mechanism_20261016/README.md) Compare example sets for the same sentence in Qwen2.5-7B Base. Start with the two baseline answers.
- [support_mechanism_scan_20261016](support_mechanism_scan_20261016/README.md) Test 74 more places to copy a state between prompts. The 298 records include two repeated baselines.
- [support_mechanism_joint_20261016](support_mechanism_joint_20261016/README.md) Replace several states together. The report covers the first 412 generations, including both preceding batches.
- [support_input_paths_20261016](support_input_paths_20261016/README.md) Trace which parts of the prompt matter in 245 runs.
- [support_sentence_mediation_20261016](support_sentence_mediation_20261016/README.md) Narrow the intervention to the sentence in 191 runs.
- [support_cue_mediation_20261016](support_cue_mediation_20261016/README.md) Separate groups of context words in 219 runs.
- [support_natural_cue_20261016](support_natural_cue_20261016/README.md) Read the combined report for the last four batches (855 generations including these 200). Copying states at roamed, mid and kills changed the answer in one direction only. This is still one sentence.


## Does a different score lead to a different answer? · September

- [four_questions_20260918](four_questions_20260918/README.md) Read the 20-term pilot. Check the two candidates against the generated first line.
- [replication_20260918](replication_20260918/README.md) Five model and prompt combinations, 700 observations and 240 replacements. Extra sentences reuse the same terms.
- [position_controls_20260918](position_controls_20260918/README.md) Compare two positions at layers 14 and 25 in 960 replacements. The 80 baselines repeat earlier inputs.
- [article_factorial_20260918](article_factorial_20260918/README.md) Cross two model variants with two input formats to examine how often generation stops.
- [article_longgen_20260918](article_longgen_20260918/README.md) Raise the limit from 32 to 1,024 tokens for six examples. These examples cannot estimate frequency.


## Where did the earlier numbers come from?

- [completion](completion/README.md) Start with the corrected analysis, then inspect paired comparisons and controls.
- [baseline](baseline/README.md) Check candidate scores before any intervention.
- [patching](patching/README.md) Find the layer, donor and comparison for a particular replacement.
- [analysis](analysis/README.md) Compare the saved generations with calculations derived from them.
- [documentation_20260917](documentation_20260917/README.md) Trace examples in the walkthrough to their recorded outputs.
- [smoke](smoke/README.md) Small runs that checked the implementation.
- [logs](logs/README.md) Look up execution errors and incomplete runs.
- [repair_20260917](repair_20260917) Compare earlier code and measurements with the fixes.
- [archive](archive) Recover older 1.5B measurements separately from later runs.
- [void](void/README.md) Check why a run was excluded before quoting any of its numbers.
