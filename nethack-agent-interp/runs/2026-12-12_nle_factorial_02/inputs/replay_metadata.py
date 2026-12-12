"""Make independent run records for a replay without copying prior results."""
import sys,json,subprocess,platform
from pathlib import Path
from lock import R,digest,now
def save(path,data):
    with path.open('x') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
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
              environment=dict(platform=platform.platform(),python=platform.python_version()),
              command='bash inputs/reproduce.sh new '+dest.name,
              notes=['This is a reproduction. Recheck environment and record receipts separately.'])
        save(dest/'run-manifest.json',schema)
        for name,doc in [('README.md','Separate rerun. See run-manifest.json.'),('README_ZH.md','独立复跑批次，进度见 run-manifest.json。')]:
            with (dest/name).open('x') as f:f.write('# '+dest.name+'\n\n[English](README.md) | [中文](README_ZH.md)\n\n'+doc+'\n')
    elif sys.argv[1]=='supplements':
        for k,files in [('subspace-plan',['freeze.json','inputs/subspace-plan.md','probe-lock.json','transfer-lock.json']),
                        ('binding-probe-plan',['freeze.json','inputs/binding-probe-plan.md','probe-lock.json','outputs/probe.json']),
                        ('robustness',['freeze.json','inputs/robustness-plan.md','outputs/calibration.json','outputs/neutral.jsonl'])]:
            save(R/(k+'-lock.json'),dict(utc=now(),kind='reproduction',files={x:digest(R/x) for x in files}))
    else:raise SystemExit('init or supplements only')
