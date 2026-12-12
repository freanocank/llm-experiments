"""Offline replay of selected visible features. No IPC, no engine reset, no model."""
import hashlib, importlib.util, json, re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
trace=root/'data/raw/trace-1031.jsonl'
data=[json.loads(line) for line in trace.read_text().splitlines()]
def read(i): return data[i-1]['after']
def observe(z, module):
    raw=z['state']
    xy = re.search(r'Player: \((\d+),(\d+)\)',raw)
    px,py=map(int,xy.groups())
    m=re.search(r'^Message: (.+)$',raw,re.M)
    stats=[0]*27
    stats[0:2]=[px,py-1]
    for k,j in [('hp',10),('hpmax',11),('score',9),('xl',18),('moves',20),('depth',12)]:stats[j]=z[k]
    stats[21]=1
    stats[24]=z['depth']
    screen=[bytearray(80*b' ') for _ in range(24)]
    for line in raw.split('Map (@ = you,')[1].splitlines()[3:24]:
        r=int(line[0:2])
        screen[r][:79]=line[3:82].ljust(79).encode('ascii','replace')
    assert screen[py][px]==ord('@')
    return dict(blstats=stats,tty_chars=screen,message=bytearray(m[1].encode() if m else b''),inv_strs=[bytearray() for _ in range(55)],inv_letters=[0]*55)
def examine(folder):
    path=root/'frozen'/('env_'+folder.replace('.', '_')+'.py')
    spec=importlib.util.spec_from_file_location(folder,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    # Reconstruct only available fields, including messages. Mask the pet marker
    # as underlying floor for pathfinding since its glyph type is not in the trace.
    def blank():
        obj=module.NLEEnv.__new__(module.NLEEnv)
        obj._map_cache=[[' ']*module.MAP_COLS for _ in range(module.MAP_ROWS)]
        obj._known_hazards={};obj._current_depth=None;obj._item_knowledge={}
        obj._prev_hp=None;obj._last_damage=0;obj._major_hit_until=-1
        obj._obs=None;obj.history=[];obj.turn=0;obj.log_dir=None;obj.verbose=False
        return obj
    e=blank()
    def update(i):
        z=read(i)
        e.turn=z['step']
        e._obs=observe(z,module)
        for row in e._obs['tty_chars']: row[:]=row.replace(b'd',b'.')
        e._update_map_cache(e._obs)
    first=None
    for i in range(292,306):
        update(i)
        if (4,37,18) in e._known_hazards and first is None:
            first={'request':i,'moves':read(i)['moves']}
    def route():
        path,goal=e._bfs(36,18,{(38,18)})
        return dict(path=path,east_block=e.check_action_safety('east') or None)
    normal=route()
    # Hold terrain and the literal '^' observation fixed, only remove cached entry.
    e._known_hazards.pop((4,37,18),None)
    ablated=route()
    # If input contains a single reported trap and it has been memorized, does
    # a direct request into that coordinate get rejected from the other side?
    e=blank();update(299);update(307)
    west=e.check_action_safety('west') or None
    return dict(version=folder,
                file_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),detected=first,normal=normal,
                without_cache=ablated,west_at_1031=west)
def test():
    result=[examine(name) for name in ('5.4.0','5.5.0','5.5.1')]
    assert [r['detected']['moves'] for r in result]==[1017,1023,1017]
    assert [bool(r['normal']['east_block']) for r in result]==[False,True,True]
    assert [bool(r['west_at_1031']) for r in result]==[False,True,True]
    assert all(r['normal']['path']==['northeast','southeast'] for r in result)
    assert all(r['without_cache']['path']==['east','east'] for r in result)
    return dict(trace_sha256=hashlib.sha256(trace.read_bytes()).hexdigest(),variants=result)
if __name__=='__main__':
    print(json.dumps(test(),ensure_ascii=False,indent=2))
