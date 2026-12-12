"""Independent four-prompt contrast and a small descriptive table."""
import json,sys
from pathlib import Path
from statistics import mean
O=Path(__file__).resolve().parents[1]/'outputs'
def rows(p):
    return [json.loads(x) for x in (O/p).read_text().splitlines()]
def analyze():
    tests=json.loads((O/'swap.json').read_bytes());stats=tests['summary']
    data=[]
    for raw,old,ref in zip(rows('swap.jsonl'),rows('calls.jsonl'),tests['rooms'],strict=True):
        assert raw['id']==old['id']==ref['id']
        margins=[];hits=0
        for k in ['oA','oB','sA','sB']:
            r=raw[k];q=r['messages'][1]['content'];grid=[s.split() for s in q.splitlines()[3:12]]
            assert len(grid)==9 and all(len(s)==9 for s in grid)
            assert '本轮目标是 '+k[1]+'。' in q
            labels={grid[y][x]:d for x,y,d in [(4,2,'north'),(6,4,'east'),(4,6,'south'),(2,4,'west')]}
            v=r['logits'];good=labels[k[1]];bad=labels['A' if k[1]=='B' else 'B']
            margins.append(v[good]-v[bad]);hits+=r['action']==good
            assert r['agent']['actions']==[r['action']]
        a,b,c,d=margins
        assert a+b==ref['u'] and c+d==-ref['v'] and sum(margins)/2==ref['interaction']
        assert hits==ref['correct'] and sum(v>0 for v in margins)==ref['strict']
        data.append((ref['id'],a+b,c+d,sum(margins)/2,hits))
    assert len(data)==24 and mean(t[3] for t in data)==stats['mean']
    assert sum(t[1]>0 and t[2]>0 for t in data)==stats['both']
    assert sum(t[4] for t in data)==stats['correct']
    s=stats
    doc=['# 追加对照 · 同一张图交换 A 和 B','',
      '看到主结果后单独设计。在原坐标句下，每间房各问 A、B 两次，其中一对图上标记互换。只改地图上的两个词元。96 次重新采集，包含原输入重测 48 次。这 24 间与主批相同。','',
      f"原输入重测时，四向分数完全相同 {s['score_repeat']}/48 次，动作相同 {s['action_repeat']}/48 次。全部 96 次的实际首步正确 {s['correct']}/96。",'',
      '每张图先算朝 A 的分数减朝 B 的分数，再看问 A 相比问 B 时这个分差增加多少。下表两列都按各自地图的实际方向计正。两列均值是目标标签与地图标记的交互量。仅有固定字母偏好时，交换标记会使两列互相抵消。','',
      f"交互量正/负/零共 {s['positive']}/{s['negative']}/{s['zero']} 间，平均 {s['mean']:.4f}。两列都严格为正的有 {s['both']}/24 间。仅比较通往 A 和 B 的两个方向，四次都严格排对的有 {s['all4']}/24 间。两列半差的平均绝对值是 {s['abs_bias']:.4f}，固定偏好也可能存在。",'',
      '|房间|原图分差增量|交换图分差增量|两图均值|实际正确次数 /4|','|---|---:|---:|---:|---:|']
    doc += ['|%s|%.4f|%.4f|%.4f|%d|'%r for r in data]
    doc+=['','分差向正确一侧移动并不要求正确方向排第一。该交互也可能来自标签匹配或版面位置，无法定位具体内部机制。','',
          '[方案](../inputs/swap_plan.md) · [原始回执](swap.jsonl) · [明细](swap.json) · [主批](results.md)','']
    return '\n'.join(doc)
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'])
    doc=analyze();path=O/'swap.md'
    if sys.argv[1]=='create':
        with path.open('x') as f:f.write(doc)
    assert path.read_text()==doc
    print('PASS map-derived target margins for all 96 additional records')
