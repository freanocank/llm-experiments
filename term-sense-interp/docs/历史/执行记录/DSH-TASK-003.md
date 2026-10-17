> 历史材料：状态、数字与旧命令可能过时。当前入口为[实验导读](../../实验导读.md)；本文件保留用于追溯。

# DSH 003：修复验收发现的静默定位失败

工作目录 `/workspace/term-sense-interp`，Codex 规划验收、DSH 执行。当前 DSH002 正修改文档与23-27等审计脚本，你不能碰这些文件，也不能改既有 tests/test_repair.py。严格独立边界如下。

只修改 scripts/02_extract_instruct.py、02_extract_instruct_big.py，必要时新增共享定位 helper 和独立 tests/test_chat_position.py。原始数据、模型、历史结果不得修改；不得更新DSH配置、创建goal、下载、跑14B。原有未提交改动要保留。

两脚本新加的 chat_prefix_len 找不到 inner token 子序列时返回0，仍会写错术语位置，这是验收不通过项。应 fail closed：无唯一可验证匹配时抛明确错误，或将探针位置及 margin_term 标记缺失并记录原因；不得假设偏移0。最好共用纯Pythonhelper，先检验完整inner token序列在chatids中有且仅有一处，再将span偏移并校验范围。不凭文本字符数算token位置。

测试：合成token序列覆盖唯一匹配、开头合法零偏移、无匹配、重复匹配、span越界。再用本地0.5B-Instruct tokenizer验证至少2条真实冻结输入的实际term token span；不必再次加载模型。提供可复核结果与退出码。保存本轮前副本/unified diff和 review/执行记录/DSH-REPORT-003.md、results/repair_20260917/dsh003/。检查修复后的脚本对已有正常输入不会改变偏移值。完成后停止。
