# 接收方 Agent 操作说明

本文件只指导此交付包的使用。用户在当前会话中的明确指示优先。

1. 先读 README_ZH.md、docs/给上级的使用说明.md、MODEL_CARD.md。
2. 以本文件所在目录为包根目录。路径均相对此目录；不要使用交付方电脑的路径。保留原始 model/、prompt.json、historical/、verification/、MANIFEST.json 及人工评价。
3. 用 Python 3.12 执行 scripts/verify_package.py（标准库即可）。完整性失败先报告具体文件，不下载替换模型或忽略校验。
4. 查看已有 Python／PyTorch／CUDA；需要安装依赖时，只建本目录的 .venv，按 setup 脚本或 README 操作。不要覆盖系统环境。安装驱动、下载新模型、额外 API 或付费服务不属于本包默认流程。
5. 执行 scripts/translate.py --doctor 并读取 cuda_available、torch_cuda_build、显卡名称和显存。CUDA不可用就说明具体原因；用户可选择 --device cpu。不要宣称显卡运行通过。
6. 先运行 examples/smoke3.jsonl，再 examples/demo12.jsonl；每次使用新的 output 目录。脚本先核查全部权重加载，再完整保存每条译文和 token。不得继续使用有 missing/unexpected/mismatched keys 的模型。
7. 用户自有输入使用 JSONL，每行至少 source；建议 segment_id、module、context，可选 reference。reference 与历史译文不得送入翻译 prompt。先用少量真实文本测试再扩大。
8. 比较时固定 prompt、greedy、512 输出上限。变更参数必须另命名记录，不悄悄修改历史条件。长度上限、空译、漏译、角色或条件错误、标签破坏都保留全文报告，不删条或改译后冒充原输出。
9. 运行结束核对期望条数、COMPLETE、eos/cap、空译、BLEU/chrF签名及人工评价文件。存在cap时不能宣称翻译完整；将整条重新以更高上限运行在新目录，并将其标为参数变化。
10. 自动分数不等于人工评价。开发200已多轮探索，12条是展示样例，不能作独立准确率；历史 DeepSeek 对照用旧缓存，不发起新 API。COMET 未附权重，未实跑就保持空值。
11. 不启动训练、定时任务、外发消息或发布。只在用户后续明确要求时扩展范围。源码与权重的来源及许可分别按 licenses/NOTICE_ZH.md 保留。

建议向用户报告：实际设备/精度、输入/输出条数、正常EOS与cap/空译数量、完整输出路径、人工评价路径、实际指标与未验证事项。不要承诺超过 DeepSeek。
