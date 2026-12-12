"""Exploratory leave-one-goal-axis-out linear decoders. Uses only local records."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import sys
import numpy as np

I = Path(__file__).resolve().parent
O = I.parent/'outputs'
AXES = ('north','east','south','west')
LEVELS = (12,24,32)
CLASSES = dict(budget=[2,4,6], relative=['slack','tight'], distance=[2,4])
TOOLS = {'number':'只看数字', 'L12':'第 12 层', 'L24':'第 24 层', 'L32':'第 32 层'}
VEC = O/'swap_vectors.npz'
SEEDS = O/'wild_seeds.json'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def decode_bits(bits):
    """BF16 sign, exponent and fraction occupy the high half of IEEE binary32."""
    assert bits.dtype.kind=='u' and bits.dtype.itemsize==2
    x = (bits.astype(np.uint32).ravel() << 16).view(np.float32)
    assert x.size>0 and np.isfinite(x).all()
    return x.astype(np.float64)


def load():
    fixtures = json.loads(SEEDS.read_bytes())['fixtures'][:32]
    assert [r['id'] for r in fixtures]==[f'b{i:02d}' for i in range(32)]
    assert Counter((r['axis'],r['distance']) for r in fixtures)=={(a,d):4 for a in AXES for d in (2,4)}
    data = [dict(id=r['id'],axis=r['axis'],distance=r['distance'],relative=arm,
                 budget=r['distance']+(2 if arm=='slack' else 0)) for r in fixtures for arm in ('tight','slack')]
    x={}
    with np.load(VEC,allow_pickle=False) as z:
        assert len(z.files)==len(set(z.files))
        for layer in LEVELS:
            x[f'L{layer}']=np.stack([decode_bits(z[f"{r['id']}_{r['relative']}_{layer}"]) for r in data])
    assert len({v.shape for v in x.values()})==1
    assert all((r['distance']==4)==(r['relative']=='tight') for r in data if r['budget']==4)
    return data,x


def ridge(train,test,labels):
    """Centered multioutput ridge with an unpenalized intercept. No hyperparameter search."""
    mu=train.mean(axis=0)
    a=train-mu
    gram=a@a.T
    penalty=float(gram.trace()/len(train))
    base=labels.mean(axis=0)
    if penalty==0:
        return np.tile(base,(len(test),1))
    weights=np.linalg.solve(gram+penalty*np.eye(len(train)),labels-base)
    return ((test-mu)@a.T)@weights+base


def evaluate(data,x,four_only):
    fields=['relative','distance'] if four_only else list(CLASSES)
    eligible=[i for i,r in enumerate(data) if not four_only or r['budget']==4]
    pred={k:{} for k in TOOLS}
    for held in AXES:
        train=[i for i in eligible if data[i]['axis']!=held]
        test=[i for i in eligible if data[i]['axis']==held]
        assert len(test)==(8 if four_only else 16) and len(train)==3*len(test)
        assert not {data[i]['id'] for i in train}.intersection(data[i]['id'] for i in test)
        # Solve once per layer per fold for all one-vs-class targets with the same design.
        labels=np.array([[float(data[i][k]==v) for k in fields for v in CLASSES[k]] for i in train])
        scores={k:ridge(arr[train],arr[test],labels) for k,arr in x.items()}
        scores['number']=np.stack([labels[[data[i]['budget']==data[j]['budget'] for i in train]].mean(axis=0) for j in test])
        for model,z in scores.items():
            assert np.isfinite(z).all()
            for j,i in enumerate(test):
                assert i not in pred[model]
                pred[model][i]={}
                offset=0
                for k in fields:
                    vals=z[j,offset:offset+len(CLASSES[k])]
                    # Treat numerical differences below the stated tolerance as ties.
                    candidates=np.flatnonzero(vals.max()-vals<=1e-12)
                    pred[model][i][k]=dict(choice=CLASSES[k][int(candidates[0])],tie=len(candidates)>1)
                    offset+=len(CLASSES[k])
    return eligible,fields,pred


def summarize(data,eligible,fields,pred):
    def measure(model,field):
        guesses={i:pred[model][i][field] for i in eligible}
        right=[i for i in eligible if guesses[i]['choice']==data[i][field]]
        return dict(n=len(eligible),correct=len(right),ties=sum(int(g['tie']) for g in guesses.values()),
                    by_axis={a:sum(data[i]['axis']==a for i in right) for a in AXES})
    return {m:{k:measure(m,k) for k in fields} for m in TOOLS}


def compute():
    data,x=load()
    all_ix,targets,pred=evaluate(data,x,False)
    sub_ix,sub_targets,sub=evaluate(data,x,True)
    complete=summarize(data,all_ix,targets,pred)
    fixed_test=summarize(data,sub_ix,sub_targets,pred)
    fixed_both=summarize(data,sub_ix,sub_targets,sub)
    assert [complete['number'][k]['correct'] for k in CLASSES]==[64,48,48]
    assert fixed_both['number']['relative']['correct']==16
    for m in TOOLS:
        assert fixed_both[m]['relative']==fixed_both[m]['distance']
        assert all((sub[m][i]['relative']['choice']=='tight')==(sub[m][i]['distance']['choice']==4) for i in sub_ix)
    records=[dict(**r,full_fit={m:pred[m][i] for m in TOOLS},
                  fixed4_fit={m:sub[m][i] for m in TOOLS} if i in sub_ix else None) for i,r in enumerate(data)]
    files=[VEC,SEEDS,I/'mechanism.md',I/'probe06.py']
    return dict(sha256={f.name:sha(f) for f in files},vector_length=x['L12'].shape[1],n_starts=32,
                layers=LEVELS,folds=AXES,classes=CLASSES,all=complete,
                full_fit_test4=fixed_test,fit4_test4=fixed_both,predictions=records)


def markdown(doc):
    lines=['# 只看模型内部状态，能读出剩余步数吗？','',
           '取预定前 32 个开局，仅用有网格、无可达标记的数字条件。每局分别展示紧、宽预算，记录固定工具前缀最后一个词元 O16 在各解码块后的整条残差。每一行预测只用当前提示的向量，读出器不接收另一种预算下的向量。','',
           '## 三个标签','',
           '| 输入 | 显示数字 /64 | 预算宽紧 /64 | 目标距离 /64 |',
           '|---|---:|---:|---:|']
    for m,name in TOOLS.items():
        a=doc['all'][m]
        lines.append('| '+name+' | '+' | '.join(str(a[k]['correct']) for k in CLASSES)+' |')
    lines+=['','仅根据数字已经能答对 48/64 个宽紧标签。数字 2 一定是紧预算，6 一定是宽预算，4 的两类各占一半。只看数字的基准在训练折内按同一数字选择最常见标签。','',
            '## 只保留显示 4 的输入','',
            '| 输入 | 全部训练，读宽紧 /32 | 全部训练，读距离 /32 | 只用 4 训练，读宽紧或距离 /32 | 留出北、东、南、西各 /8 |',
            '|---|---:|---:|---:|---:|']
    for m,name in TOOLS.items():
        z=doc['full_fit_test4'][m]
        w=doc['fit4_test4'][m]['relative']
        counts=' / '.join(str(w['by_axis'][k]) for k in AXES)
        lines.append(f"| {name} | {z['relative']['correct']} | {z['distance']['correct']} | {w['correct']} | {counts} |")
    lines+=['','全部训练指在其余三个方向用所有数字训练，只在留出方向中显示 4 的记录上计分。只用 4 训练则先筛掉其他数字，再重新拟合。所有训练和测试都按方向严格分离。固定数字后只有两类，距离两格一定是宽预算，距离四格一定是紧预算。两个标签此时完全重合，最后一列是同一判断的分方向计数。','',
            '**固定数字排除了单看数字的捷径，却保留了目标距离这个捷径。** 即使宽紧标签能够跨方向读出，向量也可能只提供了坐标或目标距离。此处未检验模型是否自行计算倒计时，解码成绩也不能说明向量被实际决策使用。','',
            '## 估计与限制','',
            f"四折依次留出一个目标朝向，每次测试 8 个不同开局。同一开局的两条提示始终放在同一折。每层输入 {doc['vector_length']} 维，原始 BF16 位模式转为浮点数。在线性岭回归中只用训练折中心化，目标按类别独热编码并保留截距。惩罚系数取训练折中心化后样本 Gram 矩阵的对角均值，无调参。取分数最高的类别，差不超过 10⁻¹² 按数字从小到大、宽先于紧裁决。",'',
            '64 条记录只对应 32 个开局，每个朝向和距离组合仅 4 个。各折训练集重叠，三层均属探索性比较，不纳入主检验。','',
            '[分析说明](../inputs/mechanism.md) · [逐条留出预测、并列与来源哈希](probe06.json) · [复算脚本](../inputs/probe06.py)','']
    return '\n'.join(lines)


def main(mode):
    assert mode in ('create','verify')
    d=compute()
    text={O/'probe06.json':json.dumps(d,ensure_ascii=False,allow_nan=False,indent=2)+'\n',O/'probe06.md':markdown(d)}
    if mode=='create':
        assert not any(p.exists() for p in text)
        for p,s in text.items():
            with p.open('x',encoding='utf-8') as f:
                f.write(s)
    for p,s in text.items():
        assert p.read_bytes()==s.encode('utf-8'),p
    print('PASS probe06',mode,d['vector_length'],{m:[d['all'][m][k]['correct'] for k in CLASSES]+[d['fit4_test4'][m]['relative']['correct']] for m in TOOLS})


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Run without -O, supplying create or verify')
    main(sys.argv[1])
