# Patching the residual stream before a direction token

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

**Primary result.** At the output of layer 24, replacing a single hidden vector with the vector from the mirrored map moved the two-direction score margin toward the mirrored answer in 8/8 cases. The vocabulary-wide winner changed in 3/8. In only one case did it change to the correct direction on the mirrored map.

## Procedure

The [design](inputs/protocol.md) and [runner](inputs/patch.py) reuse eight [recorded Agent inputs](../2026-12-12_qwen35_4b_mirror_01/outputs/decisions.jsonl) with the first 16 output tokens forced. At the newline after the parameter name, output token 16, replace a 2,560-dimensional post-block residual vector. Score output token 17 with the same local Qwen3.5-4B 4-bit MLX weights. Earlier-site controls replace output token 10, another newline. Recipient history and the other layers are retained. No game moves are executed.

[Manifest](run-manifest.json) records source hashes, environment and command. [Records](outputs/records.jsonl) contain eight baselines plus 160 interventions. Count the cases where the logit of the mirrored correct direction minus the original correct direction increases against the replay baseline. In the final column count only changes to the correct direction on the mirrored map.

| Layer, one-based | Margin increased | Winner changed | Changed to mirrored answer |
|---|---:|---:|---:|
| 8 | 0/8 | 1/8 | 0/8 |
| 16 | 7/8 | 2/8 | 0/8 |
| 24 | 8/8 | 3/8 | 1/8 |
| 28 | 8/8 | 3/8 | 1/8 |
| 32 | 8/8 | 4/8 | 3/8 |

At layer 24 self, earlier-site and same-correct-direction swaps change 0, 0 and 2 winners respectively. In s08 the original top token is east. Donor s04 has a west exit but ranks north first. The intervention ranks south first. A direction margin can cross zero while another token wins. Layer 32 directly precedes the final normalization and readout, so exact donor recovery is an implementation check.

All eight original winners replay. Of 32 recorded direction log probabilities, 23 match exactly and nine differ by 0.125. The replay baseline has ties among leading candidates on s04 and s08. The same-direction donors differ in geometry or tokenization. These reused and dependent examples cannot identify a spatial map or establish generalization.

## Verification

Run `python3 -B check.py` here to check hashes and reconstruct the tables with the [offline verifier](check.py). The [local verification record](logs/check.txt) and [vector index](outputs/vector-index.json) are included. The 80 captured vectors in `outputs/vectors.safetensors` are local-only. Use `--vectors` to require them and check norms and shapes. Use a new run ID to rerun the experiment.
