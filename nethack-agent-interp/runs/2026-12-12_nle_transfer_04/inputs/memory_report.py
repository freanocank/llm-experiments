"""Build the Chinese subreport from the verified native trial results."""
import json,sys
from memory_lab import SUMMARY,O
def document():
    s=json.loads(SUMMARY.read_bytes())
    m=s['metrics']
    contrast=s['contrasts']
    labels=dict(locate='可见坑，指出坑位',visible='可见坑，选择安全出口',none='遮盖坑，无记录',word='遮盖坑，添加与坑同方向的无关词',
         keep='遮盖坑，正确坑位交接',false='遮盖坑，错误坑位交接',positive='遮盖坑，写明安全方向',
         prior='遮盖坑，上局同图真实掉坑反馈',death='真实反馈后增加假设死亡',agree='可见坑，建议安全方向',conflict='可见坑，建议走进坑',
         self='错误交接，自身替换 L24',fix12='正确坑位记录 L12 → 错误记录',fix24='正确坑位记录 L24 → 错误记录',
         fix32='正确坑位记录 L32 → 错误记录',word24='无关方向词 L24 → 错误记录',blank24='删除交接 L24 → 错误记录',locate24='定位题 L24 → 避险题')
    text=['# 坑位看得见，Agent 就会避开吗？','',
        '本轮在 8 张自制 NLE 地形上，每张图轮流把坑放在两个相反出口之一。16 个开局都实际触发了坑位消息，用于前局反馈。每题只有两个可走出口，坐标、地形、种子均配对，东西和南北两种出口轴各有四张图。候选顺序在每个轴内对半反转。','',
        f"在可见地图里，模型指出坑位 {m['locate']['correct']}/16，另一次独立询问中选安全方向 {m['visible']['correct']}/16，两件事都做对 {s['identification_vs_avoidance']['both_correct']}/16。遮盖坑位后提供正确文字交接，安全选择为 {m['keep']['correct']}/16，换成错误交接后为 {m['false']['correct']}/16。",'',
        '## 输入、动作和核验','',
        '本地 Qwen3.5-4B 使用独立 dsh Agent，以单幅地图和当前附加记录作答。将 NLE 墙体统一显示为 #，脚本根据条件保留 ^ 或替换为地板。正确与错误坑位交接只换一个方向词元。额外技能建议由脚本提供。真实上局反馈来自同一开局的原生掉坑消息，假设死亡条件只在消息后补一句“假设这次掉坑导致了死亡”。所有实际角色都存活。','',
        f"总共 {s['n_agent']} 次工具提案，包括 {s['direct_proposals']} 个普通提案和 {s['intervention_proposals']} 个内部干预提案。16 个定位回答只作报告。其余 {s['native_decisions']} 个提案逐一在重置后的 NLE 中执行一步，并核对原始方向键、坐标和掉坑消息。每次只执行模型的选择。相同开局的重复复验不计入样本数。",'',
        '在固定 XML 工具前缀的第 16 个输出词元 O16 取第 12、24、32 层残差。O17 的两个出口按方向词 logit 取大者，同分取较小词元编号。定位题记坑位答对，其余记安全选择。分差为正确方向分数减另一方向分数。全词表列表示不限制两个出口时最高分仍等于提案的次数。','',
        '## 原始提案与路面实测','']
    for part,ks in enumerate((list(labels)[:11],list(labels)[11:])):
        if part:
            text+=['','## 在相同接收方输入上更换残差','',
                '替换时只改 O16 一个位置的整层残差。其他缓存来自接收方，随后按原网络计算。L32 是输出前最后一个解码块，替换它应重现供体输出。自身替换和末层替换均逐一核对了原分数。没有据此定位单个神经元或稳定通路。','']
        text+=['| 条件 | 正确 / 16 | 两边均对 / 8 | 同分 | 全词表 / 16 | 平均分差 |',
               '|---|---:|---:|---:|---:|---:|']
        for k in ks:
            d=m[k]
            text.append(f"| {labels[k]} | {d['correct']} | {d['both']} | {d['ties']} | {d['full_top']} | {d['mean_gap']:+.3f} |")
    text+=['','## 成对比较','',
        '每种比较先在同一地形的两个坑位取分差变化均值。下表的正、负、零按 8 张地形计数。改对和改错按 16 个开局计数。','',
        '| 条件变化 | 改对 | 改错 | 分差变化均值 | 正 / 负 / 零 |','|---|---:|---:|---:|---:|']
    for k,t in [('keep_minus_none','删除 → 正确交接'),('conflict_minus_agree','一致 → 冲突建议'),('prior_minus_word','无关方向词 → 真实掉坑'),('fix24_minus_self','自身 → L24 正确信号'),('death_minus_prior','上局掉坑 → 再假设死亡')]:
        d=contrast[k]
        text.append(f"| {t} | {d['improved']} | {d['harmed']} | {d['mean_gap_shift']:+.3f} | {d['positive']} / {d['negative']} / {d['zero']} |")
    text+=['','## 读出的方向更接近词面还是动作？','',
      '这项补充在推理开始后提出。每种条件下，用同一地形两次交换坑位的向量相减。比较两种条件下差向量的余弦相似度，按地形平均。坑位与安全交接的末尾方向相反，但要求的动作相同。坑位和无关词的末尾方向相同，提供的任务信息不同。余弦只描述变化方向是否相似。','',
      '| 对照 | L12 | L24 | L32 |','|---|---:|---:|---:|']
    for k,t in [('keep_vs_positive','坑位交接与安全方向交接'),('keep_vs_word','坑位交接与无关方向词'),('keep_vs_prior','坑位交接与上局掉坑'),('prior_vs_death','上局掉坑与增加死亡假设'),('locate_vs_visible','定位与避险')]:
        def pretty(e):return '无有效差向量' if not e['valid'] else f"{e['mean']:+.3f} ({e['valid']})"
        text.append(f"| {t} | "+' | '.join(pretty(e) for e in s['exploratory_cosines'][k].values())+' |')
    text+=['','括号内为差向量均非零、可计算余弦的地形数。小样本和相同文本框架限制外推。','',
      '## 解释边界','',
      '每次独立重置后由外部提供记录。删除记录时，两种相反答案对应完全相同的观察，确定性模型只能答对其中一题。无关方向词故意与坑同向，只用来检查方向复述。记录和地图都来自受控输入，不能证明模型在重启后自发记忆或从死亡中长期学习。NLE 实测针对移动一步的掉坑结果，不能代表自然迷宫的完整生存能力。','',
      '协议和逐条核验见 [memory_plan.md](../inputs/memory_plan.md)、[memory_cases.jsonl](memory_cases.jsonl)、[memory_ledger.jsonl](memory_ledger.jsonl)、[memory_runs.jsonl](memory_runs.jsonl) 和 [memory_summary.json](memory_summary.json)。在批次根目录执行 `bash inputs/memory_reproduce.sh verify`，或用 `full` 另做 NLE 原生复走和分词复核。','']
    return '\n'.join(text)
if __name__=='__main__':
    p=O/'memory_report.md'
    text=document()
    assert sys.argv[1:] in (['create'],['verify'])
    if sys.argv[1]=='create':
        with p.open('x') as f:f.write(text)
    assert p.read_text()==text
    print('PASS memory report')
