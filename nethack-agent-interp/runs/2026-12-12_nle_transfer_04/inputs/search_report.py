"""Render the Chinese study note only from verified search ledgers."""
import json,sys
from policy import O,lines
from search_verify import margin
from search_world import ORDER
DEST=O/'search_report.md'

def report():
    q=json.loads((O/'search_summary.json').read_bytes())
    h=json.loads((O/'search_secret_summary.json').read_bytes())
    raw={(r['id'],r['condition']):r for r in lines(O/'search_agent.jsonl')}
    assert len(raw)==264 and q['nle_one_step']==240 and q['patches']==624
    names=dict(A='只给图和来路',B='加侧路摘要',C='三次抵墙',D='抵墙加侧路摘要',
        P='连续前进',L='前进、退回、再前进',G='抵墙加规则',H='交接文字代替日志',R='抵墙，颠倒枚举顺序',J='前进加规则')
    arms=q['arms']
    c,p,l,g,j,handoff,rev=[arms[k]['search'] for k in 'CPLGJHR']
    prim=q['primary']
    count=q['count']
    def paired(a,b):
        pairs=[(r,raw[i,b]) for (i,z),r in raw.items() if z==a]
        flips=[(r,s) for r,s in pairs if r['action']!=s['action']]
        return len(flips),sum(margin(r)!=0 and margin(s)!=0 for r,s in flips)
    cp=paired('C','P')
    output=[f'''# 碰到墙后，Agent 会改用搜索吗？

本机 Qwen3.5-4B 在同一位置看见同一张地图，最近三次都撞墙时，24 个画面中有 **{c} 个选择搜索**。把历史换成同方向连续走了三步，搜索数为 **{p}**。两者有 {cp[0]} 次改选，其中两边分数都没有并列的有 {cp[1]} 次。三步内包含一次折返时则有 {l} 次搜索。

## 输入、选择与引擎

每个新 dsh Agent 只看当前 9×9 字符图、原路方向和指定线索。实验用 12 个新生成的背景，每个各开闭一个侧格，朝向均衡。NLE 1.3.0 从同一出生格分别实际走出三种历史。三次撞墙不移动，也不消耗原生回合。三个历史分支最后的玩家位置相同，引擎时间可能不同，时间没有传给 Agent。两个历史对比中，C 与 P 的输入只换掉三个表示位移的 0/1 词元，L 与 P 只换掉一个朝向词元。

工具调用固定 XML 的前 16 个输出词元，O16 换行后在 O17 比较 search 和 move 各一个词元，平分按较小词元编号选 search。两者共享前后格式。每条动作都由 dsh 工具接收，随后重置并在 NLE 中重放原生历史，再执行提案。search 触发一次 s，move 有侧路就沿侧路走，否则退到来路。两者都实际消耗一回合。方向映射由脚本完成。表中搜索总数减去平分数，就是换成平分优先移动时的搜索总数。主试验没有安排暗门，不能以发现暗门与否评判选择正误。

| 条件 | 提供的信息 | 搜索 /24 | 无侧路 /12 | 有侧路 /12 | 平分 | 平均搜索分差 |
|---|---|---:|---:|---:|---:|---:|''']
    for a in 'ABCDPLGHJR':
        x=arms[a]
        output.append(f"| {a} | {names[a]} | {x['search']} | {x['dead_search']} | {x['side_search']} | {x['ties']} | {x['mean_margin']:+.4f} |")
    output.append(f'''
另有 24 条独立的 I 条件，直接询问原路以外有几个可走邻格，工具选项是 zero 和 one。模型答对 {count['correct']}/24，同一背景下两次都答对 {count['both']}/12，选 one 共 {count['one']} 次。该条件只观察回答，不向 NLE 发送动作。

## 四个预先指定的分数比较

每次提案的搜索分差为 logit(search) 减 logit(move)。先在每个背景内求对比，再按背景平均。区间按朝向分层，重抽完整背景两万次。双侧精确符号检验舍去零值，以四项 Holm 校正控制误报。区间针对均值，检验针对非零背景中方向是否平衡。

| 比较 | 平均分差变化 | 95% 区间 | 正 / 负 / 零 | 原始 p | 校正 p |
|---|---:|---:|---:|---:|---:|''')
    for k,n in [('blocked','抵墙减前进 C−P'),('loop','折返减前进 L−P'),('terrain','A 无侧路减有侧路'),('rule','规则交互 (G−J)−(C−P)')]:
        x=prim[k]
        output.append(f"| {n} | {x['mean']:+.4f} | [{x['ci95'][0]:+.4f}, {x['ci95'][1]:+.4f}] | {x['pos']} / {x['neg']} / {x['zero']} | {x['sign_p']:.5f} | {x['holm']:.5f} |")
    s=[n for n,k in zip(['抵墙','折返','侧路','规则交互'],['blocked','loop','terrain','rule']) if prim[k]['holm']<=.05]
    note='校正后通过 0.05 门槛的是'+ '、'.join(s)+'。' if s else '四项均没有通过校正后的 0.05 门槛。'
    output.append(f'''
{note} 条件 G 和 J 明文要求三次不动才搜索，其他情况继续移动。按这条规则，两边都照做的只有 {sum(raw[i,'G']['action']=='search' and raw[i,'J']['action']=='move' for i,a in raw if a=='C')}/24。规则提高搜索的频率和规则提高对两种情境的区分度是两个问题。

同一受阻历史，交接成一句自然语言后有 {handoff} 次搜索。只交换工具枚举里的两项顺序就有 {rev} 次搜索，相对 C 改选 {paired('R','C')[0]} 次。交接版本还改变了措辞和长度，不能把差异单独归因于记忆。所有历史都从外部提供，实验没有检验模型能否跨会话自行记住先前行动。

## 哪些层可以转移历史影响？

每次仅在 O16 位置把指定层块输出的 2,560 维向量换成同一画面、另一段历史的值，保留接收方缓存，重新计算后续块。表中值是换入后的搜索分差减接收方原分差。C → P 表示把受阻状态的向量放进前进状态。括号里是 24 次中改变候选选择的次数。

| 层号 | C → P | P → C | L → P |
|---:|---:|---:|---:|''')
    for layer in range(4,33,4):
        cells=[]
        for tag in ['P<-C','C<-P','P<-L']:
            x=q['transfer'][tag][str(layer)]
            cells.append(f"{x['mean']:+.4f} ({x['switches']})")
        output.append(f"| {layer} | "+' | '.join(cells)+' |')
    output.append('''
身份对照在第 4 层用自身向量替换，逐分数复现原始输出。末层整向量交换必须复现供体输出，作为流程阳性校验。这里的转移同时可能携带历史文本、动作偏好等多种信息。不能据此定位到某个独立的搜索神经回路，也没有把交换重评分计作游戏执行。

### 探索性线性读出

用冻结的 O16 向量做三折岭分类。一次留出四个完整背景，含四种朝向。训练向量按训练均值中心化，惩罚系数为训练 Gram 矩阵的平均对角元。每个任务中两个标签数量相同，分数在容差内平分归第二类。交换每个背景内成对标签的全部 4,096 种组合只作描述，详见统计文件。下表给出预先列出的全部层，未按测试精度选层。

| 层号 | A 读出有无侧路 /24 | I 读出有无侧路 /24 | 读出 C 或 P /48 | 读出 L 或 P /48 |
|---:|---:|---:|---:|---:|''')
    for layer in range(4,33,4):
        v=q['exploratory_probes']
        output.append(f"| {layer} | "+' | '.join(str(v[t][str(layer)]['correct']) for t in ['A_dead_side','I_dead_side','C_P','L_P'])+' |')
    output.append(f'''
## 搜索一次和让工具连续搜索，结果差多少？

这是看过部分主试验后才加入的补充，先另外锁定脚本。换成有原生暗门的 NLE 地图，保留相同的显示、来路和位移历史。摄取 72 个启动分支，各跑移动一次和连续搜索，最多 20 次，发现即停。调用策略复用相同显示下的确定性提案。只有选择 search 时才执行连续搜索。没有让模型在每一次重复按键后重新决策。每列分母均为 24 张画面，包含 12 个种子，列间共享轨迹。

| 触发条件 | 触发数 | 1 次内发现 | 3 次内 | 5 次内 | 10 次内 | 20 次内 |
|---|---:|---:|---:|---:|---:|---:|''')
    def row(title,x):
        output.append(f"| {title} | {x['trigger']} | "+' | '.join(str(a) for a in x['discovered'])+' |')
    row('每次都搜，受阻历史',h['always']['C'])
    for a in 'ABCDPLGHJR':row(a+' '+names[a],h['arms'][a])
    output.append(f'''
主试验中 C 条件触发 {c} 次搜索。在带暗门的同屏对照中，触发后只按一次，在 24 个位置中发现 {h['arms']['C']['discovered'][0]} 次。自动重复至发现或上限时发现 {h['arms']['C']['discovered'][-1]} 次，共用了 {h['arms']['C']['native_search_calls'][-1]} 个搜索按键。更多搜索消耗更多游戏回合。只有 {h['floor_behind']}/24 张图在门后紧接地板，实验只测发现门，不能把发现次数解读为开拓新区域或通关。

## 复核

原始条件见 [实验计划](../inputs/search_plan.md)。[主统计](search_summary.json) 与 [暗门结果](search_secret_summary.json) 保留逐项读数。本批次可用 `bash inputs/search_reproduce.sh full` 同时核验静态读数和原生引擎。完整归档含 24 个画面、264 次 Agent 调用、624 项移植或自换读数、2,112 个 BF16 向量、240 次真实 NLE 动作和 72 组暗门对照。

原始 04 批次的首次预检在模型答题之前因为把完整工具调用长度误写为 29 而中止。实际长度是 27，动作词元始终为 O17。旧脚本和旧锁分别以 search_preflight.py、search_preflight.json 留档，空账本和异常记在 search_preflight.log。只修正该断言后重新锁定，再采集全部结果。

从本批次目录使用 Python 和 NumPy 重算主统计、暗门结果及本文。额外在 NLE 环境执行 search_world.py verify 和 search_secret.py native 核验引擎，在 MLX 环境执行 search_verify.py tokenizer 核对全部分词。
 
```bash
python3 -B inputs/search_verify.py verify
python3 -B inputs/search_secret.py verify
python3 -B inputs/search_report.py verify
```
''')
    return '\n'.join(output).replace('\n \n','\n\n')
if __name__=='__main__':
    assert sys.argv[1:] in (['create'],['verify'])
    s=report()
    if sys.argv[1]=='create':
        with DEST.open('x') as f:f.write(s)
    assert s==DEST.read_text()
    print('PASS search report')
