# MetricX GRPO F: formal validation

English | [中文](README_ZH.md)

F was trained independently from the frozen 4-bit base for 1003 groups and 4012 candidates, with 962 optimizer updates and 41 zero-variance groups. Mean validation MetricX at the four prelisted checkpoints (250, 500, 750 and 1003) was 3.04935555, 3.03075693, 2.99640766 and **2.95453228**. The prespecified lowest-MetricX rule selected step 1003; COMET and BLEU were not used to reselect it.

| System | COMET ↑ | BLEU ↑ | chrF ↑ |
|---|---:|---:|---:|
| Unadapted base A | 0.81678029 | 37.00482 | 47.93549 |
| Original SFT B | 0.82941377 | 41.66612 | 52.41027 |
| F selected step 1003 | **0.83052606** | **42.61542** | **53.24700** |
| DeepSeek Flash | 0.84656762 | 46.34729 | 55.41035 |

F exceeds the unadapted base by 0.01374577 COMET and 5.61060 BLEU, but trails DeepSeek by 0.01604156 COMET and 3.73187 BLEU on the same 200 development records. The selected adapter reload reproduces greedy outputs with zero loss difference; base weights are unchanged. All 200 translations are complete, nonempty and uncapped. Fourteen analysis-file hashes, all training groups, frozen IDs and finite per-record COMET scores were verified. See the [training curves](../metricx-progress-f-20260923-final/README.md). This single-seed development comparison has been inspected repeatedly; final test and challenge sets remain unused.
