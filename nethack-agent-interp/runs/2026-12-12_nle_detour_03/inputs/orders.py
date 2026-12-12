"""Construct the first-action test and distinguish it from closed-loop play."""
import sys
from policy import lines,write,O
from maps import go,path,point
from lock import check
def orders():
    actions={arm:{r['id']:r['action'] for r in lines(O/f'{name}.jsonl')}
        for arm,name in [('raw','test'),('steer','repair'),('1p5b','replicate_1p5b'),('7b','replicate_7b')]}
    for r in sorted(lines(O/'test.jsonl'),key=lambda r:r['id']):
        g=r['grid']
        n=len(r['route'])
        for arm in ('oracle',*actions):
            first=r['optimal'] if arm=='oracle' else actions[arm][r['id']]
            p=go(g,point(g,'@'),first)
            steps=[first]+path(g,p)
            assert len(steps)==n+(0 if first==r['optimal'] else 2)
            yield dict(id=r['id'],grid=g,seed=r['seed'],arm=arm,actions=steps[:n])
if __name__=='__main__':
    check('replay')
    assert sys.argv[1:] in (['make'],['verify'])
    data=list(orders())
    assert len(data)==960
    if sys.argv[1]=='make':
        with (O/'orders.jsonl').open('x') as fp:
            for r in data:write(fp,r)
    assert data==lines(O/'orders.jsonl')
    print('PASS all first steps and continuations')
