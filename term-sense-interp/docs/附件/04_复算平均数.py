from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[2]
import statistics as st
rows=[json.loads(line) for line in (ROOT/'results/analysis/itemvar_itemvar-15b.jsonl').read_text().splitlines() if line.strip()]
per={}
for r in rows:
    if r['margin_readout'] is not None:
        per.setdefault(r['term'],{})[(r['src'],r['condition'])]=r['margin_readout']
pairs=[]
for term,v in sorted(per.items()):
    keys=[(src,c) for src in ('sent1','sent2') for c in ('cond1_default','cond2_gaming')]
    if all(k in v for k in keys):
        pairs.append((v[('sent1','cond2_gaming')]-v[('sent1','cond1_default')],v[('sent2','cond2_gaming')]-v[('sent2','cond1_default')]))
a=[x for x,y in pairs];b=[y for x,y in pairs]
effect=st.mean(a+b)
scaled_sd=st.pstdev([y-x for x,y in pairs])/(2**0.5)
print('来源: 原始itemvar产物；重新计算，不加载模型')
print('可配对术语数:',len(pairs))
print('第一组平均:',format(st.mean(a),'.4f'))
print('第二组平均:',format(st.mean(b),'.4f'))
print('正确合并平均:',format(effect,'.4f'))
print('旧的多除一次结果:',format(effect/2,'.4f'))
print('脚本定义的句子差异波动量:',format(scaled_sd,'.4f'))
print('波动量/平均效应绝对值:',format(scaled_sd/abs(effect),'.4f'))
