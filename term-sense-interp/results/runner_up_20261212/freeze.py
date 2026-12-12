"""Write all inputs, prior inventory checksums and the prospective local lock exactly once."""
from design import *
if __name__=='__main__':
    assert not (B/'design_lock.json').exists() and not list(B.glob('*_run*'))
    cases,packs,inputs=build()
    put(B/'disjoint.json',overlap(cases))
    put(B/'packs.json',packs)
    with (B/'sources.jsonl').open('x') as f:
        for r in cases:emit(f,r)
    for m in MODELS:put(B/(m+'_inputs.json'),inputs[m])
    names='general.txt tech.txt games.txt examples.txt design.py freeze.py forecast.py run.py protocol.md disjoint.json packs.json sources.jsonl qwen_inputs.json yi_inputs.json'.split()
    put(B/'design_lock.json',lock([B/n for n in names]))
    print('Design frozen',len(cases),len(packs))
