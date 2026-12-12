"""Secondary analysis on the complete 4! tool-order panel. Python standard library only."""
import argparse
import collections
import hashlib
import itertools
import json
import math
from pathlib import Path
import random

BASE = Path(__file__).resolve().parents[1]
OLD = BASE.parent / '2026-12-12_nle_transfer_04'
OUT = OLD / 'outputs'
D = ('north', 'east', 'south', 'west')
ORDERS = tuple(itertools.permutations(D))
FAMILIES = tuple('c%02d' % i for i in range(8, 12))
PAIRS = tuple((f + '_0', f + '_2') for f in FAMILIES)
IDS = tuple(itertools.chain.from_iterable(PAIRS))
TAGS = {'1.5B': '1p5b', '4B': '4b', '7B': '7b'}
CELLS = list(itertools.product(IDS, ORDERS))
READ = {}


def read(path):
    data = path.read_bytes()
    READ[str(path.relative_to(BASE.parent))] = hashlib.sha256(data).hexdigest()
    return data


def rows(path):
    return [json.loads(line) for line in read(path).splitlines()]


def short(o):
    return ''.join(d[0] for d in o)


def mean(x):
    a = list(x)
    return math.fsum(a) / len(a)


def average(vs):
    vs = list(vs)
    return {d: mean(v[d] for v in vs) for d in D}


def normalized(x):
    m = mean(x.values())
    s = math.sqrt(mean((v - m) ** 2 for v in x.values()))
    return {d: (x[d] - m) / (s or 1) for d in D}


def winners(x):
    return tuple(d for d in D if x[d] == max(x.values()))


def pick(x, priority):
    return max(priority, key=x.get)


def load_maps():
    data = {r['id']: r for r in rows(OUT / 'layouts.jsonl')
            if r['family'] in FAMILIES and r['condition'] == 'center' and r['variant'] in (0, 2)}
    assert set(data) == set(IDS)
    for i, r in data.items():
        g = r['grid']
        flat = ''.join(g)
        assert len(g) == 9 and all(len(line) == 9 for line in g)
        assert flat.count('@') == flat.count('G') == 1 and flat.index('@') == 40
        assert set(flat[:9] + flat[-9:] + flat[::9] + flat[8::9]) == {'#'}
        # Reverse breadth-first distances from G, independent of the saved optimal action.
        dist = {flat.index('G'): 0}
        queue = list(dist)
        step = dict(zip(D, (-9, 1, 9, -1)))
        for p in queue:
            for h in step.values():
                if p+h not in dist and flat[p+h] != '#':
                    dist[p+h] = 1 + dist[p]
                    queue.append(p+h)
        assert dist[40] == r['distance'] == 7
        assert [d for d in D if dist.get(40+step[d]) == 6] == [r['optimal']]
        assert 40 + step[r['goal']] * 3 == flat.index('G')
    for a, b in PAIRS:
        assert data[a]['goal'] == data[b]['goal']
        assert (D.index(data[a]['optimal']) - D.index(data[b]['optimal'])) % 4 == 2
    assert collections.Counter(x['optimal'] for x in data.values()) == dict.fromkeys(D, 2)
    return data


def panel(tag, maps):
    """Reconstruct actual enum per order_audit.py, never infer it from mutable tools."""
    cf = json.loads(read(OLD / 'inputs/config.json'))
    original = 'transfer.jsonl' if tag == '4B' else 'replica04_' + TAGS[tag] + '.jsonl'
    base = {r['id']: r for r in rows(OUT / original) if r['id'] in maps}
    audit = json.loads(read(OUT / 'order.json'))[tag]
    plan = list(itertools.product(maps, ORDERS))
    random.Random(181244).shuffle(plan)
    records = rows(OUT / ('order_' + TAGS[tag] + '.jsonl'))
    assert len(records) == len(plan) == 192
    ids = cf['direction_ids'] if tag == '4B' else base[IDS[0]]['candidate_ids']
    priority = tuple(sorted(D, key=ids.get))
    assert tuple(cf['direction_ids']) == D and len(set(ids.values())) == 4
    reset = 0
    raw = {}
    for (i, o), r in zip(plan, records):
        b = base[i]
        assert (r['id'], tuple(r['order'])) == (i, o)
        assert r['messages'] == b['messages'] and maps[i]['grid'] == b['grid']
        assert b['messages'][1]['content'].splitlines()[1:] == [' '.join(s) for s in b['grid']]
        assert b['optimal'] == maps[i]['optimal']
        before = '"enum": ' + json.dumps(D)
        after = '"enum": ' + json.dumps(o)
        assert b['rendered'].count(before) == 1 and r['rendered'] == b['rendered'].replace(before, after)
        declared = r['tools'][0]['function']['parameters']['properties']['direction']['enum']
        assert tuple(declared) in (D, o)
        reset += tuple(declared) != o
        tokens = list(b['input_ids'])
        if tag == '4B':
            assert r['prefix_ids'] == b['prefix_ids'] == cf['prefix_ids']
        else:
            assert b['candidate_ids'] == ids and tokens[-17:] == b['prefix_ids']
            tokens = tokens[:-17]
        idx = [k for k, t in enumerate(tokens) if t in ids.values()]
        assert idx == audit['token_slots'][i] and [tokens[j] for j in idx] == [ids[d] for d in D]
        for j, d in zip(idx, o):
            tokens[j] = ids[d]
        assert tokens == r['input_ids']
        x = r['logits']
        assert set(x) == set(D) and all(math.isfinite(v) for v in x.values())
        d = pick(x, priority)
        assert d == r['action'] == audit['orders'][short(o)]['actions'][i]
        assert r['agent'] == dict(type='result', requested=1, actions=[d])
        if o == D:
            assert b['action'] == d
        raw[i, o] = x
    assert set(raw) == set(CELLS)
    return raw, priority, audit, reset


def parts(data):
    """Balanced orthogonal sums of squares, with direction as a vector response."""
    grand = average(data.values())
    by_order = {o: average(data[i,o] for i in IDS) for o in ORDERS}
    by_map = {i: average(data[i,o] for o in ORDERS) for i in IDS}
    by_family = {a[:3]: average((by_map[a], by_map[b])) for a,b in PAIRS}
    by_family_order = {(a[:3],o): average((data[a,o], data[b,o])) for a,b in PAIRS for o in ORDERS}
    terms = collections.defaultdict(list)
    for (i,o), x in data.items():
        f = i[:3]
        for d in D:
            g, v, m = grand[d], by_order[o][d], by_map[i][d]
            b, k = by_family[f][d], by_family_order[f,o][d]
            terms['direction'].append(g*g)
            terms['order'].append((v-g)**2)
            terms['family'].append((b-g)**2)
            terms['map_within_family'].append((m-b)**2)
            terms['order_family'].append((k-b-v+g)**2)
            terms['order_map_within_family'].append((x[d]-k-m+b)**2)
    ss = {k: math.fsum(v) for k,v in terms.items()}
    total = math.fsum(v*v for x in data.values() for v in x.values())
    assert math.isclose(math.fsum(ss.values()), total, rel_tol=1e-11)
    # Projection of the shared order term onto a common positional profile.
    slot = [mean(by_order[o][o[j]]-grand[o[j]] for o in ORDERS) for j in range(4)]
    slot_ss = len(CELLS)*math.fsum(t*t for t in slot)
    assert slot_ss <= ss['order'] + 1e-10
    return dict(direction_profile=grand, order_profiles= {short(o): v for o,v in by_order.items()},
                total=total, ss=ss, fraction={k:v/total for k,v in ss.items()},
                slot_profile=slot, slot_fraction_of_total=slot_ss/total,
                slot_fraction_of_order=slot_ss/ss['order'] if ss['order'] > 1e-12 else None)


def route_contrast(x, key):
    out = {}
    for a,b in PAIRS:
        da,db = key[a],key[b]
        vals = {short(o): ((x[a,o][da]-x[a,o][db])+(x[b,o][db]-x[b,o][da]))/2 for o in ORDERS}
        out[a[:3]] = dict(values=vals, mean=mean(vals.values()), positive=sum(v>0 for v in vals.values()),
                          zero=sum(v==0 for v in vals.values()), default=vals[short(D)])
    return dict(families=out, mean=mean(v['mean'] for v in out.values()),
                default=mean(v['default'] for v in out.values()))


def score(act, key):
    good = {i: act[i] == key[i] for i in IDS}
    return dict(hits=sum(good.values()), both=sum(good[a] and good[b] for a,b in PAIRS),
                switches=sum(act[a]!=act[b] for a,b in PAIRS),
                reversed=sum(act[a]==key[b] and act[b]==key[a] for a,b in PAIRS))


def total(act, key):
    per_order = [score({i:act[i,o] for i in IDS}, key) for o in ORDERS]
    return {k:sum(row[k] for row in per_order) for k in per_order[0]}


def pooled(v, key, priority):
    act = {i: pick(row, priority) for i,row in v.items()}
    return dict(**score(act, key), actions=act, scores=v, ties=sum(len(winners(x))>1 for x in v.values()))


def votes(act):
    return {i: {d: sum(act[i,o]==d for o in ORDERS) for d in D} for i in IDS}


def sensitivity(raw, key, z_avg):
    cases = {}
    for t, priority in [(short(o),o) for o in ORDERS] + [('first',None), ('last',None)]:
        act = {(i,o): pick(x, priority or (o if t=='first' else o[::-1])) for (i,o),x in raw.items()}
        voted = votes(act)
        # Position-based rules have no priority order after pooling; report the row level only.
        cases[t] = dict(panel=total(act, key))
        if priority:
            for method, v in [('vote',voted),('z_mean',z_avg)]:
                cases[t][method] = score({i:pick(x,priority) for i,x in v.items()}, key)
    win = {c:set(winners(x)) for c,x in raw.items()}
    unique = {c for c,ds in win.items() if len(ds)==1}
    pairs = [(a,b,o) for a,b in PAIRS for o in ORDERS]
    clean = [(a,b,o) for a,b,o in pairs if (a,o) in unique and (b,o) in unique]
    hit = lambda i,o: key[i] in win[i,o]
    certain = sum(hit(i,o) for i,o in unique)
    both = sum(hit(a,o) and hit(b,o) for a,b,o in clean)
    return dict(cases=cases, unique_rows=len(unique), unique_hits=certain, unique_pairs=len(clean),
                unique_both=both, unique_switches=sum(win[a,o]!=win[b,o] for a,b,o in clean),
                hit_bounds=[certain, sum(hit(*c) for c in CELLS)],
                both_bounds=[both, sum(hit(a,o) and hit(b,o) for a,b,o in pairs)])


def analyze(tag, maps):
    raw, priority, audit, reset = panel(tag, maps)
    key = {i:maps[i]['optimal'] for i in IDS}
    act = {c:pick(x,priority) for c,x in raw.items()}
    z = {c:normalized(x) for c,x in raw.items()}
    one = {c:{d:float(d==a)-.25 for d in D} for c,a in act.items()}
    panel_score = total(act,key)
    by_map = {}
    for i in IDS:
        dcount = votes(act)[i]
        slots = [sum(o[j]==act[i,o] for o in ORDERS) for j in range(4)]
        by_map[i] = dict(goal=maps[i]['goal'], optimal=key[i], direction=dcount, slot=slots,
                         fixed_direction=max(dcount.values())==24, fixed_slot=max(slots)==24,
                         hits=dcount[key[i]], ties=sum(len(winners(raw[i,o]))>1 for o in ORDERS),
                         actions={short(o):act[i,o] for o in ORDERS})
    slot_total = [sum(x['slot'][j] for x in by_map.values()) for j in range(4)]
    direction_total = {d:sum(x['direction'][d] for x in by_map.values()) for d in D}
    order_rows = {}
    for o in ORDERS:
        actions = {i:act[i,o] for i in IDS}
        order_rows[short(o)] = dict(**score(actions,key), direction={d:list(actions.values()).count(d) for d in D},
                                    changes=sum(act[i,D]!=act[i,o] for i in IDS))
    assert slot_total == audit['position']
    assert panel_score['hits'] == audit['hits'] and panel_score['both'] == audit['both']
    assert sum(x['ties'] for x in by_map.values()) == audit['ties']
    assert sum(x['fixed_direction'] for x in by_map.values()) == audit['invariant']
    assert sum(x['changes'] for x in order_rows.values()) == audit['changed']
    z_avg = {i:average(z[i,o] for o in ORDERS) for i in IDS}
    raw_avg = {i:average(raw[i,o] for o in ORDERS) for i in IDS}
    fractional = {i:{d:math.fsum(1/len(winners(raw[i,o])) for o in ORDERS if d in winners(raw[i,o]))
                     for d in D} for i in IDS}
    methods = dict(default={i:raw[i,D] for i in IDS}, z_mean=z_avg, raw_mean=raw_avg,
                   vote=votes(act), split_vote=fractional)
    agg = {k:pooled(v,key,priority) for k,v in methods.items()}
    adj = {}
    for i in IDS:
        train = [j for j in IDS if i[:3]!=j[:3]]
        shared = average(z_avg[j] for j in train)
        for o in ORDERS:
            order = average(z[j,o] for j in train)
            adj[i,o] = {d:z[i,o][d] - (order[d]-shared[d]) for d in D}
        for d in D:
            assert abs(mean(adj[i,o][d] for o in ORDERS) - z_avg[i][d]) < 1e-10
    adjusted = {c:pick(x,priority) for c,x in adj.items()}
    return dict(priority=priority, tools_disagreements=reset, maps=by_map, orders=order_rows,
                panel=dict(**panel_score, direction=direction_total, slot=slot_total,
                           vs_default=audit['changed'], hits_range=audit['range'], ties=audit['ties']),
                decomposition=dict(z=parts(z), choice=parts(one)),
                route_contrast=dict(z=route_contrast(z,key), raw=route_contrast(raw,key)),
                pooled=agg, tie_sensitivity=sensitivity(raw,key,z_avg),
                leave_family_out=dict(**total(adjusted,key), changed=sum(act[c]!=adjusted[c] for c in CELLS),
                    ties=sum(len(winners(x))>1 for x in adj.values()),
                    actions={i:{short(o):adjusted[i,o] for o in ORDERS} for i in IDS}))


def compute():
    for p in [BASE/'inputs/enum_plan.md', Path(__file__).resolve(), OLD/'order-lock.json',
              *[OLD/'inputs'/n for n in ('order_audit.py','order04.py','maps.py','replica04.py','policy.py','free04.py')]]:
        read(p)
    maps = load_maps()
    results = {t:analyze(t,maps) for t in TAGS}
    return dict(sources_sha256=READ, directions=D, default=short(D), positions=[1,2,3,4],
                n_families=4, n_maps=8, n_orders=24, models=results)


def report(data):
    models = data['models']
    p = []
    add = p.append
    add('# 第 12 问延伸　换工具顺序后，模型更会换路吗？\n')
    add('**这八张图上，顺序改变了方向偏好，原始提案没有一组能跟着通道把两题都答对。** '
        '7B 同图换序后有 138 条提案与默认方向不同，保持顺序只改路线却仅有 5/96 对改选。'
        '4B 的配对分差在四个背景里都朝正确方向移动，实际改选的两对都涉及并列。\n')
    add('复用第四轮 c08–c11 的四个背景。每对图目标相同，最优首步相反。固定消息、模板与调用前缀，'
        '仅排列工具声明里的四个方向，读取第一个方向词元的四个候选分数和 dsh 回执。'
        '4B 读 O17，另两款读 O18。每款 8 图 × 24 序，含默认顺序北东南西。'
        '每款有 184 条记录的 tools 字段已回到默认值，按第四轮 order_audit.py 对照渲染文本、'
        '实际词元序列与原始输入，逐条确认顺序。以独立广度优先搜索复核全部正确首步。\n')
    add('## 同图换序与同序换图\n')
    add('|模型|24 序始终同方向的图 /8|始终同位置的图 /8|与默认不同 /192|答对 /192|换图改选 /96|两边全对 /96|')
    add('|---|---:|---:|---:|---:|---:|---:|')
    for t,m in models.items():
        x = m['panel']
        a = sum(v['fixed_direction'] for v in m['maps'].values())
        b = sum(v['fixed_slot'] for v in m['maps'].values())
        add(f"|{t}|{a}|{b}|{x['vs_default']}|{x['hits']}|{x['switches']}|{x['both']}|")
    add('\n四个正确方向各出现 48 次。以下两列依次按北、东、南、西和第 1 至 4 位计数。逐图明细见 enum.json 的 maps。\n')
    add('|模型|所选方向|所选位置|不同顺序答对数范围 /8|')
    add('|---|---|---|---:|')
    counts = lambda xs: '、'.join(map(str,xs))
    for t,m in models.items():
        x = m['panel']
        lo, hi = x['hits_range']
        add(f"|{t}|{counts(x['direction'][d] for d in D)}|{counts(x['slot'])}|{lo}–{hi}|")
    add('\n## 顺序和地图各改变了多少分数\n')
    add('对每次四个 logit 做行内标准化，减均值、除以总体标准差。按方向对齐，将总平方和正交分成六项。'
        '共同偏好是所有图和顺序共享的方向均值，图差指同一背景内换路的主效应。'
        '另把实际所选方向编码为独热向量再减 1/4，做相同分解。单位为各自总平方和的百分比，含固定偏好，不能解读成正确率或因果贡献。\n')
    add('|模型与读数|共同偏好|顺序|背景|图差|顺序×背景|顺序×图差|')
    add('|---|---:|---:|---:|---:|---:|---:|')
    for t,m in models.items():
        for kind,label in [('z','标准分'), ('choice','动作')]:
            fractions = m['decomposition'][kind]['fraction']
            add(f'|{t} {label}|'+'|'.join(f'{100*v:.3f}' for v in fractions.values())+'|')
    add('\n7B 动作随顺序变化最明显。用一个对各方向通用的“第几位”偏好拟合其顺序主效应，'
        '仅解释该项平方和的 12.3%，还要考虑具体方向与排列的组合。'
        '4B 标准分中，背景差异大于顺序主效应，但同背景内真正换路的差异很小。\n')
    add('对每一对图，分别算本图最优方向分数减另一图最优方向分数，再取两图均值。'
        '原始分差能消去同一顺序下的固定加性方向偏好。正数只表示两方向的相对变化符合换路，'
        '不保证越过另外两个候选。下表每个背景再对 24 种顺序平均。\n')
    add('|模型|c08 标准分|c09|c10|c11|四背景原始分差均值|')
    add('|---|---:|---:|---:|---:|---:|')
    for t,m in models.items():
        x = m['route_contrast']
        add(f'|{t}|' + '|'.join(f"{v['mean']:+.4f}" for v in x['z']['families'].values())
            + f"|{x['raw']['mean']:+.4f}|")
    add('\n## 平均顺序和改变并列规则\n')
    add('同一张图按真实方向等权平均 24 组标准分，以免分数跨度大的排列主导。'
        '同时比较未标准化均值、原提案投票、最高并列均分票。默认并列按较小词元编号裁决。各列计答对图数。\n')
    add('|模型|默认 /8|标准分平均 /8|原始分平均 /8|投票 /8|平分票 /8|标准分平均两边全对 /4|')
    add('|---|---:|---:|---:|---:|---:|---:|')
    for t,m in models.items():
        v = m['pooled']
        add(f'|{t}|'+'|'.join(str(a['hits']) for a in v.values())+f"|{v['z_mean']['both']}|")
    add('\n平均消除了选定某一种顺序的影响，仍保留固定方向偏好。另用其余三个背景估计各顺序的方向均值相对总均值的偏移，'
        '从留出背景逐行标准分中扣除，不使用答案。1.5B、4B、7B 分别答对 48、50、35/192；'
        '配对全对分别为 0、0、1/96。唯一一对来自 7B 的 c11，顺序为南、东、北、西。'
        '这一离线校正将 7B 的单题成绩从 42 降到 35，不能据一对成功宣称有效。\n')
    add('|模型|并列 /192|去并列后改选 /有效配对|逐条任意裁决答对范围 /192|两边全对上限 /96|')
    add('|---|---:|---:|---:|---:|')
    for t,m in models.items():
        x = m['tie_sensitivity']
        lo,hi = x['hit_bounds']
        add(f"|{t}|{m['panel']['ties']}|{x['unique_switches']}/{x['unique_pairs']}|{lo}–{hi}|{x['both_bounds'][1]}|")
    add('\n每对任一图最高分并列就整对剔除。另遍历 24 种全局固定方向优先顺序及按当前排列取最先、最后，'
        '结论相同，原始分数的最高候选集合无法支持一对全对。\n')
    add('**边界**　已知第四轮总数后的探索性分析。仅四个背景，24 次重复并未增加独立地图，'
        '每个背景也只有一次关键交换。相对分差可能跟随局部地形线索，无法确认模型内部在求最短路。'
        '平均和扣偏都是离线计算，没有新增 Agent 调用、游戏执行或自由生成。\n')
    add('在第五轮目录运行 `python3 -B inputs/enum_analysis.py verify`，离线重建数据与本报告并核对来源 SHA-256。'
        '输入口径见 `inputs/enum_plan.md`。')
    return '\n'.join(p)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['create','verify'])
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('Run without -O for full validation')
    data = compute()
    # Round only output floats for reproducibility across math implementations.
    encoded = json.dumps(data,ensure_ascii=False,allow_nan=False)
    canonical = json.loads(encoded,parse_float=lambda s:round(float(s),12))
    files = {'enum.json':json.dumps(canonical,ensure_ascii=False,indent=2,allow_nan=False)+'\n',
             'enum.md':report(data)}
    for name,body in files.items():
        path = BASE/'outputs'/name
        if args.mode == 'create' and not path.exists():
            with path.open('x',encoding='utf-8') as f:
                f.write(body)
        if path.read_bytes() != body.encode():
            raise ValueError(f'Recomputation differs from {path}')
    print('PASS',args.mode,len(READ),'source hashes, 3 panels, 576 records, 8 maps, 4 paired backgrounds')


if __name__ == '__main__':
    main()
