"""Offline replay. Use --tokenizers only with the two local tokenizer snapshots."""
from pathlib import Path
import argparse, csv, hashlib, json, os, subprocess, sys

B = Path(__file__).resolve().parent
def saved(name):
    return json.loads((B/name).read_bytes())
def run(task,*args,expect=None):
    raw=subprocess.check_output([sys.executable,'-B',task,*args],cwd=B)
    if expect:
        assert json.loads(raw)==saved(expect),f'{task} and {expect} differ'
    print('PASS',task,*args,flush=True)
    return raw

def check_hashes():
    if not (B/'SHA256SUMS').exists():return
    rows=(B/'SHA256SUMS').read_text().splitlines()
    for s in rows:
        d,name=s.split('  ',1)
        p=(B/name).resolve()
        assert p.is_relative_to(B) and not p.is_symlink()
        assert hashlib.sha256(p.read_bytes()).hexdigest()==d,name
    print('PASS',len(rows),'file hashes',flush=True)

def cases():
    saved_cases=saved('token_cases.json')
    with (B/'outcomes.csv').open(encoding='utf8',newline='') as f:
        d={(r['model'],r['id']):r for r in csv.DictReader(f)}
    assert len(d)==654
    assert len({i for m,i in d if m=='qwen'}&{i for m,i in d if m=='yi'})==289
    for m in ('qwen','yi'):
        seen={}
        for line in (B/(m+'_test_run01')/'records.jsonl').read_text().splitlines():
            r=json.loads(line)
            if (m,r['id']) not in d or r['arm'][0]!='G':continue
            s=d[m,r['id']]
            if r['tokens'][0]!=int(s['first']) or r['output']!=s['original']:
                seen[r['id'],r['arm']]=r
        states=saved_cases[m]['cases']
        assert len(seen)==len(states)
        for c in states:
            r=seen.pop((c['id'],c['arm']))
            assert r['tokens'][:-1]==c['new_ids'] and r['output']==c['new']
            assert c['initial_id']==int(d[m,c['id']]['first'])
        assert not seen
        yes=[c for c in states if c['first_changed'] and c['clear'] and c['second']==c['new_ids'][0]]
        assert len(yes)==saved('estimates.json')[m]['gaming']['dest']['second']
        assert sum(len(c['new_ids'])>1 for c in yes)==saved_cases[m]['counts']['second_multitoken']
    print('PASS case joins and token counts',flush=True)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--tokenizers',action='store_true')
    opts=ap.parse_args()
    if not __debug__:raise RuntimeError('Use assertions. Do not pass -O.')
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',
                      TOKENIZERS_PARALLELISM='false',PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1')
    check_hashes()
    run('inventory.py')
    run('audit.py',expect='structural_audit.json')
    ref=json.loads(run('independent.py'))
    run('test_analysis.py')
    run('analyze.py')
    run('influence.py')
    run('exact_destination.py',expect='exact.json')
    run('exact_sensitivity.py',expect='exact_sensitivity.json')
    run('paper/evidence.py','--check')
    cases()
    if opts.tokenizers:
        run('audit.py','--tokenizers',expect='tokenizer_audit.json')
        run('token_cases.py')
    assert json.loads(run('portable_check.py'))['status']=='PASS'
    run('paper/numerical_note.py','--check')
    full=saved('full_forward/summary.json')
    for model,z in ref.items():
        r=full[model]['fixed']['original']
        for k in ('n','affected','terms','budget','switches','b2den','b2second','b2third','consensus_wins'):
            assert z[k]==r[k],(model,k)
        assert z['captured']==r['margin']['captured']
        print(model,z['n'],'eligible,',z['captured'],'of',z['affected'],'affected sentences selected')
    print('PASS archived primary estimates, numerical sensitivity and manuscript data')
if __name__=='__main__':main()
