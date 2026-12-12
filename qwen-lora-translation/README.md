# Fine-tuning Qwen on Elder Kings 2 translations

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Can a small model trained on past game translations handle new lines from the same project? We fine-tuned Qwen3.5-4B on English to Simplified Chinese translations from *Elder Kings 2* and compared its translations with DeepSeek V4.1 Flash on the same source texts.

**The ranking changed with the test set.** Seed44 scored below the ten-run DeepSeek mean on all three automatic metrics for the 300 regular items. The same checkpoint scored higher on all three for 100 deliberately difficult items. The challenge set overrepresents selected topics and difficulties, so it cannot estimate average performance on everyday work.

A [follow-up format check](reports/challenge100-format-ablation-20261012/summary.json) found extra prompt headers in 150 of 1,000 DeepSeek translations. Removing these headers reduced Seed44’s COMET lead from 0.01686 to 0.00983. Masking recognizable game markup as well reduced it to 0.00403, with all three difference intervals spanning zero. This also removes some meaning, so the check cannot isolate semantic accuracy.

## Compare systems within each set

| Test set | System | COMET | BLEU | chrF |
|---|---|---:|---:|---:|
| [Regular, 300 items in 23 groups](reports/independent-test300-20260927/summary.json) | Supervised only | 0.83373 | 46.69 | 57.73 |
| Regular | Seed44 | 0.83346 | 47.02 | 58.00 |
| Regular | DeepSeek mean of ten runs | 0.84591 | 48.85 | 59.27 |
| [Challenge, 100 items in 40 groups](reports/challenge100-20261012/summary.json) | Base Qwen | 0.82749 | 47.40 | 63.65 |
| Challenge | Supervised only | 0.85598 | 57.35 | 71.21 |
| Challenge | Seed44 | 0.86487 | 58.05 | 72.54 |
| Challenge | DeepSeek mean of ten runs | 0.84801 | 54.86 | 69.78 |

COMET estimates translation quality with a learned model. BLEU and chrF measure overlap with the existing project translation. Higher values are better for all three. Project translations may contain errors, and independent blinded review remains incomplete. The scores cannot tell us which system made fewer omissions or mistranslations. See [how scoring works](evaluation/README.md).

The regular test originally called for three training seeds. Seeds 42 and 43 each produced a repetitive output too long for COMET. We kept both outputs and withheld the COMET means for those systems. Seed44 represents a single run. The table cannot establish consistency across seeds.

## How we got Seed44

1. **Match and group the texts.** Matching by file path and key gave us 75,490 pairs. We shortlisted 12,427 prose candidates and grouped related event or story lines to reduce overlap between training and evaluation. [Inspect the splits](data/README.md).
2. **Learn from past translations.** Supervised fine-tuning (SFT) used LoRA to train small additional matrices while keeping the 4-bit Qwen base fixed. The [first run](reports/sft-2026-09-22-v2/README.md) used 1,006 examples. The comparison above uses the expanded set of 6,928. [Worked LoRA example in Chinese](docs/06-LoRA逐步教学.md).
3. **Compare translations of the same line.** Group relative policy optimization (GRPO) sampled four translations per source on 1,003 training items and adjusted the model using relative rewards. For random seed 44, scores on 200 validation items selected group 500 from four checkpoints. [Training settings](configs/grpo_half_lr_seed44_20260927.json).
4. **Test the fixed checkpoint.** The challenge test made no parameter updates. Later [preference training](reports/seed44-semantic-queue-20261014/closure.json) and [parameter averaging](reports/seed44-half-mix-queue-20261014/closure.json) did not replace it. November’s [format review](reports/replay-structure-review-20261117/README.md) and [terminology screening](runs/2026-11-17_terminology_mix_audit_01/README.md) address different questions.

We adapted GRPO from [Balal and Güngör, EAMT 2026](https://aclanthology.org/2026.eamt-1.17/). We kept their reward weights and changed the quality term to a transformation of full-text MetricX (40%). The other terms were BLEU (30%), diversity (20%) and length (10%). BLEU also influenced training, which matters when interpreting its final scores. [Design and changes in Chinese](docs/07-实验矩阵与GRPO方案.md).

## Where to look

To check the table, start with the aggregate files in the [report guide](reports/README.md). This public checkout omits original corpora, model weights and some individual translations. See the [local artifact guide](../.project/artifacts/README.md) for availability.

- [docs/](docs/README.md) — Study design, failures and results by question
- [data/](data/README.md) — Corpora and the purpose of each split
- [prompts/](prompts/README.md) — Instructions with and without project guidance
- [configs/](configs/README.md) — Training and test settings and amendments
- [evaluation/](evaluation/README.md) — Scoring and human review fields
- [reports/](reports/README.md) — Scores, incomplete comparisons and figures
- [runs/](runs/README.md) — Inputs, outputs and logs for each run
- [adapters/](adapters/README.md) — Checkpoints and their training history
- [scripts/](scripts/README.md) — Preparation, training, scoring and verification programs
- [env/](env/README.md) — Training and two scoring environments
- [resources/](resources/README.md) — Model revisions, term sources and dependency records
- [status.json](status.json) — Status by stage, recorded at different dates
- [.gitignore](.gitignore) — Files excluded from version control

## Corpus attribution and licensing

Chinese translations are credited to the **《上古之王2》 Chinese localization project and its contributors**, [ParaTranz project 5600](https://paratranz.cn/projects/5600). The [project metadata captured on 2026-09-21](resources/corpus_research_2026-09-21.json) declares **Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)**: [license summary](https://creativecommons.org/licenses/by-nc/4.0/deed.en), [full terms](https://creativecommons.org/licenses/by-nc/4.0/legalcode.en). The export was supplied by a project member. English source text comes from the locally installed [Elder Kings 2 mod](https://steamcommunity.com/sharedfiles/filedetails/?id=2887120253), version 0.20.0.0; credit remains with its respective authors and rights holders.

This experiment is intended for **noncommercial research into project-specific translation fine-tuning and evaluation**. CC licenses can cover AI training within the rights they grant; their conditions still apply. “Research” or “free of charge” alone does not establish a noncommercial purpose. See the [CC FAQ on AI and licensing](https://creativecommons.org/faq/#artificial-intelligence-and-cc-licenses).

When sharing corpus material under CC BY-NC 4.0, retain supplied creator credits, copyright/license/disclaimer notices, source and license links, and identify modifications; respect the noncommercial condition and do not add restrictions on the licensed rights. Current processing consists of YML entry extraction, file/key alignment, candidate filtering and structural checks, with original archives preserved. This experiment does not imply endorsement by the translation or mod teams.

**Future release policy:** a released LoRA adapter or merged model will carry this provenance notice, data versions and processing notes, and the base model identity and applicable license in its model card. The weight license remains undecided and depends on the actual release and applicable rights. The translation project's declaration only covers rights its licensors can grant; it does not establish permission for all underlying game/mod text. This notice does not automatically license the weights, experiment code or synthetic data under CC BY-NC 4.0, or grant commercial-use permission.
