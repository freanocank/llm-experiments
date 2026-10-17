# support 机制追查：2026-10-16 首轮

用户“那应该继续研究才对啊”授权继续研究。本轮使用既有本地 Qwen2.5-7B Base，未训练或下载模型，历史运行不续写。

- [首轮报告](REPORT.md)：52条生成的结果与解释。
- [冻结设计](frozen/design.json)：推理前固定的范围、单位、指标、对照和门槛。
- [原始记录](runs/qwen7b_base_plain/records.jsonl)：24条观察、28条替换，保留完整8 token窗口。
- [运行身份](runs/qwen7b_base_plain/records.run.json)、[状态](status.json)。
- [独立程序验收](evidence/independent_verification.json)：562/562通过；不代表独立人工语义评价。
- [全组合及干预分析](analysis/summary.json)、[计算分量投影](analysis/component_profiles.json)。
- [向前扫描的独立后续批次](../support_mechanism_scan_20261016/README.md)：设计依据本轮结果另行冻结。

代码、frozen和raw runs相互绑定。权重身份按本地路径、大小、mtime记录；配置、tokenizer、代码、输入和捕获向量有SHA-256。未验证远端权重真实性。

已知恢复运行边界：`code/run.py`对已存在的measurement检查文件没有在恢复分支重新验收。当前运行未触发该分支，真实误差为0，独立验收程序读取并检查文件内容。后续运行应在新tag修复该分支；本批冻结代码保留。
