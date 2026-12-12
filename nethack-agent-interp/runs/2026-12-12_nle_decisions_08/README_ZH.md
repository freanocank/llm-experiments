# 第八轮　无关方向词、目标切换与首步损失

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[核对表](outputs/observations.md) · [逐房间数据](outputs/observations.json) · [主分析](outputs/primary.md) · [三模型同输入](outputs/matched.md) · [清单](run-manifest.json)

## 怎么查这批实验

- **原问题**　[复核第七轮](outputs/reeval.md) 的 243 次换向，240 次从一个错方向换到另一个，只有 3 次损失。先将“换向”和“可达性”分开。可达表示这一步之后仍可能在剩余步数内到达。模型只提议首步，四个首步的最短路线由游戏引擎实走。
- **预设检验**　48 个新开局，南北和东西目标各 24 个。先写 y 时，南北目标两组等义改写分别损失 3、2 个机会，恢复均为零，两项校正 p 均为 0.25。未达到预定判据。另取 24 个新开局复验一个次要观察，先写 x 且不要求探索时损失 3 个，全在正南，恢复 0，p 为 0.125。三个检验分列。[预设方案](inputs/plan.md) · [原始消息与首步](outputs/choices.jsonl) · [单独复验方案](inputs/follow_plan.md) · [复验明细](outputs/follow.json)
- **换目标还是换方向词**　另 24 个房间各给 A、B 两个相反方向的地点，均离起点两步。每张图交叉两种目标和两句措辞，同一因素各有两次成对比较。只改目标时 4B 有 5/48 次换向，只改无关坐标说明中的方向词则为 46/48。1.5B、7B 两者都是 0/48 对 48/48。目标位置、用词和任务很具体，24 张图不能算成 48 张。方向词与目标字母的词类也不同。[对照设计](inputs/contrast_plan.md) · [4B 回执](outputs/contrast_calls.jsonl) · [跨模型](outputs/generalize.json)
- **说明本身的代价**　正确的坐标说明下 4B 有 2/48 次可达。改为等长的“地点用字母标记”有 26/48，删去说明为 28/48。相同房间改选 A 和 B 都对的只有 0、5、7 间。替换可能提高字母的显著性。删句及中性句是看过原始结果后的探索。4B 中等长且目标位置相同，另两款的分词长度不等。[逐组控制](outputs/controls.json) · [各模型工具与地图检查](outputs/calibration.json)
- **内部干预**　用第七轮 c25 筛选的第 20 层第 12 个头，在新开局中有时比第 16 头更能使目标分差贴近原句，但仅要求到达时 24 局没有一次换向。将 A/B 任务中性句的内部状态移入坐标句，候选头挽回 4/24 个损失，整段第 24 层残差挽回 19/24，反向移入第 24 层又损失 12 个。头部对照只在筛选例中按变化范数选取，在新提示族中范数已不匹配。整段替换涵盖的信息更多，无法据此断言某一个头独立负责纠错。[旧例筛选](inputs/mech_plan.md) · [留出方案](inputs/mech_holdout.md) · [新局面结果](outputs/mech_new_summary.json) · [外推方案](inputs/transfer_plan.md) · [双向外推](outputs/transfer.json)

## 样本、证据与复核

本轮在本机先锁定各阶段方案或输入，再采集相应回答。没有公开预注册。地图与词元预检、提案、激活替换和统计各有单独记录。先后完成的模块有重叠的执行时间。主批、A/B 和另一次复验依次检查 7,963、2,308、6,186 个候选。共 96 个未重复的全屏开局、480 条引擎分支、1,620 次本地 dsh 决策。三款模型各用本地工具模板，4B 为 MLX 4 位 Qwen3.5，O17 为方向位。1.5B 和 7B 为 Qwen2.5，O18 为方向位。版本、精度和工具格式不同。内部操作共 5,022 次，含旧局面重放、身份和末层读出检查，不能当作独立样本。

inputs 为方案与程序，outputs 为原始数据和表格，logs 为运行记录。完整依赖和摘要见清单。3 个 npz 文件保存 3,456 条原始 BF16 向量，作为本机附件单独登记。复验首次汇总时，脚本调换了任务和句序两个索引字段，产生 [报错](logs/follow_score.log)。原文件和 96 个输入的回答均保留，[计分修正](inputs/follow_score.py) 只改索引顺序，[复核记录](logs/follow_corrected.log) 可查。

在本目录运行以下命令。

- `bash inputs/reproduce.sh verify` 从存档重算并核对原始记录，需要本机附件、Python、NumPy、SciPy 及第四至七轮依赖。复验使用 follow_score.py。
- `bash inputs/reproduce.sh full` 另重筛候选、重走路线、核对模型权重与分词。[无推理复核](logs/verify.log) · [含引擎和分词复核](logs/full.log)
- `python3 -B inputs/audit_archive.py` 独立核对清单、链接和主要数据。复核不生成新提案。
- `bash inputs/reproduce.sh new 2026-12-12_nle_decisions_repeat01` 从头采集到不存在的同级目录。需与清单匹配的本地 dsh、Node、NLE 1.3.0、Metal、MLX 和 PyTorch MPS，支持 LOCAL_MODEL_ROOT、NLE_PY、MLX_PY、TORCH_PY。严格复验保留旧例和筛选位置的断言，后端差异可能触发停止。未再执行第二次完整采集。

[实验总入口](../../README_ZH.md) · [第七轮](../2026-12-12_nle_context_07/README_ZH.md)
