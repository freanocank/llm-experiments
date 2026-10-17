# 三组翻译验证集对照

[English](README.md) | 中文

<!-- directory-readme: v1 -->

原版A、SFT B、DeepSeek Flash E各完成同一批200条，共600份译文，覆盖21个泄漏分组；全部参与统计。SFT的自动指标高于原版，仍低于DeepSeek。**这是参与过checkpoint选择的验证集开发预览，不能作为独立最终test或整体翻译质量已提升的证明。**

先打开`comparison.local.html`，可按key／原文／译文搜索、查看事前随机选定的100条、按COMET变化排序。图表可直接下载PNG或SVG。

| Metric | A Original | B SFT | E DeepSeek Flash |
|---|---:|---:|---:|
| COMET | 0.8168 | 0.8294 | 0.8466 |
| BLEU | 37.0048 | 41.6661 | 46.3473 |
| chrF | 47.9355 | 52.4103 | 55.4104 |

BLEU和chrF为0–100量表，COMET保持原始值；任何分数都不是翻译正确率。

| Contrast | Metric | Difference | Paired group-bootstrap 95% interval |
|---|---|---:|---|
| sft_minus_base | BLEU | +4.6613 | [+1.9556, +7.5104] |
| sft_minus_base | chrF | +4.4748 | [+1.8989, +7.0328] |
| sft_minus_base | COMET | +0.0126 | [+0.0025, +0.0236] |
| sft_minus_deepseek | BLEU | -4.6812 | [-5.7744, -2.6069] |
| sft_minus_deepseek | chrF | -3.0001 | [-4.0064, -1.9832] |
| sft_minus_deepseek | COMET | -0.0172 | [-0.0260, -0.0086] |

按21个分组配对重采样2,000次，seed42；每次重新计算语料级BLEU／chrF，COMET按抽中记录求平均。区间描述本验证集的分组不确定性，未消除checkpoint选择偏差，也没有多重比较校正。单一训练seed，不作跨项目推广。

SFT相对原版的逐条COMET：106条升、80条降、14条基本相同；14条输出完全一致。这是分数变化计数，不是人工胜率。三组均无空输出、异常或长度截断。规则格式风险：A 29条、B 10条、E 13条，只是风险提示，不等于游戏运行错误数或正确率。

100条随机样例在生成和评分前按模块×源文长度分层固定；另提供两个对照各自最高／最低、每方向最多6个不同分组的指标选例，不能据此估计总体胜率。`case_notes.local.md`记录明显改善、漏译与指标局限；不是独立人工LQE。

条件：同一source侧prompt，不提供术语表／风格指南；Qwen同一4-bit基座与非思考模板，仅adapter有无不同；DeepSeek官方API非思考、temperature0、max_tokens512，返回deepseek-flash。接口别名可能变化，原始响应和指纹已保存，不能保证未来服务权重一致。API完成200次请求，输入26,211 token、输出7,203 token，共33,414 token；未推算费用。

COMET: `Unbabel/wmt22-comet-da@2760a223ac957f30acfb18c8aa649b01cf1d75f2`, float32 MPS, batch 4. 所有src／mt／ref均≤284 token，无截断。3条技术样例CPU与官方predict结果差0，CPU／MPS最大差2.38e-7。

BLEU: `nrefs:1|case:mixed|eff:no|tok:zh|smooth:exp|version:2.6.0`

chrF: `nrefs:1|case:mixed|eff:yes|nc:6|nw:0|space:no|version:2.6.0`

C／D／F的GRPO尚未执行，第二列共享资料尚未冻结。300条test和100条challenge尚未生成／评分；本页不是完整12格矩阵。项目参考译文保留原样，非独立认证金标准。

v2更正案例小标题：外部对照使用B−E差值；v1误显示B−A但三组分数正确。补充引用文件／分组一致性检查、调整图中文字背景；所有总体数值、区间、译文不变。v1保留。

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

[上一级](../README_ZH.md)
