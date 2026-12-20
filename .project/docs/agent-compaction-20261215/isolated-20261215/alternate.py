"""Secondary format sensitivity. Never changes the original exact scoring."""
from score import *
def cells(s,labels,single):
 v=parse(s)
 if v is None:
  items=[parse(t) for t in re.findall(r'```(?:json)?\s*([\s\S]*?)```',s,re.I)]
  if len(items)==1:v=items[0]
 if single and (isinstance(v,dict) or (isinstance(v,list) and len(v)==3)):v=[v]
 if not isinstance(v,list):return []
 out=[]
 for row in v:
  if isinstance(row,dict):
   extra=set(row)-set(labels)
   row=[row.get(key) for key in labels]+([row[extra.pop()]] if len(extra)==1 else [])
  out.append(row)
 return out
def normalize(a):
 labels=['step','gradient_norm_before_clip','supervised_tokens'] if a['task']=='train' else ['id','G1_out','E3_out']
 alt=[]
 for i,s in enumerate(a['answers']):
  rows=cells(s,labels,i<6)
  alt.append(json.dumps((rows[0] if len(rows)==1 else []) if i<6 else rows,ensure_ascii=False))
 return {**a,'answers':alt}
if __name__=='__main__':
 for p in sorted(root.glob('agent-*/numeric.json')):
  x=json.loads(p.read_text());print(p.parent.name,score(normalize(x)))
