"""Build the three requested sections from validated results, with explicit limits."""
import json
from collections import defaultdict
from common import ROOT,load_jsonl,now


def pct(x,digits=3):return f'{100*x:.{digits}f}%'


def main():
    result=json.loads((ROOT/'analysis/derived_results.json').read_text())
    v=result['verification'];assert v['status']=='PASS'
    sensitivity=json.loads((ROOT/'analysis/cached_vs_prefill.json').read_text())
    rows=load_jsonl(ROOT/'frozen/behavior_observations.jsonl')
    patches=load_jsonl(ROOT/'runs/instruct/patches.jsonl')
    fixed={(r['term'],r['prompt_style'],r['shots']):r for r in result['fixed_answers'] if r['family']=='instruct'}
    def patch(pair,target,arm='source',block=25):
        return next(r for r in patches if r['pair_id']==pair and r['target']==target and r['arm']==arm and r['block']==block)
    cp='qwen7b_instruct_plain__craft__shots8__fixed_answer'
    cc='qwen7b_instruct_chat__craft__shots8__fixed_answer'
    forward=patch('format_craft_8',cp);reverse=patch('format_craft_8',cc)
    randoms=[patch('format_craft_8',cp,'random_'+str(s))['next']['eos_probability'] for s in [619,1237,2027]]
    same=patch('format_craft_8',cp,'same_class')
    loop_source=[r for r in patches if r['pair_id'].startswith('loop_') and r['arm']=='source']
    loop_random=[r for r in patches if r['pair_id'].startswith('loop_') and r['arm'].startswith('random_')]
    broke=lambda rr:sum(r['same_cycle_prefix_tokens']<len(r['generated_token_ids']) for r in rr)
    stopped=lambda rr:sum(r['stop_reason']=='eos' for r in rr)
    grouped=defaultdict(list)
    for r in result['loop_dose']:
        if r['history_control']=='repeat':grouped[r['record_id']].append(r)
    nonmonotonic=[]
    for key,rr in grouped.items():
        rr.sort(key=lambda r:r['copies'])
        if any(a['mean_token_probability']>b['mean_token_probability']+1e-10 for a,b in zip(rr,rr[1:])):
            nonmonotonic.append(key)
    body=f'''# 翻译已经完成，为什么还继续写？本轮机制实验报告

完成日期：2026-09-19。目录：`/workspace/llm-translation-lab/repetition-mechanism/`。

**这轮最清楚的结果是：在 craft 的指定输入下，改变回答末位置的内部状态，可以双向改变“立刻结束还是继续写”。对已经形成的循环，本轮得到的是历史依赖和单点干预的范围证据，还没有找到完整的循环电路。**

阅读顺序：本报告 → [实验方法详解](docs/METHODS.md) → 感兴趣时查 CSV 和原始 JSONL。[事先登记的方案](PLAN.md)、[论文核验](docs/LITERATURE.md)与冻结输入全部保留。

## 1. 实验方法

### 1.1 先把两个问题分开

“制作”之后换行，是**译完没有结束**；后来反复生成 `The / 翻译成中文是：的`，是**进入并维持重复**。让模型提前结束，不能自动解释后面的循环为何维持。

这里还有两种数量：**0/1/8 组是用户输入中的示例数量；1/2/4/8 份是我们在循环诊断中接入生成历史的重复片段数量。**它们不是同一个变量。

自然行为取自主任务冻结的 24 次生成：2 个词（craft/support）× Base/Instruct × 普通文本/聊天格式 × 0/1/8 组示例。没有重新训练或更新模型权重。本轮接管同一台机器上的 MPS 后，读取本地 Qwen2.5-7B 两个版本，使用 BF16 和原始分数的贪心解码。

token 是模型处理文字的基本片段，不一定是一整词。EOS 是模型可以生成的结束标记，程序遇到它就停止。贪心解码每次选择分数最高的一个 token，不要求它的概率超过 50%。

### 1.2 读哪里，怎样读

分别检查提示末尾、自然首行末尾和固定回答前缀末尾。统一前缀为 craft 的“制作”和 support 的“支持”。**给定“支持”只为对齐测量，不能把它算作该游戏句的正确翻译。**自然输出与统一前缀诊断分别标注。

每个位置保存 28 个计算块各自的 3584 维向量，再经模型最终归一化和词表权重读取候选分数。记录完整词表的最高项、结束标记、换行和相对分数。参考 [Tuned Lens 论文](https://arxiv.org/abs/2303.08112)对读取偏差的讨论，本轮只使用未经额外训练的 logit lens，不把中间投影当成每一层的独立决定。

### 1.3 改哪里，怎样做对照

采用 [Zhang 与 Nanda 的激活替换框架](https://arxiv.org/html/2309.16042v2)：保存输入 A 的状态，运行输入 B，再把 A 在对应位置的状态放入 B，观察后续计算。我们在第 7、14、21、25 个计算块之后，只替换当前末位置一次；保留输入和其他位置。

检查双向替换、自替换、同类停止行为的自然供体及 3 个等距离随机方向。随机方向只作扰动对照，不能假定是模型自然产生的状态。停止实验继续生成最多 32 token；循环干预最多 48 token，始终允许正常 EOS。

循环历史诊断参考 [Xu 等《Learning to Break the Loop》](https://arxiv.org/pdf/2206.02369)：从真实输出提取至少连续 3 份相同 token 单元的循环，短周期不超过 64 token 的全部普通文本案例都入选。固定循环开始前的内容，接上 1/2/4/8 份单元。报告下一轮 token 的平均概率（TP）和排名第一的比例（WR），并保存真正续写。另以两种固定打乱顺序保留长度、token 多重集和最近一份单元。打乱也改变语法和语义，不能叫纯重复因素控制；本轮未复现 DITTO 训练。

### 1.4 实际完成的范围

| 项目 | 数量或状态 |
|---|---:|
| 引用的完整自然生成 | {v['behavior_rows']} 条 |
| 内部观测 | {v['observations_run']} 个位置 |
| 无精确首行 token 边界，明确跳过 | {len(v['observation_skips'])} 个位置 |
| 循环历史诊断 | {v['loop_cases']} 个案例 × 6 条历史 = {v['loop_history_probes']} 次 |
| 单点状态替换，包含对照 | {v['patches']} 次 |
| 自替换，分数和续写完全一致 | {v['self_patches']} / {v['self_patches']} |
| 等距离随机扰动 | {v['random_patches']} 次 |

上述都是同两个术语的多次测量，不是新增独立术语样本。工程验收见 [validation.json](validation.json)：来源哈希、向量形状、原轨迹下一 token、末层读数、单次 hook、自替换、随机距离和逐 token 指标复算均通过。末层读数最大绝对差 {v['max_final_lens_error']:.6g}；随机扰动距离最大相对误差 {pct(v['max_random_distance_error'])}。

## 2. 实验结果

### 2.1 少示例没有让本批 Instruct 普通文本停止续写

主任务自然生成中，Instruct＋普通文本在两个词的 0/1/8 组下全部达到 1024 token 上限；聊天格式六条全部为一个可见译词 token 加 EOS。但按期结束不等于译义正确：support 的聊天输出在 0/8 组为“支持”，1 组为“辅助”。

到达 1024 上限只证明观察窗口内没有结束，不证明无限循环。

再统一给定“制作”，读取下一步：

| 示例组数 | 普通文本的结束概率 | 聊天格式的结束概率 |
|---|---:|---:|
'''
    for shots in [0,1,8]:
        body+=f"| {shots} | {pct(fixed[('craft','plain',shots)]['next']['eos_probability'],4)} | {pct(fixed[('craft','chat',shots)]['next']['eos_probability'],4)} |\n"
    body+='''
这说明在这些输入中，“译词之后的结束竞争”随输入格式发生很大变化。它没有把系统消息、角色标记和长度逐项分开，所以不能把作用归给某个单独标记。

![统一译词之后的结束概率](figures/01_answer_boundary.png)

### 2.2 craft 出现有对照支持的双向内部干预效应

在 8 组示例的 craft 中，普通文本已输出“制作”后，把聊天条件的第 25 个计算块状态移入：

| 操作 | 下一步结束概率 | 实际下一步 |
|---|---:|---|
'''
    body+=f"| 原始普通文本 / 自替换 | {pct(forward['baseline_next']['eos_probability'],4)} | 换行，继续写 |\n"
    body+=f"| 移入聊天条件状态 | {pct(forward['next']['eos_probability'],4)} | 立即生成 EOS |\n"
    body+=f"| 同类停止行为供体 | {pct(same['next']['eos_probability'],4)} | 换行，继续写 |\n"
    body+=f"| 3 个等距离随机方向 | {pct(min(randoms),4)}–{pct(max(randoms),4)} | 全部继续写 |\n"
    body+=f'''
反向把普通文本状态移入聊天条件，结束概率由 {pct(reverse['baseline_next']['eos_probability'],4)} 降到 {pct(reverse['next']['eos_probability'],4)}，实际续写为：

```text
制作
或
手工制作
```

随后仍生成 EOS。也就是说，这次干预改变了立即结束的选择，**并没有使这条聊天回答进入长循环**。普通文本接收聊天状态时生成的是 `<|endoftext|>`，聊天原始选择的是 `<|im_end|>`；共同停止集合将两者都视为 EOS。

第 7、14、21 个位置没有取得同样的双向翻转。**support 也没有完全复制 craft 的模式**：普通文本接收聊天状态，在四个位置都没有立即结束；反向第 25 块替换会让聊天回答多生成“位”，随后结束。0↔8 组普通文本的替换同样没有把下一步改为 EOS；其中一项在换行后很快结束。完整续写和全部层/对照都在 [patch_results.csv](analysis/patch_results.csv) 与 `runs/instruct/patches.jsonl`。

![全部停止位置干预](figures/03_stopping_interventions.png)

### 2.3 循环概率会受历史影响，但没有统一的单调规律

下表是接入不同份数循环之后，**下一整轮各 token 概率的算术平均**。它不是“发生循环的样本比例”。

| 来源案例（全部普通文本） | 1 份 | 2 份 | 4 份 | 8 份 |
|---|---:|---:|---:|---:|
'''
    for key,rr in grouped.items():
        label=key.replace('qwen7b_','').replace('__',' / ')
        body+='| '+label+' | '+' | '.join(pct(r['mean_token_probability'],2) for r in rr)+' |\n'
    body+=f'''
{len(grouped)} 个案例中，有 {len(nonmonotonic)} 个至少出现一次“增加份数，平均概率反而下降”。因此，本轮不能复述成“每多重复一次，下一次就必定更容易重复”。其中一些案例在后续更多份数下又上升；详细逐 token 概率、整轮 log probability、WR 和打乱对照见 [loop_history_results.csv](analysis/loop_history_results.csv)。

旧自然行为中的 Base/support 重复水壶例题后仍自行停止；本轮 Base/craft 的 0 组情况也在重复后结束。它们进一步说明，“出现重复”和“在观察窗口内一直重复”需要分别描述。

这些案例因为已经发生重复而被选中，所以原自然轨迹中完整周期的 WR=100% 部分来自选例定义，不能作为独立的预测成功率。打乱历史和强制增加份数是额外诊断条件；循环单元可能从句子中间开始，份数指接入的完整 token 单元，不是某个词在所有前文中的总出现次数。

![循环历史份数与读数](figures/04_loop_history.png)

### 2.4 改循环末位置，与改译词末位置得到的证据不同

三个符合规则的 Instruct/craft 案例分别比较 1 与 8 份循环历史。双向、四个位置，共 {len(loop_source)} 次跨历史状态替换：{broke(loop_source)} 次在 48-token 窗口内偏离原循环，{stopped(loop_source)} 次产生 EOS。{len(loop_random)} 个等距离随机对照中，{broke(loop_random)} 次偏离、{stopped(loop_random)} 次产生 EOS。

这些次数是条件组合，不作为统计上独立的“修复率”。具体哪些偏离是继续写别的内容、哪些是 EOS，应查逐条记录与图。**仅凭这一组完整向量、单个位置的替换，不能宣布找到了专门维持循环的组件。**

1 份与 8 份两侧都已包含同一个循环。因此，把它们的状态互换，并不等于删除循环信息；零效应也不能证明该位置不参与循环。对应向量的同层距离与夹角保存在 [loop_activation_differences.csv](analysis/loop_activation_differences.csv)。

![循环中的状态替换](figures/05_loop_interventions.png)

### 2.5 计算路径有一个实测敏感点

停止位置观测与干预使用原生成方式：提示预填充，再逐 token 接入回答。循环历史诊断则将构造历史整段预填充。

对能与原始自然轨迹完全对齐的 {sensitivity['identical_history_comparisons']} 个历史末位置，发现 {len(sensitivity['next_token_disagreements'])} 个下一 token 不同；可比较的 {sensitivity['complete_next_cycles_comparable']} 轮中，平均 token 概率的最大绝对差为 {100*sensitivity['max_abs_TP_difference']:.3f} 个百分点。详见 [cached_vs_prefill.csv](analysis/cached_vs_prefill.csv)。

这证明本次执行存在计算路径敏感性。低精度舍入是可能解释，但没有做 FP32 对照，不能把原因说死。循环历史的结果按条件化诊断解释，不冒充原缓存生成轨迹；停止位置双向替换不使用这条整段重算路径。

在原缓存自然轨迹已有的完整周期中，仍有 {len(sensitivity['natural_trace_nonmonotonic_cases'])} 个案例出现非单调变化。这支持“本批不是统一单调增长”的判断，并非只在整段重算后才出现。

## 3. 从结果中可以得到的结论

1. **在这两个词和本套提示中，8 组示例不是 Instruct 普通文本发生长续写或循环的必要条件。**0 组也出现了这些行为。删示例会改变长度、内容、位置以及重复片段，不能说数量完全无影响。
2. **craft 的立即停止选择确实受到所替换状态的因果影响。**指定位置的双向替换改变了下一步和真实后续；自替换和三个等距离随机方向没有复制该效果。这比“两个向量看起来不同”更强，但只覆盖本案例和整体状态替换。
3. **第 25 块不是已经找到的通用停止开关。**这里只测试了四个位置；support 的结果不对称。不能由整块状态的干预定位某个注意力头、某个神经元，或断言差异恰好起源于该层。
4. **重复历史影响下一轮分布，但本轮不支持普遍、逐次单调的自强化叙述。**论文提供了可借用的方法和待检验假设，本地结果需要自行判断。不同历史的顺序、内容、长度与模型计算路径仍需分开考虑。
5. **让回答及时结束，与解释循环如何维持，仍是两项研究。**本轮已获得前者的局部干预证据；后者仍未定位完整电路。没有证明某段知识存放在哪里，也没有证明翻译质量普遍提高。

下一步若继续追查循环，应在更多预先选定的句子中先验证轨迹，再研究对重复历史的注意力访问或更小的组件；同时保留与此次相同的对照。上述后续未运行，不算本次完成项目。

## 文件索引

| 想看什么 | 文件 |
|---|---|
| 方法如何对应论文 | [METHODS.md](docs/METHODS.md)、[LITERATURE.md](docs/LITERATURE.md) |
| 输入、自然输出与来源 | [source_manifest.json](source_manifest.json)、`frozen/behavior_observations.jsonl` |
| 统一前缀后的数字 | [fixed_answer_readouts.csv](analysis/fixed_answer_readouts.csv) |
| 逐层读数与完整向量 | `runs/base/observations.jsonl`、`runs/instruct/observations.jsonl`、两目录的 `vectors/` |
| 同层向量距离与夹角 | [activation_differences.csv](analysis/activation_differences.csv)，距离不是原因证明 |
| 全部干预结果 | [patch_results.csv](analysis/patch_results.csv)、`runs/instruct/patches.jsonl` |
| 循环历史与数值路径核对 | [loop_history_results.csv](analysis/loop_history_results.csv)、[cached_vs_prefill.json](analysis/cached_vs_prefill.json) |
| 运行与复算验收 | [validation.json](validation.json)、`runs/*/run_manifest.json` |
| 执行时精确代码快照 | `frozen/execution_code/`；报告/派生分析脚本位于 `code/` |

所有新产物留在本实验目录，原文章和主行为实验均未修改。模型大权重身份使用路径、大小、修改时间核对，未宣称完成全量权重内容哈希。没有下载模型、付费推理或对外发表。
'''
    pilot=ROOT/'neuron_pilot'
    if (pilot/'derived_results.json').exists():
        pv=json.loads((pilot/'derived_results.json').read_text())['validation']
        assert pv['core_checks']=='PASS'
        assert (pilot/'interpretation.md').exists() and (pilot/'REPORT.md').exists()
        body=body.replace('### 1.4 实际完成的范围','### 1.4 首轮实际完成的范围')
        method='''### 1.5 补充的单元级探索

收到用户补充的论文后，另行登记并运行 FFN 候选筛查与持续抑制。用三个 craft 示例数量条件中的两个筛选，在第三个检验；K 固定为 128/1024，并加入随机对照和六条聊天翻译的功能保留检查。实际完成 48 次循环干预、288 次聊天检查。方法改编和事后发现的数值限制均在第 2.6 节说明；这部分不混入首轮“全部检查通过”的统计。

'''
        body=body.replace('## 2. 实验结果',method+'## 2. 实验结果')
        body=body.replace('## 3. 从结果中可以得到的结论',
            (pilot/'report_section.md').read_text()+'\n## 3. 从结果中可以得到的结论')
        old='下一步若继续追查循环，应在更多预先选定的句子中先验证轨迹，再研究对重复历史的注意力访问或更小的组件；同时保留与此次相同的对照。上述后续未运行，不算本次完成项目。'
        new='''6. **按论文思路找到激活变化较大的候选，并不等于找到“复读神经元”。**补充的六个候选置零条件没有一个在 96 token 内结束；唯一偏离精确周期的条件仍反复改写答案说明。候选还改变了部分聊天译词。幅度匹配随机对照没有全部通过数值验收，因此不作为严格选择性证据。

本次已做 FFN 候选抑制探索；更多独立术语、按层分别消融、注意力头、SAE、激活增强以及 Base 的神经元干预未运行。现有证据不确定训练成因，也不构成完整循环电路。'''
        body=body.replace(old,new)
        body=body.replace('| 执行时精确代码快照 |',
            '| 神经元候选补测与全部结果 | [neuron_pilot/REPORT.md](neuron_pilot/REPORT.md)、[补测验收](neuron_pilot/validation.json) |\n| 执行时精确代码快照 |')
        intro='补充的 FFN 候选抑制也未获得“保留正常任务且消除循环”的成功案例；部分随机扰动未通过幅度匹配精度验收，已明确标注。'
        body=body.replace('阅读顺序：本报告',intro+'\n\n阅读顺序：本报告')
    (ROOT/'REPORT.md').write_text(body)
    print('REPORT.md written',len(body),'characters',now())

if __name__=='__main__':main()
