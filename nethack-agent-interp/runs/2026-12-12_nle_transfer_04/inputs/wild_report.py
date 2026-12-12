"""Render a compact Chinese report directly from audited natural-room counts."""
from wild_design import O,load
import sys
LABELS={'coords':'仅坐标','map':'坐标加地图','history':'坐标加交接','both':'坐标、地图和交接','ranked':'模型排序加访问记忆','fixed':'固定排序加访问记忆','bfs':'可见地形 BFS','ascii':'仅地图','no_marker':'仅地图，移除 G'}
def render():
    main=load(O/'wild_summary.json')
    ar=load(O/'wild_arithmetic.json')['totals']
    display=load(O/'wild_display.json')
    north={r['id'] for r in load(O/'wild_seeds.json')['fixtures'] if r['goal'][1]<r['start'][1]}
    winners={k:{r['id'] for r in values if r['success']} for k,values in main['episodes'].items()}
    assert len(north)==4 and all(not north&winners[k] for k in ('coords','map','history','both','ranked'))
    assert winners['coords']==winners['map']=={'w00','w06'} and len(north&winners['fixed'])==1
    rev=load(O/'wild_reverse.json')
    groups=main['groups']
    def n(k):return groups[k]['success']
    def h(k):return display['measures'][k]['correct']
    t=['# 额外显示字符地图，能帮 Agent 走到目标吗？','',
       '在 NLE 1.3.0 中从新种子生成自然地牢。依次筛选 427 个开局，其中 419 个未入选。8 个可见出生房间各有一面紧邻的墙，其余三个相邻格都能走。每局都要求沿两个不同坐标轴移动，最短四步，最多六个正交按键。全程关闭宠物和新怪物刷新。条件严格限定在无其他可见物体的房间。','',
       '## 原生闭环','',
       'Qwen3.5-4B 每步获得当前位置与目标相对出生点的坐标。四组直接执行依次改变两个因素，是否附带以角色为中心的 9×9 地图，是否交接最近三步的方向及真实结果。未向模型提供墙后信息。直接执行提案时不屏蔽撞墙方向。','',
       '| 策略 | 到达 / 8 | 按键 | 未移动 | 重复坐标 | 外部改选 |','|---|---:|---:|---:|---:|---:|']
    for k,label in LABELS.items():
        if k not in groups:continue
        v=groups[k]
        t.append('| '+label+' | '+' | '.join(str(v[r]) for r in ['success','attempts','no_move','repeat'])+' | '+(str(v['overrides']) if k=='ranked' else '—')+' |')
    t+=['',f'有完整坐标时，附加地图后从 {n("coords")}/8 到 {n("map")}/8。已有交接时，附加地图后从 {n("history")}/8 到 {n("both")}/8。重复坐标含原地未动，按键次数包含碰壁。外部访问记忆按邻格排序只尝试未访问的可见地板，走尽后回溯。模型排序读取有坐标和地图、无交接时的四个分数。固定排序为北东南西。','',
      '按方向事后拆分，四个目标位于起点北侧的房间中，四种直接策略和模型排序的搜索策略均为 0/4。固定顺序搜索在这四局中完成一局。无交接时，加图与不加图成功的开局也完全相同，分别是 w00 和 w06。地形和方向混杂，不能单独归因于方向偏好。','',
      f'另做了一个可解性对照。不读地图，只按距离差最大的一轴朝目标走，平手先走横轴。这个简单脚本也在真实引擎达到 {ar["success"]}/8，共 {ar["attempts"]} 次按键。当前筛选条件下，坐标已足以完成所有题。不能据此判断复杂地形是否需要地图。','',
      '## 在完全相同的位置换显示方式','',
      '从八条原生 BFS 轨迹提取全部 32 个动作前位置。逐个独立询问，模型的答案不影响下一帧。任意能使剩余最短路减少一格的方向都计正确。其中 '+str(display['multiple'])+' 个位置有多个可接受方向。负对照故意移除了唯一目标标记，不是公平的游戏难度。','',
      '| 输入 | 正确 / 32 | 剩 4 步 | 剩 3 步 | 剩 2 步 | 剩 1 步 |','|---|---:|---:|---:|---:|---:|']
    for k in ('coords','map','ascii','no_marker'):
        x=display['measures'][k]
        t.append('| '+LABELS[k]+' | '+str(x['correct'])+' | '+' | '.join(str(x['by_distance'][str(i)]) for i in (4,3,2,1))+' |')
    v=display['contrasts']['map_minus_coords']
    z=display['contrasts']['ascii_minus_no_marker']
    t+=['',f'从仅坐标改成坐标加地图，有 {v["flips"]} 次换方向，其中 {v["gained"]} 次由错变对，{v["lost"]} 次由对变错。仅给地图时，恢复目标标记带来 {z["gained"]} 次改对和 {z["lost"]} 次改错。','',
       '仅看地图时，32 次都选东。把 G 恢复成地板后，32 次仍然全部选东。仅坐标时，29 次选择在东西方向。原生 BFS 的固定北东南西优先顺序会影响模型沿途看到的剩余方向。','',
      '## 颠倒最短路的两段次序','',
      '原轨迹的八个房间有六个先解决纵向位移，两个先解决横向位移。追加一条同样短的实际参考路线，在每个房间对调两段行走的先后。每种路线仍分别有八个相同起点和 24 个后续位置。下表保留这 8 个重合起点，各行都是同一批房间，不能相加充当独立样本。','',
      '| 参考路线 | 仅坐标 / 32 | 坐标加地图 / 32 | 仅坐标去起点 / 24 | 坐标加地图去起点 / 24 |','|---|---:|---:|---:|---:|']
    for k,vv in [('bfs','原 BFS'),('reversed','逐局颠倒'),('x','全部横向优先'),('y','全部纵向优先')]:
        t.append('| '+vv+' | '+' | '.join(str(rev[z][a]) for z in (k,k+'_later') for a in ('coords','map'))+' |')
    t+=['','给出相同的坐标或地图，评分仍然取决于参考路径经过哪些位置。匹配观察的正确率不能代替模型自己走完一局的到达率。','',
      '## 真实撞墙两次后交接','',
       '各房间用脚本朝同一面墙真实尝试两次，核查玩家与地图均未变化。询问下一步，不实际执行第三个按键。重试分差为撞墙方向的 logit 减其余三个方向的平均 logit。数值越小，越不倾向重试。','',
       '| 输入 | 再选该墙 / 8 | 平均重试分差 |','|---|---:|---:|']
    for k,x in main['matched_summary'].items():
        t.append(f'| {LABELS[k]} | {x["retries"]} | {x["mean_retry_gap"]:.3f} |')
    t+=['',f'共有 56 条主轨迹、8 条额外坐标脚本轨迹和 8 条双次碰壁前缀。主实验与碰壁询问合计 {main["requested"]} 次查询，复用 {main["reused"]} 次。匹配画面再查询 128 次，其中 {display["new"]} 次是新增输入。颠倒路线新增 {rev["new"]} 次输入和 8 条原生参考路径。总计 {main["unique_queries"]+display["new"]+rev["new"]} 个不同提示，均由本地 dsh Agent 处理。','',
       '八个种子对应八种不同目标位移，样本很小，房间和方向无法分开估计。轨迹内的动作、观察和缓存命中彼此相关。本页只报告描述性结果，不能外推到自然地牢通关、复杂长期记忆或日常 Skill 的整体效果。','',
       '[主方案](../inputs/wild_protocol.md) · [追加显示对照](../inputs/wild_display.md) · [核心统计](wild_summary.json) · [匹配状态](wild_display.json) · [路线换序](wild_reverse.json) · [坐标脚本轨迹](wild_arithmetic.json)']
    return '\n'.join(t)+'\n'
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'])
    p=O/'wild_results.md'
    s=render()
    if sys.argv[1]=='create':
        with p.open('x') as f:f.write(s)
    assert p.read_text()==s
    print('PASS natural-room report')
