**Base/Instruct × prompt format: article evidence batch**

Completed and verified on 2026-09-18. This batch completes the missing Base/chat cell; it does not train models.

| Variant | n | Extra lines | EOS in 32 tokens | Instruction copied as first line |
|---|---:|---:|---:|---:|
| qwen7b_base_plain | 120 | 120 | 0 | 0 |
| qwen7b_base_chat | 120 | 120 | 0 | 120 |
| qwen7b_instruct_plain | 120 | 118 | 3 | 0 |
| qwen7b_instruct_chat | 120 | 6 | 120 | 0 |

Each cell covers 20 terms × 3 game sentences × 2 example sets. Raw-logit greedy decoding, BF16 MPS, no sampling or repetition penalties. Prompt token IDs match across models within each format for all 120 inputs; task bodies match across all four cells.

Common EOS IDs: 151643 and 151645. Reused native-EOS streams were checked for earlier common EOS tokens; none invalidates reuse. The two new Base/chat long streams supply derived 32-token prefixes. Those are observation windows, not independent reruns.

New inference: 6 extended original examples in article_longgen_20260918, plus 120 Base/chat inputs here (118 capped at 32; 2 capped at 1024). Total 126 new generated streams. No old raw record was overwritten.

| Term | Variant | Generated tokens including EOS | Stop |
|---|---|---:|---|
| craft | qwen7b_base_plain | 1024 | max_new_tokens |
| craft | qwen7b_base_chat | 1024 | max_new_tokens |
| craft | qwen7b_instruct_plain | 1024 | max_new_tokens |
| craft | qwen7b_instruct_chat | 2 | eos |
| support | qwen7b_base_plain | 146 | eos |
| support | qwen7b_base_chat | 1024 | max_new_tokens |
| support | qwen7b_instruct_plain | 1024 | max_new_tokens |
| support | qwen7b_instruct_chat | 2 | eos |

Base/plain support repeats the kettle example 8 times, then ends naturally at 146 tokens. Instruct/plain craft repeats The 98 times and the translation line 97 times before the cap. Instruct/chat returns one visible token plus EOS in both cases. Five long streams hit the cap; this is not evidence of an infinite loop.

The reused six streams reproduce all previously observed output tokens. Token vocabulary equality, input matching, common-stop equivalence, source hashes and derived hashes are in summary.json. Model configuration files are hashed; large weight identity relies on path, size and mtime, not full weight cryptographic provenance.

Files: plan.json and frozen/ record the design; base_chat_observations.jsonl contains new outputs; short_comparison.jsonl is the 480-row 32-token view; long_examples.jsonl is the 8-row long view; code/ preserves runners and analysis.

Extra-line counts are not translation accuracy. Semantic interpretation remains provisional and not independently blind-reviewed. These are repeated measurements of the same selected terms. The format treatment bundles system prompt, role markers and message boundaries; their individual effects were not isolated. No sampling or repetition-penalty ablation was performed.

Final manuscript: /workspace/local-drafts/会翻译，为什么还不一定按要求翻译——Base与Instruct初稿.md
Final article verification: /workspace/local-drafts/附件/全量资料稿-定稿核对.json
