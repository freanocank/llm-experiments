"""Compute descriptive difference-in-differences directly from aggregate cell totals."""
import json
from pathlib import Path
import numpy as np


def effects(arms, mode, outcome):
    def value(model,budget,prompt):
        r=arms[f'{model}/{budget}/{prompt}'][mode]
        if outcome=='count':
            return r['n']
        return r['totals'][outcome]
    delta = np.array([[value(m,b,'review_natural')-value(m,b,'review')
                      for b in (0,64)] for m in ('4B','27B')])
    return dict(prompt_delta=delta.tolist(),budget_by_prompt=(delta[:,1]-delta[:,0]).tolist(),
                model_by_prompt=(delta[1]-delta[0]).tolist(),
                triple=float((delta[1,1]-delta[1,0])-(delta[0,1]-delta[0,0])))


if __name__=='__main__':
    data=json.loads(Path('local.json').read_bytes())
    out={'pass_count':effects(data['arms'],'raw','count')}
    for i,m in enumerate(data['metrics']):
        out[m]=effects(data['arms'],'fixed',i)
    print(json.dumps(out,indent=1))
