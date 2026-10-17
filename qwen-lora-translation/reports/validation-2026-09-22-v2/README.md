# Three-system validation comparison

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Original A, SFT B and DeepSeek Flash E each translated the same 200 records in 21 leakage groups; all 600 outputs were scored. SFT scores exceed the original model and remain below DeepSeek. **This is a development preview on validation data used for checkpoint selection, not independent final-test or overall quality evidence.**

Open the `comparison.local.html` to search text, filter the 100 prespecified random examples or sort by COMET change. Figures are available as PNG and SVG.

| Metric | A Original | B SFT | E DeepSeek Flash |
|---|---:|---:|---:|
| COMET | 0.8168 | 0.8294 | 0.8466 |
| BLEU | 37.0048 | 41.6661 | 46.3473 |
| chrF | 47.9355 | 52.4103 | 55.4104 |

BLEU and chrF use a 0–100 scale; COMET retains raw scores. None is translation accuracy.

| Contrast | Metric | Difference | Paired group-bootstrap 95% interval |
|---|---|---:|---|
| sft_minus_base | BLEU | +4.6613 | [+1.9556, +7.5104] |
| sft_minus_base | chrF | +4.4748 | [+1.8989, +7.0328] |
| sft_minus_base | COMET | +0.0126 | [+0.0025, +0.0236] |
| sft_minus_deepseek | BLEU | -4.6812 | [-5.7744, -2.6069] |
| sft_minus_deepseek | chrF | -3.0001 | [-4.0064, -1.9832] |
| sft_minus_deepseek | COMET | -0.0172 | [-0.0260, -0.0086] |

The 2,000 paired resamples use 21 groups and seed 42. Corpus BLEU/chrF are recomputed on each draw; COMET averages the sampled rows. Intervals describe grouped uncertainty without removing selection bias or adjusting multiplicity. One training seed does not establish cross-project generalization.

SFT versus original per-row COMET: 106 higher, 80 lower, 14 equal within 1e-8; 14 translations are identical. These are metric counts, not human wins. All systems have zero empty outputs, exceptions or length caps. Rule-based format-risk counts are A 29, B 10 and E 13; they are not confirmed runtime failures or accuracy.

The 100 random examples were fixed before generation/scoring, stratified by module and source length. Additional extreme cases select up to six distinct groups per direction and contrast; they cannot estimate a population win rate. `case_notes.local.md` document improvements, omissions and metric limitations, not independent human LQE.

Conditions: identical source-side prompts, no glossary/style guide; Qwen shares the same 4-bit base and nonthinking template with only the adapter changed. DeepSeek uses the official API, nonthinking, temperature 0 and max_tokens 512; returned model is deepseek-flash. Raw responses/fingerprints are archived, but a moving alias does not pin future service weights. The 200 API requests consumed 26,211 input and 7,203 output tokens (33,414 total); no monetary cost is inferred.

COMET: `Unbabel/wmt22-comet-da@2760a223ac957f30acfb18c8aa649b01cf1d75f2`, float32 MPS, batch 4. All src/mt/ref inputs are ≤284 tokens with no truncation. Three technical samples matched the public CPU predict API exactly; maximum CPU/MPS difference was 2.38e-7.

BLEU: `nrefs:1|case:mixed|eff:no|tok:zh|smooth:exp|version:2.6.0`

chrF: `nrefs:1|case:mixed|eff:yes|nc:6|nw:0|space:no|version:2.6.0`

GRPO C/D/F and the shared-assets condition remain pending. The 300 test and 100 challenge records have not been generated/scored; this is not the full 12-cell matrix. Project references remain unchanged and are not independently certified gold.

v2 fixes external-case heading deltas to B−E (v1 displayed B−A while individual system scores were correct), adds reference/group integrity checks and improves annotation backgrounds. All aggregate metrics, intervals and translations are unchanged. v1 is retained.

| File | Contents |
|---|---|
| `comparison.local.html` | Complete local interactive comparison |
| `comparison.local.json` | All original/reference/system texts and per-row metrics; local only |
| `selected_examples.local.md` | Metric-selected cases in both directions for B−A and B−E; local only |
| `case_notes.local.md` | Agent case interpretation; not independent LQE |
| [summary.json](summary.json) | Aggregates, intervals, coverage, signatures and provenance |
| [example_selection.json](example_selection.json) | Prespecified random IDs and metric-selected IDs |
| [bootstrap_deltas.json](bootstrap_deltas.json) | Paired resampled differences |
| [metric_scores.png](metric_scores.png) | System scores; corresponding SVG retained |
| [metric_differences.png](metric_differences.png) | Paired intervals; corresponding SVG retained |
| [differences_and_groups.png](differences_and_groups.png) | Per-row differences and group sizes; corresponding SVG retained |
| [analyze_valid_comparison.py](analyze_valid_comparison.py) | Frozen analysis code |
| [render_valid_comparison.py](render_valid_comparison.py) | Frozen rendering code |
| [corpus_rules.py](corpus_rules.py) | Frozen structural risk rules |

[Parent](../README.md)
