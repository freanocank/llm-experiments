# 一手文献核验

检索日期：2026-09-19。以下是方法依据，不能替代本地实测。

| 来源 | 核验到的内容 | 对本轮设计的作用与边界 |
|---|---|---|
| Xu 等，NeurIPS 2022，[Learning to Break the Loop](https://papers.nips.cc/paper_files/paper/2022/hash/148c0aeea1c5da82f4fa86a09d4190da-Abstract-Conference.html) | 在论文研究的模型与任务中，句子重复具有自强化现象，最大化解码可能产生循环。 | 测量重复历史份数与下一轮概率；不能由 GPT-2/BART 等结果推定 Qwen 一定如此。 |
| Zhang 与 Nanda，ICLR 2024，[Towards Best Practices of Activation Patching](https://arxiv.org/abs/2309.16042) | 指标和破坏/替换方法可以显著影响定位结果。 | 同时报告概率、分数差、贪心选择和后续生成，保留自替换及扰动对照。 |
| Heimersheim 与 Nanda，2024，[How to use and interpret activation patching](https://arxiv.org/abs/2404.15255) | 讨论替换操作的证据解释与指标陷阱。 | 整体状态替换的局部因果效应不等于完整电路或唯一原因。 |
| Belrose 等，[Eliciting Latent Predictions from Transformers with the Tuned Lens](https://arxiv.org/abs/2303.08112) | 直接 logit lens 可能不稳定；文章研究按层训练的读取变换。 | 本轮不训练 tuned lens；逐层投影只当诊断，必须末层自检，不能给每层编心理活动。 |
| Qwen 官方，[Qwen2.5-7B-Instruct model card](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) | 官方用法包含聊天模板和 assistant 生成起点；28 层、RMSNorm 等结构。 | 本地配置再次核验。模板整体对照不拆分角色标记与系统提示效应。 |
| Hugging Face 官方，[Chat templates](https://huggingface.co/docs/transformers/chat_templating) | 聊天消息转换为控制 token 和文本序列；生成起点提供回答边界。 | 固定模型时输入格式能改变激活和输出；并非权重临时更新。 |

本轮没有用二手评论作为技术结论来源，没有下载新模型或调用付费推理。论文中的训练方法 DITTO 未在本项目复现。

## 用户补充材料后的核验与方法选择

原材料保存在 [references/user_literature_notes.txt](../references/user_literature_notes.txt)。下面的说明依据重新打开的一手页面或论文，不把粘贴材料本身当作验证。

| 来源与发表状态 | 已核验的方法或主张 | 本次怎样使用 |
|---|---|---|
| Hiraoka 与 Inui，NAACL 2025，[Repetition Neurons](https://aclanthology.org/2025.naacl-short.41/) | 正文 §2–4：第二份重复开始作为起点，前后各 30 token 平均激活之差筛选，置零与随机单元对照；原研究使用大于本次的发现和检验语料。 | 追加前后窗口筛查、留出条件的持续抑制与随机对照。本次使用 Qwen 门控后坐标，只有三条发现/轮换案例，不声称完整复现。 |
| Doan 等，IJCNLP-AACL 2025，[Understanding and Controlling Repetition Neurons and Induction Heads in ICL](https://aclanthology.org/2025.ijcnlp-long.153/) | 考察重复单元与归纳头，研究抑制重复和保留 ICL 表现之间的关系，以及层位置的差异。 | 引入正常任务保留检查；本次没有运行注意力头定位，也没有由全局候选排序推出分层机制。 |
| Wang 等，EMNLP 2024，[Mitigating the Language Mismatch and Repetition Issues in LLM-based MT via Model Editing](https://aclanthology.org/2024.emnlp-main.879/) | 简单的单元编辑可能损伤翻译，论文研究更精细的定位与跨语言信息。 | 不能只用“少复读”宣称改善；同时保留实际译词、EOS 和退化输出。本次不是该文模型编辑复现。 |
| Mahaut 与 Franzon，2025 预印本，[Repetitions are not all alike](https://arxiv.org/abs/2504.01100) | 区分自发重复和上下文诱发重复，提出不同机制的证据。 | 分开描述精确循环、示例内容复制与模板延续；本次没有系统标注后二者的发生率。 |
| Wang 等，2026 年 8 月预印本，[Rewriting or Reweighting?](https://arxiv.org/abs/2608.01835) | 研究内部表示、行为与后训练的关系，包含 Base/Instruct 比较。 | 作为后续配对研究线索；本次没有复现几何子空间、训练轨迹或其完整干预方法，不能拿它替代本地结果。 |
| Wang 等，[Induction Head Toxicity Mechanistically Explains Repetition Curse](https://arxiv.org/abs/2505.13514) | arXiv 明确显示 2025-12-02 的 v2 已撤回，备注为需要完善。 | 仅记录撤回状态，不作为本轮机制成立的证据。 |

本轮实际借用的是“激活替换”“重复历史条件化评分”“前后激活筛查后做持续抑制”三类方法。候选激活变大不等于因果；任意扰动导致不再复读也不等于找到了专用组件。原材料中的其他论文没有全部复现，其摘要中的断言不自动进入本实验结论。
