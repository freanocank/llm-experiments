# GRPO F: step-250 validation preview

English | [中文](README_ZH.md)

F trains independently from the base. At its first predeclared checkpoint, step 250, it produced all 200 validation translations. Its mean MetricX is 3.04936 (lower is better). The complete outputs were independently scored with COMET, corpus BLEU and chrF. F must still reach steps 500, 750 and 1003; the previously fixed lowest-MetricX selection rule has not changed.

| System | COMET ↑ | BLEU ↑ | chrF ↑ |
|---|---:|---:|---:|
| Original B SFT | 0.82941377 | 41.66612 | 52.41027 |
| F at step 250 | **0.82868688** | **42.23928** | **52.66649** |
| DeepSeek Flash | 0.84656762 | 46.34729 | 55.41035 |

Against B, F's paired delta is −0.00073 COMET (descriptive 95% group-bootstrap interval −0.01044 to +0.00818) and +0.57317 BLEU (−1.17621 to +1.74788). Against DeepSeek, the deltas are −0.01788 COMET (−0.02946 to −0.00733) and −4.10801 BLEU (−5.69577 to −2.57913). This repeatedly viewed development set does not establish the completed F result or final-test quality.

All 200 IDs and complete candidate texts were checked against the saved validation output; no candidate was empty or capped, and all COMET scores are finite. Ten analysis-file hashes match [manifest.json](manifest.json). The local JSON files retain all translations and per-row scores. The final test/challenge sets remain untouched.
