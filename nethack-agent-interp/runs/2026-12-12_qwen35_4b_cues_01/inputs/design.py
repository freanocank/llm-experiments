from pathlib import Path
import json, random
base=Path(__file__).resolve().parent
data=[json.loads(x) for x in (base/'directions.jsonl').read_text().splitlines()]
key=json.loads((base/'directions-key.json').read_text())
dirs=dict(north=(0,-1),east=(1,0),south=(0,1),west=(-1,0))
items=[]
def add(mode,source,goal,parts,hint=None):
    ident='-'.join([mode,source]+([hint] if hint else []))
    items.append(dict(id=ident, mode=mode, source=source, goal=goal, hint=hint, prompt='\n'.join([header]+parts)))
for r in data:
    source=r['id']
    header,*grid=r['prompt'].splitlines()
    goal,=[d for d,(x,y) in dirs.items() if grid[2+y][2+x]=='.']
    assert goal==key[source]['direction']
    add('map',source,goal,grid)
    for h in [*dirs,'unknown']:
        cue=['Passable moves: '+h]
        if h==goal: add('true',source,goal,grid+cue,h)
        elif h=='unknown': add('unknown',source,goal,grid+cue,h)
        else:
            add('last',source,goal,grid+cue,h)
            add('first',source,goal,cue+grid,h)
for d,(dx,dy) in dirs.items():
    clean=[''.join('@' if (x,y)==(0,0) else '.' if (x,y)==(dx,dy) else 'X'
                   for x in range(-2,3)) for y in range(-2,3)]
    add('clear',d,d,clean)
    add('label',d,d,['Passable moves: '+d],d)
assert len(set(r['id'] for r in items))==len(set(r['prompt'] for r in items))==len(items)==80
random.Random(1212).shuffle(items)
with (base/'cases.jsonl').open('x') as f:
    for row in items:print(json.dumps(row,ensure_ascii=False),file=f)
