# Qwen Project Translation LoRA Experiment

English | [中文](README_ZH.md)

**Current snapshot, 2026-10-17:** the fixed Seed44 checkpoint completed the [100-item challenge comparison](reports/challenge100-20261012/README_ZH.md): COMET 0.86487 / BLEU 58.05 / chrF 72.54, ahead of the DeepSeek ten-run means on this set. The earlier 300-item comparison remained below DeepSeek. This does not establish general superiority. Independent human semantic evaluation remains unperformed.

SFT, MetricX GRPO and subsequent controlled trials are archived by batch. The [later semantic restart](reports/seed44-semantic-queue-20261014/closure.json) was not promoted; Seed44 remains the comparison checkpoint. See [current structured status](status.json) and [reports](reports/README.md). No training is started by reading or maintaining this repository. The methods and dated design notes below preserve earlier experimental stages.

<!-- directory-readme: v1 -->

Compare a fixed post-trained Qwen checkpoint with and without a project-specific LoRA on held-out game translations. The current language-pair proposal is English to Simplified Chinese.

**First real-corpus SFT run completed on 2026-09-22.** Qwen3.5-4B MLX 4-bit trained on 1,006 real records for one epoch using the existing MLX-VLM 0.7.1 environment. The selected step-1006 adapter reduced held-out validation cross-entropy from 1.61814 to 1.34422; fresh reload passed and base weights are unchanged. See the [run report](reports/sft-2026-09-22-v2/README.md) and [brief training log](docs/08-训练记录.md). A subsequent [200-row original/SFT/DeepSeek Flash validation comparison](reports/validation-2026-09-22-v2/README.md) is complete: COMET 0.8168/0.8294/0.8466 and BLEU 37.00/41.67/46.35. Validation selected the checkpoint, so this is a development preview. Final test remains NOT RUN; current GRPO progress is recorded above. Training reused the existing runtime; approved scoring dependencies and COMET were prepared separately. Quantization is not assumed lossless.

**The active experiment uses real Elder Kings 2 corpus material only.** The earlier 370 synthetic pairs remain as historical files and are excluded from training, validation, test, challenge, control and shared project assets.

**The recorded matrix has six systems × two input conditions (12 evaluation cells):** original Qwen, SFT, SFT+GRPO without/with diversity, direct GRPO, and DeepSeek V4.1 Flash; each is evaluated without/with the same project assets. Every cell must report COMET and Chinese corpus BLEU using SacreBLEU `zh` with the same frozen test/reference set. Read the [matrix and GRPO plan](docs/07-实验矩阵与GRPO方案.md) and [evaluation protocol](evaluation/README.md). The matrix is recorded and the real-data split is frozen; SFT execution is complete; shared assets are frozen but their inference condition is unrun; GRPO execution and final evaluation remain incomplete.

The translation GRPO method is adapted from Balal and Güngör’s EAMT 2026 paper, [Diversity-Aware Literary Machine Translation with Multi-Reward Policy Optimization](https://aclanthology.org/2026.eamt-1.17/). Direct GRPO is an added experimental control; this is not a full replication. Algorithm provenance and our changes are documented in the matrix plan. Original paper weights are COMET 0.4, BLEU 0.3, diversity 0.2, length 0.1. Current v5 replaces the quality term with full-text MetricX mapping, retains coefficients and performs no weight search; disabled diversity in C/F is not redistributed. MetricX is not COMET. BLEU is still optimized, so overall quality claims also require independent blinded human evidence.

The real-data proposal uses **different event/story groups within the same project**. The supplied Chinese export has now been paired with English from the locally installed Elder Kings 2 mod: 75,490 direct file/key matches and 12,427 provisional prose candidates. The [curation report](reports/curation-2026-09-22/README.md) records 1,006 SFT train, 1,003 GRPO train, 200 validation, 300 test and 100 challenge rows, with original translations preserved. Rule-based data integrity checks pass; semantic correctness and historical source-revision equality remain unverified. The alignment report's earlier synthetic-control proposal is superseded by the real-only selection in the current configurations. Cross-game transfer is optional future work.

## Corpus attribution and licensing

Chinese translations are credited to the **《上古之王2》 Chinese localization project and its contributors**, [ParaTranz project 5600](https://paratranz.cn/projects/5600). The [project metadata captured on 2026-09-21](resources/corpus_research_2026-09-21.json) declares **Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)**: [license summary](https://creativecommons.org/licenses/by-nc/4.0/deed.en), [full terms](https://creativecommons.org/licenses/by-nc/4.0/legalcode.en). The export was supplied by a project member. English source text comes from the locally installed [Elder Kings 2 mod](https://steamcommunity.com/sharedfiles/filedetails/?id=2887120253), version 0.20.0.0; credit remains with its respective authors and rights holders.

This experiment is intended for **noncommercial research into project-specific translation fine-tuning and evaluation**. CC licenses can cover AI training within the rights they grant; their conditions still apply. “Research” or “free of charge” alone does not establish a noncommercial purpose. See the [CC FAQ on AI and licensing](https://creativecommons.org/faq/#artificial-intelligence-and-cc-licenses).

When sharing corpus material under CC BY-NC 4.0, retain supplied creator credits, copyright/license/disclaimer notices, source and license links, and identify modifications; respect the noncommercial condition and do not add restrictions on the licensed rights. Current processing consists of YML entry extraction, file/key alignment, candidate filtering and structural checks, with original archives preserved. This experiment does not imply endorsement by the translation or mod teams.

**Future release policy:** a released LoRA adapter or merged model will carry this provenance notice, data versions and processing notes, and the base model identity and applicable license in its model card. The weight license remains undecided and depends on the actual release and applicable rights. The translation project's declaration only covers rights its licensors can grant; it does not establish permission for all underlying game/mod text. This notice does not automatically license the weights, experiment code or synthetic data under CC BY-NC 4.0, or grant commercial-use permission.

## Reading and directory guide

For a concrete introduction to the training mechanics, read the [LoRA walkthrough](docs/06-LoRA逐步教学.md). It follows a real corpus record through tokenization, loss masking, adapter updates and saving; training code is illustrative and has not run.

Start with the [experiment matrix](docs/07-实验矩阵与GRPO方案.md), the [real-corpus plan](docs/05-真实语料与项目内测试.md), the [alignment report](reports/alignment-2026-09-21/配对结果与分集方案.md), and the [resource/download list](docs/02-素材与下载清单.md). The selected API comparator is DeepSeek V4.1 Flash (`deepseek-flash` as of 2026-09-21): compare the same local checkpoint before/after LoRA, then compare the tuned model with DeepSeek. The 200-row validation API comparison is complete; final-test API execution remains NOT RUN. Then read the [design](docs/01-实验设计.md) and [next steps](docs/03-操作顺序.md). These detailed working documents are in Chinese.

| Folder or file | Purpose |
|---|---|
| [docs/](docs/README.md) | Design, available/missing resources and next steps |
| [configs/](configs/README.md) | Proposed experiment, training and evaluation settings; input schema |
| [prompts/](prompts/README.md) | Draft translation prompt and template switches |
| [data/](data/README.md) | Active real-project corpus candidates; archived synthetic data and old format examples |
| [env/](env/README.md) | Training environment, isolated evaluation environment and version lock |
| [resources/](resources/README.md) | Public metadata and local inventory location |
| [scripts/](scripts/README.md) | Data preparation, SFT, three-system generation, scoring and figures; GRPO full-text MetricX training and separate COMET evaluation |
| [adapters/](adapters/README.md) | Saved smoke/formal adapters, selection records and configuration |
| [runs/](runs/README.md) | Frozen inputs, raw outputs, training logs and failure records by run |
| [evaluation/](evaluation/README.md) | Required metrics, scoring protocol and blinded human-review schema |
| [reports/](reports/README.md) | Data reports, SFT statistics and article figures |
| [status.json](status.json) | Explicit preparation/execution status |
| [.gitignore](.gitignore) | Local runtime, checkpoints and original project-data exclusions |
| [README_ZH.md](README_ZH.md) | Chinese entry point |

The minimal proposed resource set is the selected 4B model, an isolated MLX training environment, COMET-DA (2.32 GB checkpoint plus supporting files/dependencies), SacreBLEU and authorized project data. XCOMET-XL is optional. DeepSeek V4.1 Flash is the selected API comparator.

From this directory, `python3 scripts/preflight.py` only inventories local files and package metadata. It does not load or train a model. Real data exports and split IDs are frozen locally; sequence length is set to 1,024 after tokenizer checks. The first SFT completed 1,006 optimizer updates; exact code, environment and configuration are archived by run. The GRPO runner and MLX compatibility are unverified; the SFT dependency proposal is not a working GRPO environment.

**Working artifact:** [Excel experiment records and translation review](reports/workbook-2026-09-22/README.md), with 200 paired records, editable reviewer notes and native charts. A separate [pure-SFT epoch comparison](docs/09-纯SFT轮数对照.md) now compares 1/2/3/4 epochs while preserving the original epoch-1 B and GRPO initialization.
