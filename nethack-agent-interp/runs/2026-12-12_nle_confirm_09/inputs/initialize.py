"""Make independent run records for a replay without copying prior results."""
import sys,json,subprocess,platform
from pathlib import Path
R=Path(__file__).resolve().parents[1]
from datetime import datetime,timezone
def now():return datetime.now(timezone.utc).isoformat()
def save(path,data):
    with path.open('x') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
def dependencies():
    from wild_design import PREV,P5,P6,P7,P8
    return [PREV,P5,P6,P7]+[P8/'outputs'/k for k in ('wild_seeds.json','contrast_seeds.json','follow_seeds.json')]
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    if sys.argv[1]=='init':
        dest=Path(sys.argv[2]).resolve()
        assert dest.parent==R.parent and not (dest/'run-manifest.json').exists()
        m=json.loads((R/'run-manifest.json').read_text())
        schema=json.loads((R.parents[2]/'.project/templates/run-manifest.json').read_text())
        schema.update(schema_version=1,experiment_id=m['experiment_id'],run_id=dest.name,
              created_utc=now(),status='planned',validation_status='not_run',question=m['question'],
              baseline_run_id=R.name,changes_from_baseline=['Independent sequential replay with the same policy and seeds.'],
              code=dict(commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),dirty=True),
              environment=dict(platform=platform.platform(),python=platform.python_version()),generation=m['generation'],
              command='bash inputs/reproduce.sh new '+dest.name,
              notes=['This is a reproduction. Recheck environment and record receipts separately.'])
        save(dest/'run-manifest.json',schema)
        for name,doc in [('README.md','Separate rerun. See run-manifest.json.'),('README_ZH.md','独立复跑批次，进度见 run-manifest.json。')]:
            with (dest/name).open('x') as f:f.write('# '+dest.name+'\n\n[English](README.md) | [中文](README_ZH.md)\n\n'+doc+'\n')
    elif sys.argv[1] in ('running','complete','failed'):
        import hashlib,os
        p=R/'run-manifest.json'
        doc=json.loads(p.read_bytes())
        assert doc['run_id']==R.name and doc['baseline_run_id'] and doc['status'] in ('planned','running')
        def item(x):
            with x.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
            return dict(path=str(x.relative_to(R.parents[2])),sha256=h,bytes=x.stat().st_size)
        phase=sys.argv[1]
        doc.update(status=phase)
        if phase=='running':doc['started_utc']=now()
        else:
            ok=phase=='complete'
            doc.update(validation_status='passed' if ok else 'failed',completed_utc=now())
            files=lambda path:[x for x in sorted(path.iterdir()) if x.is_file() and not x.name.startswith('.')]
            doc['inputs']=list(map(item,files(R/'inputs')+dependencies()))
            doc['outputs']=list(map(item,files(R/'outputs')))
            doc['notes']=['Strict replay. Receipts in outputs and logs/reproduction.log. Manual notes and original validation history stay in the source batch. Model identity checks are in config.json. Strict replay uses the original Study 04, 05, 06, 07 and 08 dependencies.']
            if ok:
                doc['model'].update(id=json.loads((R/'inputs/config.json').read_bytes())['model']['repo'],revision=json.loads((R/'inputs/config.json').read_bytes())['model']['revision'])
        q=p.with_suffix('.new')
        save(q,doc);os.replace(q,p)
    else:raise SystemExit('Invalid replay phase')
