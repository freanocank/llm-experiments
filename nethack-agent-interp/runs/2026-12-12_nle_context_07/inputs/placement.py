"""Exploratory, paired position × clause-order probe. Run with -B and assertions."""
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timezone
from itertools import islice, product
from pathlib import Path
from statistics import mean
import json, os, random, sys
import context as c

LOCK = c.O / 'placement_lock.json'
RAW = c.O / 'placement_calls.jsonl'
REPORT = c.O / 'placement.json'
MASKS = ('000', '111')
CELLS = ('early_xy', 'early_yx', 'late_xy', 'late_yx')
ARMS = ('base', 'edit')
XY = '向东 x 增加，向南 y 增加。'
YX = '向南 y 增加，向东 x 增加。'


def questions(t, m, cell):
    q = c.prompt(t, 'fixed', m)
    late, order = cell.split('_')
    clause = XY if order == 'xy' else YX
    assert q.count('，'+XY) == q.count('\n剩余步数（') == 1
    if late == 'late':
        q = q.replace('，'+XY, '。').replace('\n剩余步数（', '\n'+clause+'剩余步数（')
    else:
        q = q.replace(XY, clause)
    return dict(base=q, edit=c.legend(t, q))


def design():
    rng = random.Random(12120731)
    ts = c.fixtures()[:12]
    assert sum(map(c.main_axis, ts)) == 6
    jobs = list(product(ts, MASKS, CELLS))
    rng.shuffle(jobs)
    for t, m, cell in jobs:
        yield t, m, cell, rng.sample(ARMS, 2)


def name(t, m, cell):
    return '/'.join([t['id'], m, cell])


def tokens(qs, rendered):
    a, b = (rendered[k][1] for k in ARMS)
    assert len(a) == len(b) == 623
    return dict(length=len(a), diff=list(c.diff(a, b)),
                hash=c.key([[qs[k], *rendered[k]] for k in ARMS]))


def lock(mode):
    c.freeze('verify')
    h = dict(script=c.sha(Path(__file__)), context_lock=c.sha(c.LOCK))
    if mode == 'freeze':
        assert not RAW.exists() and not REPORT.exists()
        render = c.renderer()
        checks = {}
        for t, m, cell, _ in design():
            qs = questions(t, m, cell)
            spec = tokens(qs, {k: render(qs[k]) for k in ARMS})
            expected = (314 if cell.startswith('early') else 595)
            expected += 5 * (c.main_axis(t) == cell.endswith('yx'))
            assert spec['diff'][0] == expected
            checks[name(t, m, cell)] = spec
        assert len(checks) == 96
        c.save(LOCK, dict(utc=datetime.now(timezone.utc).isoformat(), files=h, checks=checks))
    doc = c.load(LOCK)
    assert doc['files'] == h
    return doc['checks']


def baseline():
    with c.DATA.open() as f:
        old = [json.loads(s) for s in islice(f, 192)]
    assert len(old) == 192, 'Wait for the first 192 complete pairs in calls.jsonl'
    chosen = {}
    for r, (t, st, m, order) in zip(old, islice(c.design(), 192), strict=True):
        assert (r['id'], r['style'], r['mask'], r['order']) == (t['id'], st, m, list(order))
        if st == 'fixed' and m in MASKS:
            chosen[t['id'], m] = r
    assert len(chosen) == 24
    return chosen, c.key(old)


def measure(t, m, cell, pair, pos):
    ns = c.main_axis(t)
    target = 'west' if ns else 'north'
    row = dict(id=t['id'], axis='NS' if ns else 'EW', goal=t['axis'],
               mask=m, condition=cell, token=pos, edited_direction=target)
    for k in ARMS:
        a, l = pair[k]['action'], pair[k]['logits']
        margin = l[target] - max(v for d, v in l.items() if d != target)
        reachable = len(t['reference'][a]['path']) <= t['distance']
        assert reachable == (a == t['axis'])
        row[k] = dict(action=a, reachable=reachable, margin=margin,
                      tied=sum(x == max(l.values()) for x in l.values()) > 1)
    row['D'] = row['edit']['margin'] - row['base']['margin']
    row['changed'] = row['edit']['action'] != row['base']['action']
    return row


def collect(specs, do):
    old, source = baseline()
    saved = c.lines(RAW) if RAW.exists() else []
    assert len(saved) <= 72 and (do or len(saved) == 72)
    rows, cache = [], {}
    n = 0
    with ExitStack() as stack:
        if do and len(saved) < 72:
            agent = stack.enter_context(c.Harness())
            model = c.Local()
            out = stack.enter_context(RAW.open('a'))
        for t, m, cell, order in design():
            qs = questions(t, m, cell)
            reused = cell == 'early_xy'
            header = dict(id=t['id'], mask=m, condition=cell, order=order)
            if reused:
                r = old[t['id'], m]
            elif n < len(saved):
                r = saved[n]
                assert all(r[k] == v for k, v in header.items())
            else:
                assert do
                r = header.copy()
                for k in order:
                    q = qs[k]
                    if q not in cache:
                        cache[q] = agent.proposal(q, model)
                    r[k] = cache[q]
            for k, q in qs.items():
                c.validate(q, r[k])
                if not reused:
                    assert cache.setdefault(q, r[k]) == r[k]
            spec = tokens(qs, {k:(r[k]['rendered'], r[k]['input_ids']) for k in ARMS})
            assert spec == specs[name(t, m, cell)]
            rows.append(measure(t, m, cell, r, spec['diff'][0]))
            if not reused:
                if n >= len(saved):
                    c.write(out, r)
                    if (n+1) % 8 == 0:
                        print('placement', n+1, '/72', len(cache), flush=True)
                n += 1
    assert n == 72 and len(rows) == 96 and len(cache) <= 144
    return rows, dict(first_192_pairs=source, raw_sha256=c.sha(RAW),
                      lock_sha256=c.sha(LOCK), distinct_new_prompts=len(cache))


def summarize(rows, provenance):
    cells, effects = [], []
    for axis, mask in product(('NS', 'EW'), MASKS):
        groups = {}
        for cell in CELLS:
            g = {r['id']: r for r in rows if (r['axis'], r['mask'], r['condition']) == (axis, mask, cell)}
            assert len(g) == 6
            groups[cell] = g
            values = list(g.values())
            item = dict(axis=axis, mask=mask, condition=cell, n=len(g), token=values[0]['token'],
                        mean_D=mean(r['D'] for r in values), changed=sum(r['changed'] for r in values))
            for k in ARMS:
                counts = Counter(r[k]['action'] for r in values)
                item[k] = dict(actions={d:counts[d] for d in c.D},
                               reachable=sum(r[k]['reachable'] for r in values),
                               tied=sum(r[k]['tied'] for r in values))
            cells.append(item)
        for before, after in [('early_xy','late_xy'), ('early_yx','late_yx'),
                              ('early_xy','early_yx'), ('late_xy','late_yx')]:
            x, y = groups[before], groups[after]
            assert x.keys() == y.keys()
            delta = [y[i]['D'] - x[i]['D'] for i in x]
            effects.append(dict(axis=axis, mask=mask, before=before, after=after, n=len(x),
                                mean_delta_D=mean(delta), positive=sum(z>0 for z in delta),
                                zero=sum(z==0 for z in delta), negative=sum(z<0 for z in delta),
                                action_flips={k:sum(x[i][k]['action'] != y[i][k]['action'] for i in x)
                                              for k in ARMS}))
    return dict(exploratory=True, provenance=provenance, reused_pairs=24, additional_pairs=72,
                note='探索性位置与分句顺序对照。移动说明同时改变相邻标点和局部上下文，不能分离纯位置效应。'
                     '每组 6 个局面，可能共享提示。reachable 为参照续走可达，未让模型续走。'
                     'D 为改写减原文的 O17 指向分差，NS 取 west、EW 取 north 减其余方向最高 logit。'
                     'changed 为原文与改写间改选，action_flips 为同一版本跨条件改选。',
                cells=cells, contrasts=effects, pairs=rows)


def main(mode):
    checks = lock(mode)
    if mode != 'freeze':
        rows, prov = collect(checks, mode == 'run')
        if mode in ('create', 'verify'):
            doc = summarize(rows, prov)
            if mode == 'create':
                c.save(REPORT, doc)
            assert c.load(REPORT) == doc
    print('PASS placement', mode, len(checks), flush=True)


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in (['freeze'], ['run'], ['create'], ['verify']):
        raise SystemExit('python3 -B inputs/placement.py freeze|run|create|verify')
    if sys.argv[1] == 'freeze':
        py = Path(os.environ.get('MLX_PY', Path.home()/'venvs/mlx-vlm/bin/python')).expanduser()
        if py.is_file() and py.absolute() != Path(sys.executable).absolute():
            os.execv(str(py), [str(py), '-B', __file__, 'freeze'])
    main(sys.argv[1])
