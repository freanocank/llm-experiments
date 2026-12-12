"""Post-hoc wire-format sensitivity check. Does not execute any tool or model."""
from pathlib import Path
import json
import re
import sys

if not __debug__:
    sys.exit('Assertions must be enabled.')
base=Path(__file__).resolve().parent
rows=[json.loads(s) for s in (base/'outputs/decisions.jsonl').read_text().splitlines()]
audit=json.loads((base/'logs/verification.json').read_text())
# Keep exactly one complete call at the end. A prose prefix is allowed here only.
suffix=re.compile(r'<tool_call>\s*<function=propose_action>\s*<parameter=direction>\s*(north|south|west|east)\s*</parameter>\s*</function>\s*</tool_call>\s*$')
changes=[]
matched=right=0
for r in rows:
    turn=r['blocked']['turns'][0]
    raw=turn['raw']
    result=suffix.search(raw)
    direction=result[1] if result and raw.count('<tool_call>')==1 else None
    if direction!=turn['direction']:
        changes.append(r['id'])
    matched+=bool(direction)
    right+=direction==audit['by_case'][r['id']][0]
assert len(rows)==16 and changes==['d2'] and (matched,right)==(15,9)
totals={}
for name,branch,index in [('initial','blocked',0),('wall','blocked',1),('review','review',1)]:
    turns=[r[branch]['turns'][index] for r in rows if r[branch] and len(r[branch]['turns'])>index]
    assert all(t['source']=='model' for t in turns)
    totals[name]=dict(calls=len(turns),input_tokens=sum(len(t['input_ids']) for t in turns),
                      output_tokens_including_stop=sum(len(t['output_ids']) for t in turns))
print(json.dumps(dict(post_hoc=True,first_only_suffix_parser=dict(changed=changes,valid=matched,correct=right),token_counts=totals),indent=2))
