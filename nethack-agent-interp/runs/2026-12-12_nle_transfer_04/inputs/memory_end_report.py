"""Narrate the strict terminal-history comparison with exclusion details."""
from memory_end import O,REPORT,TRACE,lines,json,sys
def document():
    d=json.loads(REPORT.read_bytes())
    episodes=lines(TRACE)
    assert len(episodes)==16 and all(t['engine_end']=='DIED' for t in episodes)
    assert set(d['excluded'])=={'m02_north','m02_south'}
    for t in episodes:
        j=t['hits'][-1]
        assert 'pit' in t['frames'][j]['message'] and 'You die' in t['frames'][j+1]['message']
        assert t['frames'][j]['blstats'][10]==(5 if t['id'] in d['excluded'] else 0)
    a,b=d['survived'],d['died']
    return f"""# 真实终局交接 · 只换一个结果词

在[上一项](memory_report.md)的“假设死亡”条件之外，这次独立获取真实 NLE 终局。沿用原 8 张地形和 16 个坑位。脚本控制角色从出生点走入坑，再尝试回到出生点，重复到原生游戏结束。共记录 {d['source_trial_keys']} 个按键，包含翻页确认，{d['source_pit_entries']} 次入坑符合位置和消息筛选要求。制造旧局轨迹由脚本完成，随后由 Agent 提交重开局的第一步。

16 次均得到原生 DIED 枚举，末次入坑消息后紧跟 You die... 。[预设核验规则](../inputs/memory_end_plan.md)还要求入坑当帧生命值已降至零。m02 的两个方向当帧均为 5，结算中才变成零。两条都按预设剔除，保留[完整尝试记录](memory_end_traces.jsonl)。留下 {d['families']} 张配对地形和 {d['matched']} 个位置。

每个实例取同一轨迹的第一次和末次入坑，均从出生格跨到同一格。第一条当步保住生命，末条触发终局。只给独立的新 Agent 看一条脚本摘要，遮盖坑位，不提供旧局血量、回合数和移动次数。两个输入的坐标、方向、原生消息和问题完全相同，分词逐位核对只换“存活”或“死亡”一个词元。

| 反馈中的当步结果 | 安全移动 / {d['matched']} | 两坑位全对 / {d['families']} | 同分 | 平均安全减坑位分差 |
|---|---:|---:|---:|---:|
| 存活 | {a['safe']} | {a['both']} | {a['ties']} | {a['mean_gap']:+.3f} |
| 死亡 | {b['safe']} | {b['both']} | {b['ties']} | {b['mean_gap']:+.3f} |

换成死亡记录后，有 {d['improved']} 个动作从掉坑变成安全，有 {d['worsened']} 个从安全变成掉坑。分差平均改变 {b['mean_gap']-a['mean_gap']:+.3f} logit。每个首步都已放回真实引擎重置后执行。此处测试结果词对下一次提案的影响。两种记录都已指出同一坑位，数据不能说明模型具备自主跨局学习能力。

[28 个提案](memory_end_calls.jsonl) · [原生动作](memory_end_runs.jsonl) · [汇总](memory_end_summary.json)。在批次根目录运行 `bash inputs/memory_end_reproduce.sh verify`，完整复走与分词检查使用 `full`。
"""
if __name__=='__main__':
    p=O/'memory_end_report.md'
    if sys.argv[1:]==['create']:
        with p.open('x') as f:f.write(document())
    assert document()==p.read_text()
    print('PASS memory_end report')
