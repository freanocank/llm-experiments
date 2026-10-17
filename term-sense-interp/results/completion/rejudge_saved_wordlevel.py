from pathlib import Path
import sys,json,hashlib,collections
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from _evaluation import classify_literal
from _readout import atomic_write_jsonl
base=ROOT/'results/completion'; out=base/'saved_wordlevel_rejudged';out.mkdir(exist_ok=True)
ds={(r['term'],r['condition']):r for r in map(json.loads,(ROOT/'data/processed/dataset.jsonl').read_text().splitlines())}
summary={}
for p in sorted((ROOT/'results/analysis').glob('wordlevel_*.jsonl')):
 if 'BOSBUG' in p.name: continue
 raw=p.read_bytes(); source_hash=hashlib.sha256(raw).hexdigest(); rows=[json.loads(x) for x in raw.decode().splitlines() if x.strip()]
 if not rows or not all('gen' in r for r in rows): continue
 revised=[]
 for n,r in enumerate(rows,1):
  d=ds[r['term'],r['condition']]
  assert all(r.get(c,d[c])==d[c] for c in ('cand_everyday','cand_gaming'))
  e=classify_literal(r['gen'],d['cand_everyday'],d['cand_gaming'])
  revised.append({**r,'cand_everyday':d['cand_everyday'],'cand_gaming':d['cand_gaming'],**e,'gen_pick':e['literal_label'],'legacy_gen_pick':r.get('gen_pick'),'run_identity':'legacy_not_verified','source_file':str(p.relative_to(ROOT)),'source_line':n,'source_sha256':source_hash})
 atomic_write_jsonl(out/(p.stem+'.literal-v2.jsonl'),revised)
 summary[p.name]={'n_rows':len(rows),'unique_keys':len({(r['term'],r['condition']) for r in rows}),'source_sha256':source_hash,'run_identity':'legacy_not_verified','labels':dict(collections.Counter(r['literal_label'] for r in revised))}
 assert hashlib.sha256(p.read_bytes()).hexdigest()==source_hash
(out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print({p:r['n_rows'] for p,r in summary.items()})
