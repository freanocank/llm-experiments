# Fine-tuning Qwen on translations from Elder Kings 2

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We fine-tuned Qwen3.5-4B on English game text paired with its Simplified Chinese translation. How well would it handle new dialogue and instructions from the same game? We asked Qwen and DeepSeek V4.1 Flash to translate two sets of passages from *Elder Kings 2*.

**Qwen trailed DeepSeek on all three metrics for 300 regular test items. The ranking reversed on 100 deliberately difficult items.** We used the same Qwen checkpoint for both tests. We call it Seed44 after the random seed used in training. DeepSeek scores are averages over ten runs on each set.

## How formatting affected the challenge scores

A [closer look at the challenge translations](reports/challenge100-format-ablation-20261012/summary.json) revealed that DeepSeek had copied headings from the prompt into 150 of its 1,000 translations. Removing just those headings narrowed Qwen’s lead on COMET from 0.01686 to 0.00983.

When we also stripped recognizable game markup from the sources, references and outputs, the gap fell to 0.00403. The intervals for the differences on all three metrics now included zero. Some markup carries meaning, so this last comparison tells us how sensitive the scores are to text processing. It cannot isolate translation accuracy.

## Scores on the original outputs

| Test set | System | COMET | BLEU | chrF |
|---|---|---:|---:|---:|
| [Regular, 300 items in 23 groups](reports/independent-test300-20260927/summary.json) | Qwen after supervised fine-tuning | 0.83373 | 46.69 | 57.73 |
| Regular | Seed44 | 0.83346 | 47.02 | 58.00 |
| Regular | DeepSeek, ten-run mean | 0.84591 | 48.85 | 59.27 |
| [Challenge, 100 items in 40 groups](reports/challenge100-20261012/summary.json) | Qwen before project training | 0.82749 | 47.40 | 63.65 |
| Challenge | Qwen after supervised fine-tuning | 0.85598 | 57.35 | 71.21 |
| Challenge | Seed44 | 0.86487 | 58.05 | 72.54 |
| Challenge | DeepSeek, ten-run mean | 0.84801 | 54.86 | 69.78 |

Higher scores are better on all three metrics. COMET uses a model to estimate translation quality. BLEU and chrF measure overlap with the project’s existing Chinese translation. The references themselves can contain errors. We still need [independent, blinded review](evaluation/README.md) to tell which system makes fewer mistakes or omissions. The challenge set deliberately concentrates difficult cases, so its scores give little indication of performance on a typical assignment.

We tested two other Qwen runs on the regular set. Both models, trained with seeds 42 and 43, started repeating themselves on the same passage. Each output exceeded COMET’s input limit. We retained both translations and left those two system means blank. The Seed44 row therefore represents a single training run.

## How we trained and selected Seed44

1. **Pair related texts.** We matched English and Chinese entries by file path and key, yielding 75,490 pairs. We identified 12,427 prose candidates and [grouped related lines](data/README.md) so that an event’s title, description and options would stay together when we split the data.
2. **Learn from existing translations.** For supervised fine-tuning (SFT), we kept the 4-bit Qwen weights fixed and trained small additional matrices using low-rank adaptation (LoRA). The [first run](reports/sft-2026-09-22-v2/README.md) used 1,006 examples. The fine-tuned models in the table used 6,928. See the [worked LoRA example in Chinese](docs/06-LoRA逐步教学.md).
3. **Compare four translations of each source.** In group relative policy optimization (GRPO), the model generated four candidates for each of 1,003 training items. The relative rewards within each group guided the update. For seed 44, we evaluated four checkpoints on 200 validation items and selected the one saved after 500 groups. See the [training settings](configs/grpo_half_lr_seed44_20260927.json).
4. **Evaluate the selected checkpoint.** We fixed the weights before opening the challenge set. After testing [preference training](reports/seed44-semantic-queue-20261014/closure.json) and [parameter averaging](reports/seed44-half-mix-queue-20261014/closure.json), we retained Seed44. In November, we revisited [formatting errors](reports/replay-structure-review-20261117/README.md) and checked the corpus for [examples of an ambiguous term](runs/2026-11-17_terminology_mix_audit_01/README.md).

We adapted the translation reward from [Balal and Güngör, EAMT 2026](https://aclanthology.org/2026.eamt-1.17/). We retained their weights but calculated the quality term from full-text MetricX scores (40%). The remaining terms were BLEU (30%), diversity (20%) and length (10%). BLEU thus influenced training as well as evaluation. See the [original design and revisions in Chinese](docs/07-实验矩阵与GRPO方案.md).

## Study materials

The [report guide](reports/README.md) includes a short Python example for checking the scores above. The original corpus, model weights and some individual translations [remain local](../.project/artifacts/README.md).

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
