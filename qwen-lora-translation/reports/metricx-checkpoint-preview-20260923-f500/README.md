# GRPO F: step-500 validation preview

English | [中文](README_ZH.md)

F trained independently from the base to its predeclared step-500 checkpoint and saved all 200 validation translations. Mean MetricX improved from 3.04935555 at step 250 to **3.03075693** (lower is better), corpus BLEU from 42.23928 to **43.08265**, and independently scored full-text COMET from 0.82868688 to **0.82883127**. F still must complete steps 750/1003 and apply the predeclared lowest-MetricX selection rule.

| System | COMET ↑ | BLEU ↑ | chrF ↑ |
|---|---:|---:|---:|
| Original B SFT | 0.82941377 | 41.66612 | 52.41027 |
| F at step 500 | **0.82883127** | **43.08265** | **53.28738** |
| DeepSeek Flash | 0.84656762 | 46.34729 | 55.41035 |

Against B, the paired COMET delta is −0.00058 (descriptive 95% group-bootstrap interval −0.01084 to +0.00900) and BLEU +1.41653 (−0.24023 to +2.67612). Against DeepSeek, the deltas are −0.01774 COMET (−0.02893 to −0.00814) and −3.26464 BLEU (−4.67440 to −1.59428). This is repeatedly viewed development data, not F's final selected result or independent test.

All 200 IDs, full nonempty outputs and finite COMET scores were checked; none reached the generation cap. Ten file hashes match [manifest.json](manifest.json). Local JSON files retain all translations and source snapshots. Final test/challenge remain untouched.
