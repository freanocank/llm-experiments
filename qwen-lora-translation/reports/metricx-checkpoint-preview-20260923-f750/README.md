# GRPO F: step-750 validation preview

English | [中文](README_ZH.md)

F was trained independently from the frozen base. At its prelisted step 750, the complete 200-record validation set scores **2.99640766 MetricX** (lower is better), **0.82981814 COMET**, **42.69657 BLEU**, and **53.32362 chrF**. The available F MetricX checkpoints at 250, 500 and 750 are 3.04935555, 3.03075693 and 2.99640766. The arm still needs step 1003, then selection by the prespecified lowest validation MetricX rule; COMET and BLEU do not change that selection.

DeepSeek Flash scores 0.84656762 COMET and 46.34729 BLEU on these same development records. F750 is lower by 0.01674948 COMET and 3.65072 BLEU. All 200 candidate texts are nonempty and uncapped, IDs align with the frozen validation set, per-record COMET scores are finite, and all ten analyzed-file hashes match `manifest.json`. Complete texts and the original validation snapshot remain in local JSON files. The final test and challenge sets remain unused.
