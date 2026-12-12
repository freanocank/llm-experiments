# Find an experiment by article or question

[Repository overview](../../README.md) · [中文实验索引](实验索引.md) · [File catalog](file-catalog.md)

The five directories group related questions. A single article can draw on several runs. The same model responses may also appear in a later study that asks a different question.

## Two published WeChat articles in Chinese

| Article | Follow the evidence |
|---|---|
| [Why did a translation of craft lead to buses and umbrellas?](https://mp.weixin.qq.com/s/Brm3ax4ScRXyiSzznU5tYg) | Compare a later replication of the [plain prompt](../../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__A/output.visible.txt) with the [chat version](../../repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919/records/instruct__craft__B/output.with_special_tokens.txt). Both start with the same translation. Only one stops there. |
| [Can changing intermediate values change a translation without changing the prompt?](https://mp.weixin.qq.com/s/AVt4BvhKmAWiXCQspMEFkA) | Follow *support* from the [initial example](../../term-sense-interp/results/support_mechanism_20261016/README.md) to [joint replacements](../../term-sense-interp/results/support_mechanism_joint_20261016/README.md) and [context words](../../term-sense-interp/results/support_natural_cue_20261016/README.md). Seven runs investigate one example. |

## Five research questions

| Question | Start here | What a count means |
|---|---|---|
| Why does the model keep writing? | [24 responses](../../repetition-mechanism/behavioral_baseline/analysis/README.md) · [What happens after a fixed answer](../../repetition-mechanism/mechanism_study/analysis/README.md) | The first study changes settings on two words. Breaking a loop can lead to another loop. Check how generation ends. |
| Does the model prefer a third translation? | [Early word-sense tests](../../term-sense-interp/results/README.md) · [First-token stability](../../term-sense-interp/results/runner_up_20261212/README.md) | A two-candidate comparison can miss a synonym. Inspect the generated text alongside the score. |
| Does the fine-tuned model keep its lead? | [300 regular examples, Chinese](../../qwen-lora-translation/reports/independent-test300-20260927/README_ZH.md) · [100 challenge examples, Chinese](../../qwen-lora-translation/reports/challenge100-20261012/README_ZH.md) · [Research notes](../../qwen-lora-translation/docs/README.md) | Seed44 scored below the ten-run DeepSeek average on all three metrics in the first set and above it in the second. Keep the test sets separate. |
| Does reversing an intervention fix a translation? | [Seven attempts](../../translation_norm_intervention/runs/README.md) · [Word and sentence comparisons](../../translation_norm_intervention/extension_reports/2026-10-17/README.md) | The 1,620 follow-up records use 60 sentences. Restoring an answer can bring back a mistake. |
| Does a correct first move get the agent to its goal? | [Six early questions](../../nethack-agent-interp/reports/README.md) · [Twelve engine studies](../../nethack-agent-interp/runs/README.md) | Early questions 2 and 3 share 80 decisions. The engine studies have separate numbers and distinguish first moves from arrivals. |

## Check the evidence

A run marked `complete` finished execution. A `PASS` covers the named checks, which may verify file hashes or arithmetic. Look for independent human ratings before drawing conclusions about translation quality.

[Public files and verification](公开范围.md) · [Local-only artifacts](../artifacts/README.md) · [Experiment registry](../experiments.json)
