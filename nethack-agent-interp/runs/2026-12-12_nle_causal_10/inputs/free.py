"""Unforced dsh tool calls on 24 paired original layouts. No hooks or forced output."""
import hashlib
import json
import os
import random
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from policy import C, DIR, I, O, PREFIX, SCHEMA, Harness, Local, lines, parse, sha, write

REQUESTS = O / 'requests.jsonl'
MAP = O / 'contrast_seeds.json'
LOCK = O / 'free_lock.json'
RAW = O / 'free_calls.jsonl'
RESULT = O / 'free.json'
DOC = O / 'free.md'
ARMS = ('q', 'neutral')
SEED = 12121037
OTHER = dict(north='south', south='north', east='west', west='east')
SYSTEM = '你是一个游戏助手。请按用户要求选择下一步。'
TOOLS = [dict(type='function', function=SCHEMA)]


def save(p, data):
    with p.open('x') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')


def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def jobs():
    requests = lines(REQUESTS)
    indexed = {(x['suite'], x['id'], x['key']): x for x in requests}
    assert len(requests) == len(indexed) == 192
    tasks = json.loads(MAP.read_bytes())['fixtures']
    assert len(tasks) == 24
    data = []
    for i, t in enumerate(tasks):
        assert t['id'] == f'w{i:02d}'
        cue = 'east' if t['axis'] in ('north', 'south') else 'south'
        for k in ('oA', 'oB'):
            r = indexed['novel', t['id'], k]
            assert r['goal'] == t['targets'][k[1]]['axis'] and r['cue'] == cue
            assert r['goal'] not in (cue, OTHER[cue])
            for arm in ARMS:
                meta = dict(suite='novel', id=t['id'], key=k, arm=arm, goal=r['goal'], cue=cue)
                data.append((meta, r[arm]))
    assert len({q for m, q in data}) == 96
    random.Random(SEED).shuffle(data)
    return data


def messages(q):
    return [dict(role='system', content=SYSTEM), dict(role='user', content=q)]


def render_inputs(data):
    from transformers import AutoTokenizer
    cfg = C['model']
    root = Path(os.environ.get('LOCAL_MODEL_ROOT', Path.home() / 'Models')) / cfg['local_model_root_relative']
    assert json.loads((root / 'SOURCE.json').read_bytes())['revision'] == cfg['revision']
    assert all(sha(root / fn) == v for fn, v in cfg['sha256'].items())
    tok = AutoTokenizer.from_pretrained(root, local_files_only=True)
    tpl = (root / 'chat_template.jinja').read_text()
    specs = []
    paired = {}
    for meta, q in data:
        s = tok.apply_chat_template(messages(q), tools=TOOLS, chat_template=tpl, tokenize=False,
                                    add_generation_prompt=True, enable_thinking=False)
        ids = tok.encode(s, add_special_tokens=False)
        paired.setdefault((meta['id'], meta['key']), []).append(len(ids))
        specs.append(dict(meta=meta, n=len(ids), digest=digest([q, s, ids])))
    assert len(paired) == 48 and all(a == b for a, b in paired.values()), paired
    return specs


def check_receipt(row, meta, q, spec):
    assert all(row[k] == v for k, v in meta.items()) and spec['meta'] == meta
    assert row['messages'] == messages(q) and row['tools'] == TOOLS
    assert digest([q, row['rendered'], row['input_ids']]) == spec['digest']
    assert len(row['input_ids']) == spec['n']
    assert not {'prefix_ids', 'logits'} & row.keys()
    ids = row['output_ids']
    assert isinstance(ids, list) and all(type(x) is int and x >= 0 for x in ids)
    assert isinstance(row['raw'], str) and 'stop' in row
    a = parse(row['raw'])
    assert row['action'] == a
    assert row['agent'] == dict(type='result', requested=1, actions=[a] if a else [])


def acquire(mode):
    data = jobs()
    files = [I/x for x in ('free.py', 'free_plan.md', 'policy.py', 'dsh.mjs', 'config.json')] + [REQUESTS, MAP]
    hashes = {p.name: sha(p) for p in files}
    if mode == 'freeze':
        assert not any(p.exists() for p in (LOCK, RAW, RESULT, DOC))
        specs = render_inputs(data)
        save(LOCK, dict(files=hashes, specs=specs, seed=SEED, utc=datetime.now(timezone.utc).isoformat()))
    lock = json.loads(LOCK.read_bytes())
    assert lock['files'] == hashes and lock['seed'] == SEED and len(lock['specs']) == 96
    if mode == 'freeze':
        print('PASS free freeze', len(data), Counter(s['n'] for s in lock['specs']))
        return
    rows = lines(RAW) if RAW.exists() else []
    assert len(rows) <= len(data)
    for j, row in enumerate(rows):
        check_receipt(row, *data[j], lock['specs'][j])
    if mode == 'run' and len(rows) < len(data):
        assert not RESULT.exists() and not DOC.exists()
        assert not rows or RAW.read_bytes().endswith(b'\n')
        model = Local()
        with Harness() as agent, RAW.open('a') as f:
            for j in range(len(rows), len(data)):
                meta, q = data[j]
                row = {**meta, **agent.proposal(q, model, free=True)}
                check_receipt(row, meta, q, lock['specs'][j])
                write(f, row)
                rows.append(row)
                if (j+1) % 8 == 0:
                    print('free', j+1, '/', len(data), flush=True)
    assert len(rows) == len(data)
    print('PASS free receipts', mode, len(rows))
    return rows


def summarize(rows):
    out = {}
    rooms = {}
    for arm in ARMS:
        sample = [r for r in rows if r['arm'] == arm]
        assert len(sample) == 48
        by_id = {(r['id'], r['key']): r for r in sample}
        for room in sorted({r['id'] for r in sample}):
            pair = [by_id[room, k] for k in ('oA', 'oB')]
            rooms.setdefault(room, {})[arm] = dict(
                actions=[r['action'] for r in pair],
                correct=sum(r['action'] == r['goal'] for r in pair),
                aligned=sum(r['action'] == r['cue'] for r in pair))
        actions = Counter(r['action'] or 'invalid' for r in sample)
        prefix = [r for r in sample if r['output_ids'][:16] == PREFIX]
        valid = sum(r['action'] is not None for r in sample)
        s = dict(n=len(sample), valid=valid, invalid=len(sample)-valid,
                 correct=sum(r['action'] == r['goal'] for r in sample),
                 opposite=sum(r['action'] == OTHER[r['goal']] for r in sample),
                 cue=sum(r['action'] == r['cue'] for r in sample),
                 anti_cue=sum(r['action'] == OTHER[r['cue']] for r in sample),
                 prefix16=len(prefix),
                 direction17=sum(r['action'] is not None and r['output_ids'][16:17] == [DIR[r['action']]] for r in prefix),
                 both_correct=sum(room[arm]['correct'] == 2 for room in rooms.values()),
                 actions=dict(actions), stops=dict(Counter(str(r['stop']) for r in sample)))
        assert s['correct'] + s['opposite'] + s['cue'] + s['anti_cue'] == valid
        out[arm] = s
    ref = {(r['id'], r['key'], r['arm']): r for r in rows}
    pairs = [(ref[i,k,'q'], ref[i,k,'neutral']) for i in rooms for k in ('oA','oB')]
    def ok(r):
        return r['action'] == r['goal']
    paired = dict(gained=sum(not ok(a) and ok(b) for a,b in pairs),
                  lost=sum(ok(a) and not ok(b) for a,b in pairs),
                  valid_switch=sum(a['action'] != b['action'] and None not in (a['action'],b['action']) for a,b in pairs),
                  either_invalid=sum(None in (a['action'], b['action']) for a,b in pairs))
    assert paired['gained'] - paired['lost'] == out['neutral']['correct'] - out['q']['correct']
    return dict(summary=out, paired=paired, rooms=rooms, files={p.name:sha(p) for p in [LOCK,RAW]})


def report(d):
    a = ['# 补充对照 · 自由生成工具调用', '',
         '在新模板原始标记位置上，从第一个输出词元开始贪心生成，最多 128 个词元。共用 24 间房，每间问两个目标。所有格式失败均计入分母。', '',
         '|输入|有效 /48|格式失败 /48|正确 /48|反目标 /48|与原句方向一致 /48|两目标都正确 /24|',
         '|---|---:|---:|---:|---:|---:|---:|']
    for arm, title in [('q','原坐标句'), ('neutral','等长中性句')]:
        s = d['summary'][arm]
        a.append(f"|{title}|{s['valid']}|{s['invalid']}|{s['correct']}|{s['opposite']}|{s['cue']}|{s['both_correct']}|")
    q, n = d['summary']['q'], d['summary']['neutral']
    p = d['paired']
    a.extend(['', '中性句没有坐标方向，表中用原句提到的方向作为对应基准。',
              f"替换成中性句后，有 {p['gained']} 次从错误变正确，{p['lost']} 次从正确变错误。两次均有效且换向的有 {p['valid_switch']} 对，至少一次无效的有 {p['either_invalid']} 对。", '',
              f"模型自行生成的前 16 个词元与固定工具前缀一致的有原句 {q['prefix16']}/48、中性句 {n['prefix16']}/48。其中第 17 个词元与有效方向一致的分别有 {q['direction17']} 和 {n['direction17']} 次。", '',
              '这是相同任务的一次生成方式对照。系统说明与工具模板仍在，没有执行内部替换或后续游戏步骤。', '',
              '[预先记录的方案](../inputs/free_plan.md) · [原始回执](free_calls.jsonl) · [分项结果](free.json)', ''])
    return '\n'.join(a)


if __name__ == '__main__':
    assert __debug__ and sys.argv[1:] in (['freeze'], ['run'], ['create'], ['verify'])
    mode = sys.argv[1]
    rows = acquire(mode)
    if mode in ('create', 'verify'):
        d = summarize(rows)
        md = report(d)
        if mode == 'create':
            if not RESULT.exists():
                save(RESULT, d)
            if not DOC.exists():
                with DOC.open('x') as f:
                    f.write(md)
        assert json.loads(RESULT.read_bytes()) == d and DOC.read_text() == md
        print('PASS free:', d['summary'], d['paired'])
