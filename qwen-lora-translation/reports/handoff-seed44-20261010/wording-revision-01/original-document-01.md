# 千问游戏翻译研究演示包

**用途：在自己的电脑上运行项目微调模型、查看真实游戏译文，并自行测试。** 英文 → 简体中文，仅文本翻译。模型已包含在包内，推理不调用 API，也不下载模型。

这是本阶段选定的 **Qwen3.5-4B＋SFT＋GRPO，seed44，第500组检查点**。它在开发集上兼顾 COMET、BLEU、chrF，适合展示研究过程；未证明在独立测试上全面超过 DeepSeek。实验已停止，本包不启动训练或定时任务。

## 先看什么

1. 给上级的使用说明（仅本地）：安装、运行、测试、Agent 提示词及验收。
2. 一页研究汇报（仅本地）：简明结果与边界。
3. 代表样例12条（仅本地）：用 Excel 打开，有原文、参考、原版、SFT、微调结果、DeepSeek 和人工评价栏。
4. 模型卡（仅本地）：权重来源、转换、许可、已验证与未验证事项。

## 电脑准备

- Windows 或 Linux；本脚本的显卡路径为 **NVIDIA CUDA**。AMD 显卡尚未适配，可用 CPU 路径。
- Python **3.12**。建议显存 **12GB 以上，16GB 更充裕**；系统内存32GB以上；预留30GB磁盘。这是基于约8.4GB权重及运行开销的估算，非该显卡上的实测保证。
- 首次安装需要联网下载 Python 依赖；模型和翻译数据均已在包内。之后离线推理。
- 交付方已做权重转换审计与本机 PyTorch CPU 验证。Windows／Linux CUDA 的硬件验收需在接收方执行。

## 最短操作路径

先解压整个文件夹；不要在 ZIP 中运行。打开终端并进入本 README 所在文件夹。

Windows PowerShell：

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
.\.venv\Scripts\python.exe scripts/verify_package.py
.\.venv\Scripts\python.exe scripts/translate.py --input examples/smoke3.jsonl --device cuda
powershell -ExecutionPolicy Bypass -File .\run_demo.ps1
```

Linux：

```bash
bash setup.sh
.venv/bin/python scripts/verify_package.py
.venv/bin/python scripts/translate.py --input examples/smoke3.jsonl --device cuda
bash run_demo.sh
```

`setup` 会在当前目录建立 `.venv`，安装 PyTorch 2.14.0 及固定依赖，并显示 `cuda_available`。只有该值为 `true` 才进入显卡测试。若为 `false`，按详细说明（仅本地）检查 PyTorch 的 CUDA 构建及驱动；不要把安装成功当作 GPU 已验收。

每次运行产生一个新的 `outputs/run-日期时间/`，其中包括 **人工评价.csv**、完整译文、原始 token、停止原因、prompt、指标及运行记录；不覆盖之前的人工评价。没有参考译文的自有数据仍可翻译，但不计算 BLEU／chrF。COMET 权重未随包附带，不会自动下载或编造 COMET 分数。

两个文件名含“可填写”的CSV允许直接编辑，校验脚本会将其标为用户编辑，不会因此阻止运行；原始JSONL对照和模型文件仍受固定哈希保护。新的运行评价填在outputs目录。`verification/`中的运行证据保留原样。

## 给 Agent 的一句话

> 请读取当前文件夹的 AGENTS.md、README_ZH.md 和 docs/给上级的使用说明.md，核对文件哈希、检查环境，再依次运行 smoke3 与 demo12。保留完整输出和失败；汇报实际设备、条数、停止原因、BLEU／chrF，以及人工评价 CSV 的位置。先使用本包模型，不重新下载基座、不继续训练、不调用付费 API。Windows/Linux CUDA 未通过实际运行前不得声称验收完成。

## 数字如何理解

| 原MLX系统 | 开发200 COMET | BLEU | chrF |
|---|---:|---:|---:|
| 原版 | 0.81678 | 37.00 | 47.94 |
| 较强SFT | 0.84569 | 45.53 | 55.10 |
| 本包来源 Seed44 | **0.84865** | **46.80** | **56.06** |
| DeepSeek 十轮均值 | 0.84627 | 46.53 | 55.26 |

首次独立300条，Seed44 为 **0.83346／47.02／58.00**，DeepSeek 十轮均值为 **0.84591／48.85／59.27**；仍有差距。上述数字来自原 MLX 4-bit＋LoRA 推理。为适配 Windows／Linux，本包从现有量化权重导出 FP16 并合并 LoRA，格式、舍入与后端改变可能改变译文，**不能直接把历史分数视为本转换版的分数**。12条是演示样例，不是新的独立测评。

来源及使用约定见 署名与许可（仅本地）。本包用于内部非商业研究展示；不代表游戏、模组或翻译团队背书。
