from pathlib import Path
import datetime,hashlib,json
R=Path(__file__).resolve().parents[1]
F=R/'freeze.json'
KEYS=['inputs/'+n for n in 'lock.py protocol.md config.json dsh.mjs policy.py nle_lab.py patch.py verify_patch.py replica.py verify_replica.py'.split()]+['outputs/'+n for n in 'fixtures.jsonl exclusions.jsonl engine_checks.json dev.jsonl'.split()]
def hashes():
    return {n:hashlib.sha256((R/n).read_bytes()).hexdigest() for n in KEYS}
def check():
    if json.loads(F.read_text())['files']!=hashes():raise RuntimeError("Frozen inputs changed")
    return True
if __name__=='__main__':
    if not F.exists():
        assert not any((R/'outputs'/n).exists() for n in ['policy.jsonl','free.jsonl','paths.jsonl','patch.jsonl','replica.jsonl'])
        meta=json.loads((R/'run-manifest.json').read_text())
        now=datetime.datetime.now(datetime.timezone.utc).isoformat()
        with F.open('x') as f:json.dump(dict(frozen_utc=now,code=meta['code'],files=hashes()),f,indent=2)
        meta.update(started_utc=now,status='running')
        (R/'run-manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
    print('freeze',check(),json.loads(F.read_text())['frozen_utc'])
