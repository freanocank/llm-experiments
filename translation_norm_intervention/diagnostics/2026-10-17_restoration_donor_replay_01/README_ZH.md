# 独立干净供体重放

[English](README.md) | 中文

完成60次干净预填充，生成token为0，5,917项核查PASS。全部供体向量匹配独立干净重放；首logits同时匹配恢复父批次及首轮1.5B基线。父批次推理前已提交重放方案，父原始文件停止写入后、重放开始前绑定身份。

| File / folder | Evidence |
|---|---|
| [frozen/](frozen/protocol.json) | Frozen protocol, code, input identities and [predeclared plan](frozen/predeclared-plan.json) |
| [summary.json](summary.json) | Check outcome and scope |
| [results.jsonl](results.jsonl) | Per-case clean-prefill receipts |
| [status.json](status.json) | Actual completion |
| [runtime.json](runtime.json) | Runtime; no decoding |
| [technical-checks.json](technical-checks.json) / [JSONL](technical-checks.jsonl) | Individual checks |
| [arrays/](arrays/README_ZH.md) | Local-only replay arrays |
| [run.log](run.log) | Closed execution log |
| [run-manifest.json](run-manifest.json) | Frozen inputs and final output hashes |

[最终日志封存说明](../../extension_reports/2026-10-17/donor-manifest-finalization.json)。这不是60条新的翻译样本。
