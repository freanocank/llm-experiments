#!/usr/bin/env python3
"""Read a single snapshot of a local NetHack decision trace, with no game IPC."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import sys

METRICS = ('step', 'moves', 'score', 'depth', 'hp', 'hpmax', 'xl')
DIRECTIONS = ('north','east','south','west','northeast','southeast','southwest','northwest')
ALIAS = dict(zip(('n','e','s','w','ne','se','sw','nw'), DIRECTIONS))


def extract(pattern, s, default=''):
    m = re.search(pattern, s, re.M)
    return m.group(1).strip() if m else default


def valid(s):
    return bool(s and all(isinstance(s.get(k), int) for k in METRICS)
                and min(s['hpmax'], s['depth'], s['moves']) > 0)


def metrics(s):
    return {k: s[k] for k in METRICS}


def location(s):
    return [int(extract(r'\bBranch:(\d+)', s['state'], '-1')), s['depth'],
            extract(r'^\s*Player: (\(\d+,\s*\d+\))', s['state'])]


def direction(action, text):
    if action.startswith('explore:'):
        steps = extract(r'^\[EXPLORE\][^\n]*step\(s\): *([^\n]+)', text).split()
        action = steps[-1] if steps else ''
    if action.startswith('keys:') and action[5:] in 'kljhunby' and len(action) == 6:
        return DIRECTIONS['kljhunby'.index(action[5:])]
    return ALIAS.get(action,action) if action in ALIAS or action in DIRECTIONS else None


def audit(path):
    data = path.read_bytes()
    complete = data[:data.rfind(b'\n')+1]  # a writer may still be appending
    if not complete:
        raise ValueError('No complete trace lines')
    rows = [json.loads(x) for x in complete.splitlines()]
    first, final = rows[0], rows[-1]
    initial = first['before']
    if not valid(initial):
        raise ValueError('Missing initial live observation')
    last = initial
    issues, levels, gains, losses, blocks, walls = [], [], [], [], [], []
    wall_groups = collections.defaultdict(list)
    events = collections.defaultdict(list)
    counts = collections.Counter()
    stats = collections.defaultdict(collections.Counter)
    seen_levels = set()
    max_xl = initial['xl']
    min_ratio = (1.1, None)
    seen_done = False

    def observe(s, i):
        nonlocal max_xl, min_ratio, last
        if not valid(s):
            return
        last = s
        max_xl = max(max_xl, s['xl'])
        branch, depth, coord = location(s)
        if (branch, depth) not in seen_levels:
            levels.append(dict(decision=i, branch=branch, position=coord, **metrics(s)))
            seen_levels.add((branch, depth))
        frac = s['hp']/s['hpmax']
        if frac < min_ratio[0]:
            min_ratio = (frac, dict(decision=i, **metrics(s)))

    observe(initial,0)
    prev = None
    for line, row in enumerate(rows,1):
        i, req = row['decision'], row['request']
        a,b = row['before'],row['after']
        t = b['state']
        if i != line: issues.append([line,'decision',i])
        if any(row[k] != first[k] for k in ('session_id','character')): issues.append([line,'session drift'])
        if seen_done: issues.append([line,'after terminal'])
        if prev is not None:
            if prev == a:
                counts['matching_boundaries'] += 1
            else:
                issues.append([line,'mismatched before', sorted(k for k in prev.keys() | (a or {}).keys() if prev.get(k) != (a or {}).get(k))])
        prev = b
        seen_done = row['done']
        if row['done'] != ('[GAME OVER]' in t): issues.append([line,'terminal flag'])
        if row['blocked'] != ('[SAFETY BLOCK]' in t): issues.append([line,'block flag'])
        if not valid(a) or (not valid(b) and not row['done']):
            issues.append([line,'missing live stats'])
            continue
        if row['done'] and row.get('last_live') != metrics(a): issues.append([line,'last_live mismatch'])
        if req.startswith('force:'): events['override'].append(i)
        action = req.removeprefix('force:').strip()
        name = action.partition(':')[0]
        kind = 'direction' if name in DIRECTIONS or name in ALIAS else name
        bucket = stats[kind]
        bucket['requests'] += 1
        step = b['step'] - a['step']
        bucket['skill_steps'] += step
        if step < 0: issues.append([line,'step decreased'])
        if step == 0: counts['no_skill_step'] += 1
        if step > 1: counts['multiple_skill_steps'] += 1
        if row['blocked']:
            blocks.append(dict(decision=i,request=req,reason=extract(r'^\[SAFETY BLOCK\] (.*)', t)))
            bucket['safety_blocks'] += 1
            if metrics(a) != metrics(b): issues.append([line,'blocked but metrics changed'])
        if '[CRASH]' in t or '[ERROR]' in t or 'Unknown action:' in t: events['error'].append(i)
        if not valid(b):
            counts['unmeasured_moves'] += 1
            continue
        dm = b['moves'] - a['moves']
        if dm < 0: issues.append([line,'moves decreased'])
        counts['observed_moves'] += dm
        bucket['moves'] += dm
        counts['time_advanced' if dm > 0 else 'no_time_advanced'] += 1
        if dm > 1: counts['multiple_moves'] += 1
        observe(b,i)
        if b['xl'] > a['xl']:
            gains.append(dict(decision=i,previous=a['xl'],**metrics(b)))
        if b['xl'] < a['xl']: events['lost_level'].append(i)
        msg = extract(r'^Message: (.*)',t) if step > 0 else ''
        if b['hp'] < a['hp']:
            losses.append(dict(decision=i,request=req,moves=b['moves'],depth=b['depth'],
                               hp_before=a['hp'],hp_after=b['hp'],net_loss=a['hp']-b['hp'],message=msg))
        if re.search(r"it's (?:a wall|solid stone)\b",msg,re.I):
            d = direction(action,t)
            loc = location(b)
            walls.append(i)
            if d and loc[-1]: wall_groups[(*loc,d)].append(i)
        if step > 0:
            for label,pattern in (
                ('trap',r'you (?:trigger|fall into|step into|are caught in)|trap door opens|a bear trap closes on your foot'),
                ('discovery',r'you find (?:a|an) (?:hidden|secret)'),
                ('player_kill',r'you (?:kill|destroy|defeat|smite .* to death)\b'),
                ('food',r'you finish eating|you consume|you begin eating'),
                ('prayer',r'you (?:begin|finish) praying|you feel that .+ is (?:well-)?pleased'),
                ('vision',r'you (?:can see again|are blinded|cannot see)'),
            ):
                if re.search(pattern,msg,re.I): events[label].append(i)
        if extract(r'\bHunger:([^|\n]+)',t) != extract(r'\bHunger:([^|\n]+)',a['state']):
            events['hunger_status_change'].append(i)
        if 'CRITICAL DANGER' in t and 'CRITICAL DANGER' not in a['state']:
            events['critical_onset'].append(i)
        if re.search(r'^\[(?:EXPLORE|GOTO)\].*?(?:threat|condition_changed)',t,re.M):
            events['auto_danger_stop'].append(i)

    groups = [dict(branch=k[0],depth=k[1],position=k[2],direction=k[3],decisions=v)
              for k,v in wall_groups.items() if len(v)>1]
    repeated = sorted(i for g in groups for i in g['decisions'][1:])
    result = dict(session_id=first['session_id'],character=first['character'],done=final['done'],
        trace_sha256=hashlib.sha256(complete).hexdigest(),pending_bytes=len(data)-len(complete),
        continuity=dict(ok=not issues,expected=len(rows)-1,matched=counts['matching_boundaries'],issues=issues),
        requests=len(rows),skill_steps=final['after']['step']-initial['step'],
        initial=metrics(initial),last_valid=metrics(last),peak_depth=max(z['depth'] for z in levels),peak_xl=max_xl,
        moves_elapsed=last['moves']-initial['moves'],
        requests_by_outcome={k:counts[k] for k in ('no_skill_step','multiple_skill_steps','time_advanced','no_time_advanced','multiple_moves','unmeasured_moves')},
        by_type={k:dict(v) for k,v in sorted(stats.items())},
        first_level_visits=levels,level_ups=gains,lowest_live_hp_ratio=min_ratio[1],
        hp_loss_boundary_count=len(losses),largest_hp_loss=max(losses,key=lambda x:x['net_loss'],default=None),
        hp_losses=losses,blocked_count=len(blocks),blocked=blocks,
        walls=dict(count=len(walls),decisions=walls,unknown_direction=len(walls)-sum(map(len,wall_groups.values())),
                   repeated_count=len(repeated),repeated_decisions=repeated,groups=groups,
                   consecutive_repeats=[i for g in groups for j,i in zip(g['decisions'],g['decisions'][1:]) if i==j+1]),
        event_decisions=dict(events),
        notes=['A decision is one IPC request. It can cover multiple skill steps. Walk substeps are separate requests.',
               'Moves is NetHack time. Elapsed time excludes initial Moves and any terminal reset. Last valid score is not a final game score.',
               'Depth, XL, net HP loss and message matches use visible request boundaries. Intermediate events may not be recorded.',
               'Wall repeats require a fresh wall message after a step at the same branch, depth, tile and direction. Safety blocks are separate.'])
    if final['done']:
        result['terminal'] = dict(decision=final['decision'],request=final['request'],raw=metrics(final['after']),
                                message=extract(r'^Message: (.*)', final['after']['state']))
    return result


if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('trace', type=Path)
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    report=audit(args.trace)
    text=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    if args.output:
        # Never overwrite an existing trace or a previous audit.
        with args.output.open('x',encoding='utf-8') as out: out.write(text)
    else:
        sys.stdout.write(text)
    if not report['continuity']['ok']: sys.exit(1)
