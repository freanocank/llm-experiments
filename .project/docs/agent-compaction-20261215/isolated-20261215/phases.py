"""Extract pacing, post-compaction waits and observed prune bounds from the local event logs."""
from run_agent import base,session,json
def phases(folder):
 logs=session(folder/'dsh')
 sequence=[]; prunes=[];turn=0;last=None;pause=None;success=0;attempts=0
 for i,row in enumerate(logs):
  k=row['type']; at=row.get('time'); d=row.get('data',{})
  if k=='turn/start':turn+=1
  if k=='step/start':start=at
  if k=='compaction/prune':
   prunes.append(dict(turn=turn,token_count=d['shadowedTokenCount'],prev_gap_ms=at-logs[i-1]['time'],since_turn_ms=at-max(v['time'] for v in logs[:i] if v['type']=='turn/start')))
  if k=='compaction/start':
   if pause is None:pause=at
   attempts+=1
  if k=='compaction/summary':success+=1
  if k=='assistant/message':
   first=next(q['time'] for q in d['stream'] if q.get('time'))
   u=d['usage']; total=u.get('inputTokens',0)+u.get('cacheReadTokens',0)+u.get('cacheWriteTokens',0)
   sequence.append(dict(turn=turn,seq=row['seq'],attempts=attempts,summaries=success,
     hit=u.get('cacheReadTokens',0),tokens=total,first_s=(first-start)/1000,
     from_first_attempt_or_step_s=(first-(pause if pause is not None else start))/1000))
   pause=None;success=0;attempts=0
 return dict(run=folder.name,prunes=prunes,blocks=sequence)
if __name__=='__main__':
 rows=[phases(f.parent) for f in sorted(base.glob('agent-*/result.json'))]
 for x in rows:
  print(x['run'],x['prunes'],max(t['from_first_attempt_or_step_s'] for t in x['blocks']),[(q['tokens'],q['hit'],q['first_s'],q['from_first_attempt_or_step_s']) for q in x['blocks'] if q['summaries']])
 (base/'report/phases.json').write_text(json.dumps(rows,indent=2)+'\n')
