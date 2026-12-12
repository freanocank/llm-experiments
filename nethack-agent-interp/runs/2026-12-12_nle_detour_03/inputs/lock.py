"""Append-only phase boundaries. Re-hash every ancestor before dependent work."""
from pathlib import Path
import sys,hashlib,json,datetime
R=Path(__file__).resolve().parents[1]
groups={
'localize':('','lock.py localize.py verify_localize.py policy.py config.json collect.py maps.py dsh.mjs','cases.jsonl dev.jsonl dev_states.npz'),
'replica':('','lock.py replicate.py verify_replicate.py config.json','cases.jsonl'),
'core':('localize replica','protocol.md lock.py engine.py engine_checks.py',''),
'select':('localize','', 'localize_dev_summary.json localize_dev.jsonl localize_dev_vectors.npz'),
'repair':('core','repair.py',''),
'long':('repair','long.py',''),
'replay':('core','replay.py orders.py',''),
}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check(name,freeze=False):
    assert __debug__
    deps,src,data=groups[name]
    files={}
    for d in deps.split():files[d+'-lock.json']=check(d)
    for folder,names in [('inputs',src),('outputs',data)]:
        for n in names.split():
            p=folder+'/'+n
            files[p]=sha(R/p)
    path=R/(name+'-lock.json')
    if freeze:
        with path.open('x') as f:
            json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=files),f,indent=2)
    assert json.loads(path.read_bytes())['files']==files,name
    return sha(path)
if __name__=='__main__':print(sys.argv[1],check(sys.argv[1],sys.argv[2:]==['freeze']))
