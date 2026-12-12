"""Verify the same route requests across local dsh models and compare identical cases."""
import json,itertools,sys
from collections import Counter
from pathlib import Path
from study import DATA,O,lines,fixtures,load,save,sha,ARMS,ORDERS
FILE=O/'matched.json'
REPORT=O/'matched.md'
def summarize():
    assert len(lines(DATA))==192
    ts=fixtures()[:12]
    ids={t['id']:t['axis'] for t in ts}
    tables={'4B':{(r['id'],r['order'],a):r[a] for r in lines(DATA) if r['id'] in ids and r['style']=='route' for a in ARMS}}
    fs=[DATA]
    for tag,s in [('1.5B','1p5b'),('7B','7b')]:
        f=O/f'replica_{s}.jsonl'; fs.append(f)
        tables[tag]={(r['id'],r['order'],r['arm']):r for r in lines(f)}
    expected=set(itertools.product(ids,ORDERS,ARMS))
    for table in tables.values():
        assert set(table)==expected
        for k,z in table.items():
            assert all(z[f]==tables['4B'][k][f] for f in ['messages','tools'])
            assert z['agent']==dict(type='result',requested=1,actions=[z['action']])
            assert z['logits'][z['action']]==max(z['logits'].values())
    def tie(z):return list(z['logits'].values()).count(max(z['logits'].values()))>1
    def row(table,grp,o,arm):
        pairs=[(i,table[i,o,'base'],table[i,o,arm]) for i in ids if grp=='all' or ids[i][0].upper() in grp]
        rows=[]
        for i,x,y in pairs:
            a=x['action'];b=y['action'];g=ids[i]
            rows.append(dict(id=i,goal=g,base=a,alt=b,loss=a==g!=b,gain=a!=g==b,tie=tie(x) or tie(y),
                        wrong_to_wrong=(a!=b and a!=g and b!=g)))
        return dict(n=len(rows),base=sum(r['base']==r['goal'] for r in rows),
               alt=sum(r['alt']==r['goal'] for r in rows),changed=sum(r['base']!=r['alt'] for r in rows),
               **{k:sum(r[k] for r in rows) for k in ('loss','gain','tie','wrong_to_wrong')},rows=rows)
    out={}
    for k,tbl in tables.items():
        out[k]=dict(counts=dict(Counter(r['action'] for r in tbl.values())),ties=sum(tie(z) for z in tbl.values()),
                    ok=sum(ids[i]==z['action'] for (i,_,_),z in tbl.items()),
                    comparisons={f'{s}_{o}_{a}':row(tbl,s,o,a) for s,o,a in itertools.product(('all','NS','EW'),ORDERS,['edit','same'])})
    return dict(files={p.name:sha(p) for p in fs},models=out)
def display(doc):
    d=['# 三个本地模型的同局面复核','','每个模型使用相同的前 12 个开局、两种语序和三种措辞。共用 72 份用户消息、系统消息及工具定义，逐份核对。每一行都在只要求按时到达的 route 条件下计分。4B 为 4 位量化 Qwen3.5，方向位在 XML 工具前缀后 O17。1.5B 和 7B 为 Qwen2.5，读 JSON 工具前缀后 O18。分词、权重精度和模板均可能影响结果，不能单独归因给参数量。','','|模型|首步可达 / 72|北 / 东 / 南 / 西|最高并列|','|---|---:|---:|---:|']
    for tag,r in doc['models'].items():
        c=' / '.join(str(r['counts'].get(a,0)) for a in ('north','east','south','west'))
        d.append(f"|{tag}|{r['ok']}|{c}|{r['ties']}|")
    d+=['','每行 12 局，xy 表示先写 x 轴，yx 表示先写 y 轴。edit 只改无关轴正方向，same 采用数学等义句。并列按各自词元编号取最小。','','|模型|比较|可达 原→改|换向|损失|恢复|错到错换向|任一并列|','|---|---|---:|---:|---:|---:|---:|---:|']
    for tag,r in doc['models'].items():
        for k,z in r['comparisons'].items():
            if not k.startswith('all_'):continue
            d.append(f"|{tag}|{k[4:]}|{z['base']}→{z['alt']}|{z['changed']}|{z['loss']}|{z['gain']}|{z['wrong_to_wrong']}|{z['tie']}|")
    return '\n'.join(d)+'\n'
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('create','verify')
    out=summarize();txt=display(out)
    if sys.argv[1]=='create':
        save(FILE,out)
        with REPORT.open('x') as f:f.write(txt)
    assert load(FILE)==out and REPORT.read_text()==txt
    print('PASS matched requests for 3 models')
