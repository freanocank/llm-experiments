"""Supplementary locks. Never replace an existing receipt."""
from lock import R,digest,now,check,extra
import json,sys
def lock(path,names,create):
    if create:
        with (R/path).open('x') as f:
            json.dump(dict(utc=now(),files={k:digest(R/k) for k in names}),f,indent=2)
    fp=json.loads((R/path).read_text())
    if names:assert sorted(names)==sorted(fp['files'])
    for name,key in fp['files'].items():assert digest(R/name)==key,name
    print('PASS',path,fp['utc'])
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    check()
    for k in ['transfer','probe','execute']:extra(k,False)
    new=sys.argv[1:]==['freeze']
    if new:assert not (R/'outputs/subspace.jsonl').exists()
    for k in ['robustness-lock.json','subspace-plan-lock.json']:lock(k,[],False)
    f=['inputs/subspace.py','inputs/lock_extra.py','subspace-plan-lock.json','outputs/vectors.npz',
       'outputs/probe.json','outputs/transfer.jsonl','outputs/neutral.jsonl']
    if (R/'inputs/verify_subspace.py').exists():f.append('inputs/verify_subspace.py')
    lock('subspace-lock.json',f,new)
