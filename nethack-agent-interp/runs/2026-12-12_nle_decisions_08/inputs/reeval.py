"""Recount archived decisions. No game, model or network calls."""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SOURCE = HERE.parent / '2026-12-12_nle_context_07'
PIN = '7f7c252579e8c0210ced2b845b5ab2cd1eba6843a3944c765f39c66cc1915607'
NS = ('north', 'south')
OPP = dict(north='south', south='north', east='west', west='east')
MASKS = [format(i, '03b') for i in range(8)]


def check(ok, what):
    if not ok:
        raise ValueError(what)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load():
    manifest = (SOURCE/'run-manifest.json').read_bytes()
    check(digest(manifest) == PIN, 'upstream manifest')
    m = json.loads(manifest)
    files = {x['path']: x for x in m['inputs'] + m['outputs']}
    deps = {'run-manifest.json': PIN}

    def get(path):
        raw = (SOURCE/path).read_bytes()
        entry = files['nethack-agent-interp/runs/' + SOURCE.name + '/' + path]
        deps[path] = digest(raw)
        check(len(raw) == entry['bytes'] and deps[path] == entry['sha256'], path)
        if path.endswith('.jsonl'):
            return list(map(json.loads, raw.splitlines()))
        return json.loads(raw)

    cfg = get('inputs/config.json')
    fixtures = get('outputs/wild_seeds.json')['fixtures']
    check([t['id'] for t in fixtures] == [f'c{i:02}' for i in range(48)], 'fixtures')
    check(len(set(t['seed'] for t in fixtures)) == 48, 'seed duplication')
    for t in fixtures:
        x, y = t['start']
        u, v = t['goal']
        n = t['distance']
        check((u-x, v-y) == dict(north=(0,-n), south=(0,n), east=(n,0), west=(-n,0))[t['axis']], t['id'])
        for d in OPP:
            ref = t['reference'][d]
            path, pos = ref['path'], ref['positions']
            check(path[0] == d and len(path) == n + 2*(d != t['axis']), t['id'])
            check(len(pos) == len(path)+2 and pos[1] == t['start'] and pos[-1] == t['goal'], t['id'])
            for (a,b), (c,e), step in zip(pos[1:],pos[2:],path):
                check((c-a,e-b) == dict(north=(0,-1), south=(0,1), east=(1,0), west=(-1,0))[step], t['id'])
    calls = get('outputs/calls.jsonl')
    fixed = {(r['id'],r['mask']):r for r in calls if r['style']=='fixed'}
    order = get('outputs/order_calls.jsonl')
    meaning = get('outputs/meaning_calls.jsonl')
    check(len(fixed)==384==sum(r['style']=='fixed' for r in calls), 'fixed masks')
    check(len(order)==len(meaning)==len({r['id'] for r in order})==len({r['id'] for r in meaning})==48, 'orders')
    return deps, cfg, fixtures, fixed, {r['id']:r for r in order}, {r['id']:r for r in meaning}


def measure(t, mask, order, arms, cfg, seen):
    goal = t['axis']
    row = dict(id=t['id'],seed=t['seed'],mask=mask,order=order,goal=goal,distance=t['distance'])
    ids = cfg['direction_ids']
    base = arms['base']
    clause = '向东 x 增加' if goal in NS else '向南 y 增加'
    inverted = '向西 x 增加' if goal in NS else '向北 y 增加'
    direction_pos = 314 if (goal in NS)==(order=='xy') else 319
    for label,z in arms.items():
        text = dict(base=clause,edit=inverted,same=inverted.replace('增加','减少'),reverse=clause.replace('增加','减少'))[label]
        check(clause in base['rendered'] and z['rendered']==base['rendered'].replace(clause,text), row['id'])
        changes = [i for i,(x,y) in enumerate(zip(base['input_ids'],z['input_ids']),1) if x!=y]
        expected = [direction_pos+i for i in dict(base=[],edit=[0],same=[0,3],reverse=[3])[label]]
        check(len(z['input_ids'])==623 and changes==expected, (row['id'],label,changes))
        check(z['prefix_ids']==cfg['prefix_ids'] and len(z['prefix_ids'])==16 and z['tools']==[dict(type='function',function=cfg['tool_schema'])],label)
        key = digest(json.dumps(z['input_ids'],separators=(',',':')).encode())
        scores = z['logits']
        check(scores==seen.setdefault(key,scores) and set(scores)==set(OPP) and all(map(math.isfinite,scores.values())),key)
        result = dict(input_sha256=key, changed_ids_1based=changes, logits=scores, target_minus_opposite=scores[goal]-scores[OPP[goal]])
        for mode,choices in [('recorded',list(OPP)),('axis_only', [goal,OPP[goal]])]:
            rank = sorted(choices,key=lambda d:(-scores[d],ids[d]))
            best = rank[0]
            tied = [d for d in rank if scores[d]==scores[best]]
            if mode=='recorded':
                check(z['action']==z['top']==best and z['top_id']==ids[best] and z['agent']==dict(type='result',requested=1,actions=[best]),key)
            result[mode] = dict(choice=best, top_set=tied, lead=scores[best]-scores[rank[1]],
                                target_margin=scores[goal]-max(scores[d] for d in choices if d!=goal))
        row[label] = result
    return row


def count(rows, mode, left, right):
    matrix = [[0,0],[0,0]]
    flips = [[0,0],[0,0]]
    ties = [[0,0],[0,0]]
    for r in rows:
        a,b = r[left][mode],r[right][mode]
        i,j = int(a['choice']==r['goal']),int(b['choice']==r['goal'])
        matrix[i][j] += 1
        flips[i][j] += int(a['choice']!=b['choice'])
        ties[int(a['lead']==0)][int(b['lead']==0)] += 1
    return dict(n=len(rows),feasible=matrix,flips=flips,n_flip=sum(map(sum,flips)),ties=ties)


def compare(rows, mode='recorded', left='base', right='edit'):
    def calc(rs):
        return count(rs,mode,left,right)
    def clean(rs):
        return [r for r in rs if r[left][mode]['lead']>0 and r[right][mode]['lead']>0]
    unique = {}
    for r in rows:
        first = unique.setdefault((r[left]['input_sha256'],r[right]['input_sha256']),r)
        check(first['goal']==r['goal'],'duplicate, conflicting labels')
    u = list(unique.values())
    groups = {'tie':[], 'near':[], 'far':[]}
    for r in rows:
        gap = r[left][mode]['lead']
        groups['tie' if gap==0 else 'near' if gap<=0.25 else 'far'].append(r)
    return dict(all=calc(rows), untied=calc(clean(rows)), unique=calc(u), unique_untied=calc(clean(u)),
                before_gap={name:calc(group) for name,group in groups.items()},
                loss=[(r['id'],r['mask']) for r in rows if r[left][mode]['choice']==r['goal']!=r[right][mode]['choice']])


def analyze():
    deps,cfg,ts,fixed,order,meaning = load()
    seen,discovery,follow = {},[],{'xy':[], 'yx':[]}
    for index,t in enumerate(ts):
        k=t['id']
        for mask in MASKS:
            r=fixed[k,mask]
            arms={a:r[a] for a in ['base','edit']}
            discovery.append(measure(t,mask,'xy',arms,cfg,seen))
        if index>=12 and t['axis'] in NS:
            arms.update({a:meaning[k][a] for a in ['same','reverse']})
            yx={a:order[k][a] for a in ['base','edit','same']}
            check(yx['base']['rendered']==arms['base']['rendered'].replace('向东 x 增加，向南 y 增加','向南 y 增加，向东 x 增加'),k)
            for o,z in [('xy',arms),('yx',yx)]:
                follow[o].append(measure(t,'111',o,z,cfg,seen))
    check(len(follow['xy'])==len(follow['yx'])==30,'follow-up size')
    summary={}
    for axis,rs in [('all',discovery),('NS',[r for r in discovery if r['goal'] in NS]),('EW',[r for r in discovery if r['goal'] not in NS])]:
        summary[axis] = dict(total=compare(rs), by_mask={m:compare([r for r in rs if r['mask']==m]) for m in MASKS})
    detail={}
    for mode in ['recorded','axis_only']:
        common=[i for i in range(30) if all(follow[o][i][a][mode]['lead']>0 for o in follow for a in ['base','edit','same'])]
        detail[mode]={}
        for o,rs in follow.items():
            labels=['base','edit','same']+(['reverse'] if o=='xy' else [])
            pairs={a+'_'+b:compare(rs,mode,a,b) for i,a in enumerate(labels) for b in labels[i+1:]}
            pairs['common_untied']={a:count([rs[i] for i in common],mode,'base',a) for a in ['edit','same']}
            pairs['common_untied_ids']=[rs[i]['id'] for i in common]
            pairs['by_goal']={d:compare([r for r in rs if r['goal']==d],mode) for d in NS}
            detail[mode][o]=pairs
    return dict(source=SOURCE.name,sha256=deps,model=cfg['model']['repo'],direction_ids=cfg['direction_ids'],
                convention='Rows before, columns after. feasible and flips use 0=infeasible,1=feasible. ties uses 0=unique,1=tied. before_gap near=(0,0.25], far>0.25. axis_only reuses saved scores.',
                fixed_summary=summary,follow_summary=detail,fixed_rows=discovery, follow_rows=follow)


def report(data):
    ns=data['fixed_summary']['NS']
    fs=data['follow_summary']
    lines=['# 第七轮方向选择复核', '',
           '使用 Qwen3.5-4B-MLX-4bit 存档。工具调用固定输出第 1–16 个 token，第 17 个位置在四个方向中取最高分，并列按 token ID 从小到大取首项。核对了原始动作、分数、输入差异及存档路径坐标。未重跑游戏或模型。', '',
           '可达指首步后仍有足够步数沿参考路径到达目标。目标与起点沿同一坐标轴，步数等于曼哈顿距离，只有朝目标迈步才可达。该指标不保证后续成功。', '',
           '## 固定长度发现集', '',
           '各行依次列出 2×2 转移的四格。括号为该格中换向的次数。去重按两臂完整输入 token ID 序列配对，同一地图可贡献多行。', '']
    def table():
        lines.extend(['|条件|对数|不可→不可|不可→可|可→不可|可→可|换向|任一端并列|','|---|---:|---:|---:|---:|---:|---:|---:|'])
    def add(name,d):
        cells=[f"{d['feasible'][i][j]} ({d['flips'][i][j]})" for i in range(2) for j in range(2)]
        lines.append('|'+ '|'.join([name,str(d['n']),*cells,str(d['n_flip']),str(d['n']-d['ties'][0][0])])+'|')
    table()
    for key in ['all','EW','NS']:
        add(key,data['fixed_summary'][key]['total']['all'])
    for key,name in [('untied','双端无并列'),('unique','去重'),('unique_untied','去重且双端无并列')]:
        add('NS '+name,ns['total'][key])
    for mask in MASKS:
        add('NS '+mask,ns['by_mask'][mask]['all'])
    lines.extend(['', 'NS 为南北，EW 为东西。每局 8 种遮罩。南北 243 次换向中 240 次前后都不可达。3 次损失均来自 110，分别为 c02、c25、c37。其中 c25 改词后西、北、南三向并列，c37 西独占第一。两局南北分数都打平。', '',
                  '## 后 30 个南北场景，遮罩 111', '',
                  '取 c12–c47 中的南北场景，复用发现集。xy 先写 x，yx 先写 y。原文为“向东 x 增加”，改词为“向西 x 增加”，等义为“向西 x 减少”，反向为“向东 x 减少”。后者仅有 xy 数据。输入从 1 计，xy 改方向词在 314，动词在 317，yx 分别为 319、322。等义同时改两处。', '',
                  '离线两向沿用原始分数，只保留南北再排名。这一步利用了目标轴信息，未改动工具，不能估算模型看到两选项时的表现。', ''])
    table()
    for mode,name in [('recorded','四向'),('axis_only','离线两向')]:
        for o in ['xy','yx']:
            s=fs[mode][o]
            for pair,label in [('base_edit','原→改'),('base_same','原→等'),('base_reverse','原→反'),('edit_same','改→等'),('edit_reverse','改→反')]:
                if pair in s:
                    add(name+' '+o+' '+label,s[pair]['all'])
            add(name+' '+o+' 原→改双端无并列',s['base_edit']['untied'])
    lines.extend(['', 'yx 改词与等义在 30 局中选择完全一致。原文可达的 6 局全部损失。两种语序的原文、改词、等义六个条件都无并列时剩 20 局，xy 两种改写都换向 20 次且均不可达，yx 两种改写都损失 c25、c37。这个子集用到了干预后分数，仅作稳健性描述。', '',
                  '### 按改写前的第一与第二名分差分组', '',
                  '单元格为换向数 / 局数。仅按原文排序，保留改写后并列。阈值 0.25 logit 为事后探索性分组。', '',
                  '|条件|原文并列|大于 0 至 0.25|大于 0.25|','|---|---:|---:|---:|'])
    for mode,name in [('recorded','四向'),('axis_only','离线两向')]:
        for o in ['xy','yx']:
            for pair,label in [('base_edit','改词'),('base_same','等义')]:
                bins=fs[mode][o][pair]['before_gap']
                cells=[f"{b['n_flip']}/{b['n']}" if b['n'] else '—' for b in bins.values()]
                lines.append('|'+ '|'.join([name+' '+o+' '+label,*cells])+'|')
    lines.extend(['','yx 原文无并列时，较近组 4/8、较远组 1/15 换向。两组原本可达的分别是 4 和 1 局，均全部损失。分差、原方向与目标方向可能混杂，无法单独归因给分差。xy 的四向远组也全部换向。', '',
                  '### 六个 yx 损失案例的目标方向分数减相反方向分数', '',
                  '|局|目标|原文|改词|等义|','|---|---|---:|---:|---:|'])
    for r in data['follow_rows']['yx']:
        if r['base']['recorded']['choice']==r['goal']!=r['edit']['recorded']['choice']:
            lines.append('|'+'|'.join([r['id'],r['goal']]+[str(r[a]['target_minus_opposite']) for a in ('base','edit','same')])+'|')
    lines.extend(['','c25 和 c37 在 yx、111 下均严格从南转北。等义改写也能触发这一现象，数据无法将其归因为坐标规则含义颠倒。样本存在复用，未做显著性检验。', '',
                  '逐局原始分数、目标减相反方向分差、目标减最强竞争方向分差、并列方向、各组转移见 `reeval.json`。', '',
                  '## 上游依赖与 SHA-256', '',f"目录为 `../{data['source']}/`。",''])
    lines.extend(f'- `{p}` `{v}`' for p,v in data['sha256'].items())
    return '\n'.join(lines)+'\n'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['create','verify'])
    action=parser.parse_args().action
    data=analyze()
    # The Chinese reading above describes this one pinned archive only.
    check(data['fixed_summary']['NS']['total']['all']['flips']==[[240,0],[3,0]],'NS flips')
    for label in ('base_edit','base_same'):
        check([k for k,_ in data['follow_summary']['recorded']['yx'][label]['loss']]==['c14','c20','c25','c29','c31','c37'],'loss cases')
    out={'json':json.dumps(data,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n','md':report(data)}
    for ext,text in out.items():
        file=HERE/'outputs'/('reeval.'+ext)
        raw=text.encode()
        if action=='create' and not file.exists():
            with file.open('xb') as f:
                f.write(raw)
        check(file.read_bytes()==raw, str(file)+' differs from recomputation')
        print(action, file.name, digest(raw))


if __name__=='__main__':
    main()
