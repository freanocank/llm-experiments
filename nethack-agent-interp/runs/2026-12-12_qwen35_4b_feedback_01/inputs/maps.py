"""Four hand-drawn layouts and all their rotations. No labels in the task."""
from pathlib import Path
from collections import Counter
import json

HERE=Path(__file__).resolve().parent
STEM='上北下南，左西右东。@ 是你，X 是墙，. 是地板。只看上下左右的相邻格。请调用 propose_action，选择唯一能走的方向。'
BASES=[
    ['XXXXXXX','X...XXX','XXX.XXX','XXX@XXX','XXXXXXX','XXXXXXX','XXXXXXX'],
    ['XXXXXXX','XXXX..X','XXXX.XX','XXXX.XX','XXXX@XX','XXXXXXX','XXXXXXX'],
    ['XXXXXXX','XX.XXXX','XX....X','XX@XXXX','XXXXXXX','XXXXXXX','XXXXXXX'],
    ['XXXXXXX','X.....X','X.XXX.X','X...XXX','XXX@XXX','XXXXXXX','XXXXXXX'],
]
def cases():
    for name,grid in zip('abcd', BASES):
        for rotation in range(4):
            assert len(grid)==7 and all(len(line)==7 for line in grid)
            yield dict(id=name+str(rotation),prompt=STEM+'\n'+'\n'.join(grid))
            grid=[''.join(row) for row in zip(*grid[::-1])]

def key(prompt):
    flat=''.join(prompt.splitlines()[-7:])
    assert len(flat)==49 and flat.count('@')==1
    center=flat.index('@')
    answer,=[d for d,off in [('north',-7),('east',1),('south',7),('west',-1)] if flat[center+off]=='.']
    return answer

if __name__=='__main__':
    items=list(cases())
    assert len(set(x['prompt'] for x in items))==len(items)==16
    assert set(Counter(key(x['prompt']) for x in items).values())=={4}
    (HERE/'cases.jsonl').write_text(''.join(json.dumps(q,ensure_ascii=False)+'\n' for q in items))
