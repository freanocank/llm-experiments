"""Local serial experiment supervisor. No remote service, spending or downloads."""
from pathlib import Path
import subprocess,sys,json,os,time,fcntl,datetime,hashlib,re
ROOT=Path(__file__).resolve().parents[3]; BASE=ROOT/'results/completion'; PY=ROOT/'.venv/bin/python'
LOCK=(BASE/'supervisor.lock').open('a'); fcntl.flock(LOCK,fcntl.LOCK_EX|fcntl.LOCK_NB)
def now(): return datetime.datetime.now().astimezone().isoformat()
def save(data):
    tmp=BASE/'status.tmp'; tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)); tmp.replace(BASE/'status.json')
def rows(path):
    if not path.exists(): return []
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
def inspect_job(j):
    p=ROOT/j['output']; manifest=p.with_suffix('.run.json')
    rs=rows(p)
    if j.get('batches') and not rs:
        rs=[r for b in (ROOT/j['batches']).glob('batch_*.jsonl') for r in rows(b)]
    fields=j.get('key_fields',['term','condition']); keys=[tuple(r[k] for k in fields) for r in rs]
    j['actual_keys']=len(set(keys)); j['duplicate_keys']=len(keys)-len(set(keys))
    if manifest.exists():
        m=json.loads(manifest.read_text()); expected={tuple(k) for k in m['identity']['expected_keys']}
        j['expected_keys']=len(expected); j['signature']=m['signature']
        return m['status']=='complete' and set(keys)==expected and not j['duplicate_keys']
    return False
def add(name,cmd,out,n,**kw):
    return dict(name=name,command=[str(PY),'-u',*cmd],output=out,expected_keys=n,state='pending',log=f'results/completion/logs/{name}.log',**kw)
allset='results/completion/frozen/all1717.jsonl'; regular='results/completion/frozen/regular1568.jsonl'
fg=add('14bi-missing1353-v1',[], 'results/analysis/freegen_completion-14bi-missing1353-v1.jsonl',1353)
fg.update(state='running',pid=int(sys.argv[1]),external_process=True)
jobs=[fg]
def inst(size,n,dataset):
    tag=f'completion-{size}i-fields-v1'; script='02_extract_instruct_big.py' if size=='14b' else '02_extract_instruct.py'
    model={'05b':'0.5B','15b':'1.5B','7b':'7B','14b':'14B'}[size]
    jobs.append(add(tag,['scripts/'+script,'--model',f'models/Qwen2.5-{model}-Instruct','--tag',tag,'--dataset',dataset,'--dtype','bfloat16','--strict-term-span'],f'results/baseline/{tag}.jsonl',n))
def score(size,n,dataset):
    model={'05b':'0.5B','15b':'1.5B','7b':'7B','14b':'14B'}[size]; tag=f'score-{size}-v1'
    jobs.append(add(tag,['results/completion/code/score_candidates.py','--model',f'models/Qwen2.5-{model}','--tag',tag,'--dataset',dataset,'--dtype','bfloat16'],f'results/completion/{tag}.jsonl',n,requires_score_check=True))
def big(size):
    tag=f'completion-{size}-lens-v1'; model={'7b':'7B','14b':'14B'}[size]
    jobs.append(add(tag,['scripts/02_extract_big.py','--model',f'models/Qwen2.5-{model}','--tag',tag,'--dataset',allset,'--dtype','bfloat16'],f'results/baseline/{tag}.jsonl',1717))
def patch(size):
    tag=f'completion-{size}-patch-v2'; model={'15b':'1.5B','7b':'7B'}[size]
    jobs.append(add(tag,['scripts/04_patch_hf.py','--model',f'models/Qwen2.5-{model}','--tag',tag,'--dataset',allset,'--dtype','bfloat16','--layers','0,4,8,12,16,20,24,27'],f'results/patching/{tag}.jsonl',8800,batches=f'results/patching/batches_{tag}',key_fields=['term','layer','mode']))
inst('14b',1717,allset)
jobs.append(add('score-smoke-reference',['scripts/16_wordlevel.py','--model','models/Qwen2.5-0.5B','--tag','completion-score-smoke-reference','--dataset',regular,'--dtype','float32','--limit','2','--out-dir','results/completion'], 'results/completion/wordlevel_completion-score-smoke-reference.jsonl',2))
jobs.append(add('score-smoke-candidate',['results/completion/code/score_candidates.py','--model','models/Qwen2.5-0.5B','--tag','score-smoke-candidate','--dataset',regular,'--dtype','float32','--limit','2'],'results/completion/score-smoke-candidate.jsonl',2))
score('05b',1568,regular); inst('05b',1568,regular)
score('15b',1717,allset); inst('15b',1717,allset); patch('15b')
score('7b',1717,allset); big('7b'); inst('7b',1717,allset); patch('7b')
score('14b',1568,regular); big('14b')
state={'state':'running','supervisor_pid':os.getpid(),'started_at':now(),'jobs':jobs,'model_serial':True,'no_dsh':True,'source_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [*sorted((ROOT/'scripts').glob('*.py')),*sorted((BASE/'code').glob('*.py'))]}}
(BASE/'plan.json').write_text(json.dumps(jobs,ensure_ascii=False,indent=2))
def report():
    with (BASE/'logs/report.log').open('a') as log:
        subprocess.run([str(PY),str(BASE/'code/report.py')],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
def stamp(j):
    state.update(current_step=j['name'],pid=j.get('pid'),log=j['log'],actual_keys=j.get('actual_keys',0),expected_keys=j.get('expected_keys'),last_check=now())
    save(state)
def verify_score():
    a=rows(BASE/'wordlevel_completion-score-smoke-reference.jsonl'); b=rows(BASE/'score-smoke-candidate.jsonl')
    if len(a)!=2 or len(b)!=2: return False
    errors=[abs(x[f]-y[f]) for x,y in zip(a,b) for f in ('word_logp_everyday','word_logp_gaming','word_logp_norm_everyday','word_logp_norm_gaming')]
    ok=all((x['term'],x['condition'])==(y['term'],y['condition']) for x,y in zip(a,b)) and max(errors)<0.001
    (BASE/'evidence/candidate_score_equivalence.json').write_text(json.dumps({'passed':ok,'max_abs_error':max(errors),'fields':4,'rows':2,'reference':'16_wordlevel.py float32 full-logit batch','candidate':'serial selected-logit float32'},indent=2))
    return ok
for j in jobs:
    if inspect_job(j): j['state']='complete'; stamp(j); continue
    if j.get('requires_score_check') and not verify_score():
        j.update(state='blocked_validation',reason='Selected-logit equivalence check failed'); stamp(j); continue
    if j.get('external_process'):
        while True:
            try: os.kill(j['pid'],0)
            except ProcessLookupError: break
            inspect_job(j); stamp(j); time.sleep(15)
        j['state']='complete' if inspect_job(j) else 'failed'; j['finished_at']=now(); stamp(j); report(); continue
    # Detect uncoordinated model inference. Existing download-only task is ignored.
    while True:
        listing=subprocess.check_output(['ps','-axo','pid,command'],text=True)
        conflicts=[line.strip() for line in listing.splitlines() if re.search(r'python[^\n]*scripts/(?:02_extract|04_patch|16_wordlevel|20_item|21_freegen)',line) and 'ps -axo' not in line]
        if not conflicts: break
        j.update(state='waiting_other_inference',conflicts=conflicts); stamp(j); time.sleep(15)
    # Prevent silent code drift before running a queued unit.
    drift=[p for p,h in state['source_sha256'].items() if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
    if drift:
        j.update(state='blocked_code_drift',reason=str(drift)); stamp(j); continue
    j.update(state='running',started_at=now())
    with (ROOT/j['log']).open('a') as log:
        log.write('\nCOMMAND '+json.dumps(j['command'])+'\n'); log.flush()
        proc=subprocess.Popen(j['command'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,env={**os.environ,'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1'})
        j['pid']=proc.pid
        while proc.poll() is None:
            inspect_job(j); stamp(j); time.sleep(15)
        j['exit_code']=proc.returncode
    j['state']='complete' if proc.returncode==0 and inspect_job(j) else 'failed'
    j['finished_at']=now(); stamp(j); report()
state['state']='complete' if all(j['state']=='complete' for j in jobs) else 'completed_with_failures'
state['finished_at']=now(); state['pid']=None; state['last_check']=now(); save(state); report()
print(state['state'],flush=True)
