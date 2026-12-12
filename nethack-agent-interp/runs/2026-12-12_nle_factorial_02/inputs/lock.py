from pathlib import Path
import json,hashlib,datetime,sys
R=Path(__file__).resolve().parents[1]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def core():
    names=['inputs/'+k for k in 'config.json dsh.mjs policy.py nle_lab.py sample.py study.py lock.py protocol.md'.split()]+['outputs/'+k for k in 'maps.jsonl sample_exclusions.jsonl dev.jsonl calibration.json'.split()]+['../2026-12-12_nle_causal_01/outputs/'+k for k in ['fixtures.jsonl','adjacent_maps.jsonl']]
    return {k:digest(R/k) for k in names}
def check():
    if core()!=json.loads((R/'freeze.json').read_bytes())['files']:raise RuntimeError('Main lock differs')
    return True
def extra(stage,create):
    files={'transfer':['transfer.py','verify_transfer.py'],'probe':['probe.py'],'execute':['execute.py']}[stage]
    hashes={k:digest(R/k) for k in ['freeze.json']+['inputs/'+s for s in files]}
    path=R/(stage+'-lock.json')
    if create:
        assert not (R/'outputs'/dict(transfer='transfer.jsonl',probe='probe.json',execute='executions.jsonl')[stage]).exists()
        with path.open('x') as f:json.dump(dict(utc=now(),files=hashes),f,indent=2)
    assert hashes==json.loads(path.read_text())['files']
    print('PASS',stage)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    if sys.argv[1:]==['freeze']:
        assert not (R/'outputs/neutral.jsonl').exists() and len((R/'outputs/dev.jsonl').read_text().splitlines())==96
        ts=now()
        with (R/'freeze.json').open('x') as f:json.dump(dict(utc=ts,files=core()),f,indent=2)
        p=R/'run-manifest.json'
        m=json.loads(p.read_text())
        m.update(status='running',started_utc=ts)
        p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    print('PASS main',check(),json.loads((R/'freeze.json').read_text())['utc'])
    if sys.argv[1:] and sys.argv[1]!='freeze':extra(sys.argv[1],sys.argv[2:]==['freeze'])
