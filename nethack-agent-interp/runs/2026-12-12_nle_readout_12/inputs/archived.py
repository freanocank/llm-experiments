"""Descriptive checks of the locked four-way decoder on previously collected paired requests."""
import sys
from probe import I,O,lines,decode,save,load,DIR,sha
from wild_design import P8,P10,P9,OPPOSITE
OLD=[P8/'outputs'/n for n in ('contrast_calls.jsonl','generalize_1p5b.jsonl','generalize_7b.jsonl')]+[P9.parent/'swap.jsonl',P10.parent/'interventions.jsonl']
def pairs():
    ts={z['id']:z['axis'] for z in load(P8/'outputs/contrast_seeds.json')['fixtures']}
    saved={r['id']:r for r in lines(OLD[0])}
    for i,name in enumerate(('4B','1.5B','7B')):
        if i:
            ext={(r['id'],r['condition']):r['answer'] for r in lines(OLD[i])}
            assert len(ext)==144
        for tid,t in ts.items():
            group=[]
            for x in 'AB':
                k=x+'_base';r=saved[tid][k] if not i else ext[tid,k]
                assert r['messages']==saved[tid][k]['messages']
                group.append(r)
            yield '08_'+name,t,group
    ts={z['id']:z['axis'] for z in load(P9)['fixtures']}
    for r in lines(OLD[3]):
        for layout in 'os':
            g=ts[r['id']]
            yield '09_4B',g if layout=='o' else OPPOSITE[g],[r[layout+x] for x in 'AB']
    archive={(r['id'],r['suite'],r['key']):r for r in lines(OLD[4]) if r['suite']!='prior'}
    for (i,s,k),v in archive.items():
        if k[1]=='B':continue
        u=archive[i,s,k[0]+'B'];assert u['goal']==OPPOSITE[v['goal']]
        yield '10_'+s,v['goal'],[v['base'],u['base']]
def compute():
    out={}
    for s,t,rs in pairs():
        a=out.setdefault(s,dict(n=0,raw=0,delta=0,both=0,tied=0))
        results=[]
        for j,r in enumerate(rs):
            x=r['logits'];y=rs[1-j]['logits'];ids=r.get('candidate_ids',DIR)
            order=sorted(ids,key=ids.get);assert decode(x,None,order)==r['action']
            goal=OPPOSITE[t] if j else t
            diff=[x[z]-y[z] for z in order];a['tied']+=diff.count(max(diff))>1
            a['n']+=1;a['raw']+=int(r['action']==goal)
            results.append(decode(x,y,order)==goal)
        a['delta']+=sum(results);a['both']+=all(results)
    assert [v['n'] for v in out.values()]==[48,48,48,96,96,96]
    return dict(results=out,source_sha256={str(f.relative_to(I.parents[1])):sha(f) for f in OLD})
def report(d):
    s=['# 同一读出规则在过去回执上的表现','',
       '补充描述，只用原坐标句和已保存的方向分数。目标在相反方向，提示词垂直于两目标。按第十二轮相同的四向差分规则重新取最大分，没有限制输出候选。并列按各自模型的词元编号处理。','',
       '|批次与模型|请求数|原始正确|差分正确|差分两问都对|差分最高并列|','|---|---:|---:|---:|---:|---:|']
    for k,v in d['results'].items():
        s.append(f"|{k}|{v['n']}|{v['raw']}|{v['delta']}|{v['both']}/{v['n']//2}|{v['tied']}|")
    s+=['','08 三种模型在相同的 24 间房、相同用户内容上测试，工具前缀与量化不同。1.5B 和 7B 为 Qwen2.5，4B 为 Qwen3.5。09 和 10 为 4B，各 24 间并交换标记。10 的 old 和 novel 共用地图。此处使用历史数据，不能由型号差异推断规模效应，不能把重复请求视作独立地图。','',
        '[第十二轮预设检验](readout.md) · [上游哈希](archived.json)','']
    return '\n'.join(s)
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'])
    d=compute();p=O/'archived.json';s=report(d);f=O/'archived.md'
    if sys.argv[1]=='create':
        save(p,d)
        with f.open('x') as stream:stream.write(s)
    assert load(p)==d and f.read_text()==s
    print('PASS retrospective readout',d['results'])
