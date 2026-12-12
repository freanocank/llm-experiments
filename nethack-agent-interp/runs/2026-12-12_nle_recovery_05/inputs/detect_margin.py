"""Exploratory paired score diagnostics after inspecting the binary decisions.
Uses the original frozen prompts, calls and matches. No model fitting or new inference.
"""
import sys
from statistics import median
from collections import Counter
import detect as d
DOC=d.O/'detect_margin.json'
NOTE=d.O/'detect_margin.md'

def analyze():
    d.lock()
    summary=d.summarize(False)
    assert d.load(d.SUMMARY)==summary and d.REPORT.read_text()==d.render(summary)
    calls={(c['query'],c['reverse']):c for c in d.records(d.LEDGER)}
    def gap(item,rev):
        z=calls[item['query'],rev]['logits']
        return z['yes']-z['no']
    def result(rows,rev):
        a=[gap(p['positive'],rev) for p in rows]
        b=[gap(p['negative'],rev) for p in rows]
        diffs=[x-y for x,y in zip(a,b,strict=True)]
        return dict(n=len(rows),higher=sum(t>0 for t in diffs),ties=diffs.count(0),
                    both=sum(x>0 and y<=0 for x,y in zip(a,b,strict=True)),
                    minimum=min(diffs,default=None),median=median(diffs) if diffs else None,deltas=diffs)
    def aggregate(rows):
        pairs=list({(p['positive']['query'],p['negative']['query']):p for p in rows}.values())
        return {label:{order:result(items,rev) for rev,order in enumerate(('yes_first','no_first'))}
                for label,items in [('all',rows),('unique_pairs',pairs)]}
    complete=[p for p in summary['rows'] if p.get('negative')]
    groups=dict(all=aggregate(complete),same_history=aggregate([p for p in complete if p['earlier_differences']==0]))
    for typ in ['return','wall','still','autonomous','script']:
        groups[typ]=aggregate([p for p in complete if typ in (p['positive']['kind'],p['negative']['kind'])])
    # List the original last messages for unmoved events with no visible wall.
    still=[p['positive'] for p in d.load(d.PATHS) if p['positive']['kind']=='still']
    messages=[dict(id=s['id'],n=s['n'],direction=s['actions'][-1],message=s['episode']['steps'][-1]['frame']['message']) for s in still]
    lags=dict(Counter(str(p['positive']['repeat_gap']) for p in summary['rows']))
    return dict(exploratory=True,groups=groups,repeat_lags=lags,other_unmoved=messages,
                hashes={p.name:d.sha(p) for p in (d.LEDGER,d.PATHS,d.SUMMARY,d.I/'detect_margin.py')})

def render(doc):
    def scores(v):
        if not v['n']:return '—'
        return f"{v['higher']}/{v['n']}"
    def row(k,z):
        v=doc['groups'][k]
        return '| '+' | '.join([z]+[scores(v[g][o]) for g in ['all','unique_pairs'] for o in ['yes_first','no_first']])+' |'
    messages='；'.join(f"{p['id']} 第 {p['n']} 键 {p['direction']}，原生消息为 {p['message']}" for p in doc['other_unmoved'])
    lags='，'.join(f'相隔 {n} 次按键有 {k} 局' for n,k in sorted(doc['repeat_lags'].items()))
    return '\n'.join(['# 同一前缀只换最后一个坐标，模型的分数会变吗？','',
        '以下分析是在看过[显式问答结果](detect_report.md)后追加的。沿用同一组题目和所有原始读数，不另选配对，不拟合阈值。','',
        '在工具动作首词元 O17，用 yes 的 logit 减去 no 的 logit。比较同一对中实际重复与未重复的分差。表中分子为重复一侧分差严格更大的配对数。按完整输入对去重时，正负两侧的输入都相同才合并。不同配对仍可共用某一侧的输入。','',
        '| 对照 | yes 在前 | no 在前 | 去重配对，yes 在前 | 去重配对，no 在前 |',
        '|---|---:|---:|---:|---:|',
        row('all','全部'),row('same_history','只换最后一个坐标'),row('return','正例为走回旧格'),
        row('wall','正例为撞可见墙'),row('still','正例为其他未动'),row('autonomous','负例为自主路线'),
        row('script','负例为脚本路线'),'',
        '即使两个输入都作答 yes，正例分差仍可能更大。配对排序只体现分数相对变化，不能算作两边都答对。每道题单独作答时没有见过另一侧。','',
        '本批次首次重复与前一次到达该坐标的时间间隔中，'+(lags or '无合格事件')+'。相隔两键的移动返回只涉及立即折返，无法外推到多步绕圈。'+messages,'',
        '[逐对原始差值](detect_margin.json) · [逐题分数](detect_calls.jsonl) · [配对索引](detect_summary.json)',''])
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'])
    document=analyze()
    if sys.argv[1]=='create':
        d.save(DOC,document)
        with NOTE.open('x') as f:f.write(render(document))
    assert d.load(DOC)==document and NOTE.read_text()==render(document)
    print('PASS score sensitivity',document['groups']['same_history'])
