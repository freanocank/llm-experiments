"""Verify the sealed eighth study locally, including input links, logs and digests."""
import json,hashlib,sys,re
from pathlib import Path
from urllib.parse import unquote
from independent import scorecheck
R=Path(__file__).resolve().parents[1];root=R.parents[2]
def read(p):return json.loads(p.read_bytes())
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check_docs():
    for p in R.rglob('*.md'):
        for dest in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if '://' in dest or dest.startswith('#'):continue
            q=(p.parent/unquote(dest.split('#')[0])).resolve()
            assert q.is_relative_to(root) and q.is_file(),(p,dest)
    for name in ('verify','full'):
        log=(R/'logs'/(name+'.log')).read_text()
        assert log.strip().endswith('PASS '+name) and 'Traceback' not in log
    assert "KeyError:" in (R/'logs/follow_score.log').read_text()
    assert 'PASS follow-up scoring' in (R/'logs/follow_corrected.log').read_text()
    print('PASS local links, both validation logs and scoring correction')
def inventory():
    doc=read(R/'run-manifest.json')
    assert doc['status']=='complete' and doc['validation_status']=='passed' and doc['run_id']==R.name
    paths=set()
    for item in doc['inputs']+doc['outputs']:
        f=(root/item['path']).resolve()
        assert f.is_relative_to(root) and f not in paths and f.stat().st_size==item['bytes'] and digest(f)==item['sha256'],f
        paths.add(f)
    files={p for p in R.rglob('*') if p.is_file() and not p.name.startswith('.') and '__pycache__' not in p.parts and p.name!='run-manifest.json'}
    assert files=={p for p in paths if p.is_relative_to(R)} and len(paths-files)==9
    attachments=read(root/'.project/artifacts/local-artifacts.json')['files']
    for p in (R/'outputs').glob('*.npz'):
        a=[x for x in attachments if x['path']==str(p.relative_to(root))]
        assert len(a)==1 and a[0]['availability']=='local_only' and a[0]['sha256']==digest(p)
    print('PASS',len(files),'files, 9 upstream dependencies, 3 local activation archives')
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--draft'])
    if len(sys.argv)==1:inventory()
    check_docs();scorecheck()
