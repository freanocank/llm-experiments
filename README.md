# LLM Experiments

English | [中文](.project/README_ZH.md)

<!-- directory-readme: v1 -->

What changes a language model’s answer? These experiments vary the input, intervene on internal activations, or fine-tune the model. Each study documents what changed, what was measured and where the evidence falls short.

## Research questions

| Question | What varies | What we measure |
|---|---|---|
| [When does a model repeat itself or stop?](repetition-mechanism/README.md) | Prompt structure, number of examples, feed-forward activations and attention | Generated token sequences, repetition and stopping behavior |
| [How do internal representations affect the next token?](translation_norm_intervention/README.md) | The length or direction of a residual-stream vector at a chosen layer and token position | Candidate scores, generated text and activations in later layers |
| [How does context change word choice?](term-sense-interp/README.md) | Sentence context, demonstrations and access to specific cues | First-token scores, complete answers and changes under unseen prompts |
| [Do fine-tuning gains carry over to another test set?](qwen-lora-translation/README.md) | LoRA training data, supervised fine-tuning and reward objectives | Automatic scores on separate evaluation sets and comparisons with a fixed checkpoint |

## Current test case

The current studies use English-to-Chinese game localization to test these questions. A model can change its answer even when its two expected choices keep the same ranking. For *monitor* in a classroom sentence, Qwen2.5-7B switched from 班长 (class monitor) to 监考员 (invigilator) or 监工 (overseer) after the examples changed. Comparing only 班长 and 显示器 (display) missed both answers. The [context study](term-sense-interp/README.md) includes the prompts, scores and generated text.

## Evidence and verification

Start with a study above or browse the [experiment index](.project/docs/实验索引.md) in Chinese. Each study keeps its own protocols, run records, analyses and limitations. The [public evidence guide](.project/docs/公开范围.md) explains redactions and [which attachments are available](.project/artifacts/README.md).

With Git and Python 3.10 or later, run these checks from the repository root.

```sh
python3 -B -m unittest discover -s .project/tests -v
python3 -B .project/scripts/check_repo.py
```

The checks cover file integrity, Python syntax and navigation without loading models. Reproducing numerical results may require additional data, model weights or saved activations.
