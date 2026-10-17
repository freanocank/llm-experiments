# support 句子区域中介：191项

2026-10-16，191/191生成完成，6716/6716项独立程序验收通过。

- [设计](frozen/design.json)、[输入](frozen/records.jsonl)、[原始记录](runs/qwen7b_base_plain/records.jsonl)。
- [运行身份](runs/qwen7b_base_plain/records.run.json)、[状态](status.json)、[验收](evidence/independent_verification.json)。
- [单层句子交换](analysis/span_scan.csv)、[位置组持续回放](analysis/trajectory_replays.csv)、[分析](analysis/summary.json)。
- [独立缓存审计](evidence/prefill_cache_audit.json)：另5次技术prefill、0生成token，立即克隆KV。
- [综合研究报告](../support_natural_cue_20261016/REPORT.md)。

A/B为相同177 token长度，原句位于159–169，术语与答案后缀位于170–176。全层阻断示例→句子后，两类输入的句子状态逐层相同。全句子状态钳回自然B可严格恢复后缀、缓存与输出；最后一层只换句子状态则严格无变化。这两项是结构正/负对照，不单独作为机制发现。

真实局部发现来自部分位置回放：持续放回游戏语境词组位置的B状态可恢复辅助；support位置、其余正文或分隔符单组均未恢复。日常A、等幅A方向和随机方向均保留支持。回放成功描述指定干预背景下的充分效果，未证明自然路径唯一。

推理前一次区域检查误把变化示例内部各槽位也要求相同，已在模型加载前改为实际需要的目标区域与完整demo区间对齐；[记录](evidence/preflight_notes.md)与失败启动日志均保留。冻结后的正式191项未改写输入或阈值。
