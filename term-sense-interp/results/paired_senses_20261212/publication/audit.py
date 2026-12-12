"""Audit the locked records and compute descriptive extensions. Does not load model weights.
Run with NumPy and Python 3.12. No reviewer data are read.
"""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
import json, hashlib
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
def load(file):
    return json.loads((BASE / file).read_text(encoding='utf-8'))
def read(file):
    with (BASE / file).open(encoding='utf-8') as f:
        return list(map(json.loads, f))
def digest(file):
    return hashlib.sha256((BASE / file).read_bytes()).hexdigest()
def ci(table):
    clusters = np.asarray([mean(v) for v in table.values()])
    sample = np.random.default_rng(20261212).integers(0, len(clusters), (10000, len(clusters)))
    return list(map(float, [clusters.mean(), *np.percentile(clusters[sample].mean(1), [2.5, 97.5])]))
def check(test, what):
    if not test:
        raise ValueError(what)
def compare(model, items, hashes, lock):
    root = model + '_run01/'
    finish, setup = load(root+'finished.json'), load(root+'settings.json')
    files = [root+k for k in ('settings.json','finished.json','checks.json','records.jsonl')]
    hashes.update({f:digest(f) for f in files})
    check(hashes[root+'records.jsonl']==finish['sha256'], 'modified run')
    check(setup['freeze']==hashes['freeze.json'] and lock['locked_utc']<setup['start']<finish['end'], 'lock and timing')
    raw = read(root+'records.jsonl')
    data = {(r['task'], r['id'], r['pack'], r['arm'], r['condition']):r for r in raw}
    check(len(data)==len(raw)==1120==finish['records'], 'unexpected or duplicate rows')
    prompts = {(p['task'],p['id'],p['pack'],p['kind']):p for p in read(model+'_inputs.jsonl')}
    check(len(prompts)==640 and set(prompts)=={k[:4] for k in data if k[-1]=='clean'}, 'prompt coverage')
    for k, p in prompts.items():
        check(data[k+('clean',)]['stop']=='newline', 'truncated')
        if k[3]=='A':
            q = prompts[k[:3]+('B',)]
            pos = p['sentence'][0]
            check(pos==q['sentence'][0] and p['ids'][pos:]==q['ids'][pos:] and p['ids'][:pos]!=q['ids'][:pos], 'prompt alignment')
    def record(i, pack, arm, kind='clean'):
        return data['word',i,pack,arm,kind]
    def classify(i, r):
        out = r['output'].strip().casefold()
        return next((s for s in 'GO' if out in [v.casefold() for v in items[i][s]]), '?')
    gains, losses, eligible = set(), set(), set()
    transition = {s: Counter() for s in ('G','O','both','specialist_G','specialist_O','ordinary_O')}
    terms = defaultdict(lambda:defaultdict(list))
    tie = Counter()
    probe = Counter()
    for i, c in items.items():
        if c['sense']!='G':
            continue
        pair = i[:-1]
        t = c['term']
        for pack in (1,2):
            def store(key,x):
                terms[key][t].append(x)
            def r(s, a, k='clean'):
                return record(pair+s,pack,a,k)
            def code(s, a):
                return classify(pair+s,r(s,a))
            def both(a):
                return int(code('G',a)=='G' and code('O',a)=='O')
            a,b = both('A'),both('B')
            if not a:
                eligible.add((pair, pack))
            transition['both'][str(a)+str(b)] += 1
            if a!=b:
                (gains if b else losses).add((pair, pack))
            store('pair_change', b-a)
            d = 0
            for s in 'GO':
                codes = [code(s,h) for h in 'AB']
                transition[s]['>'.join(codes)] += 1
                for target,label in [('G','specialist'),('O','ordinary')]:
                    if target=='O' and s=='G':
                        continue
                    transition[label+'_'+s][''.join(str(int(z==target)) for z in codes)] += 1
                d += (1 if s=='G' else -1)*((codes[1]=='G')-(codes[0]=='G'))
            store('D', d)
            if prompts['word',i,pack,'A']['distinct']:
                def m(s,h,k='clean'):
                    row = r(s,h,k)
                    check(row['margin']==row['logits'][0]-row['logits'][1], 'candidate margin')
                    return row['margin']
                def gap(s,k='clean'):
                    return m(s,'B',k)-m(s,'A',k)
                store('margin_D',gap('G')-gap('O'))
                # Diagnostic only. Assign the average of both observed shifts to each context.
                common = (gap('G')+gap('O'))/2
                for label, func in [('A',lambda s:m(s,'A')), ('B',lambda s:m(s,'B')),
                                    ('equal_shift',lambda s:m(s,'A')+common)]:
                    for s in 'GO':
                        z = func(s)
                        tie[label]+=int(z==0)
                        probe[label+s]+=int(z>0)
                if pack==1 and c['probe']:
                    for k in ('reference','mask'):
                        store('selectivity_'+k, gap('G',k)-gap('O',k))
                    store('attenuation', gap('G','reference')-gap('O','reference')-gap('G','mask')+gap('O','mask'))
    out = {key:ci(v) for key,v in terms.items()}
    prior = load('estimates.json')[model]
    for test in ('D','pair_change','margin_D'):
        check(np.allclose(out[test], prior['comparisons']['pooled']['statistics'][test]), 'bootstrap '+test)
    for k,v in [('selectivity_reference','reference'),('selectivity_mask','masked'),('attenuation','attenuation')]:
        check(np.allclose(out[k], prior['mechanism']['G_minus_O'][v]), 'mask '+v)
    check(len(terms['D'])==30 and len(terms['margin_D'])==29 and len(terms['attenuation'])==10, 'term counts')
    def recur(z):
        times=Counter(pair for pair,_ in z)
        return dict(events=len(z),pairs=len(times),both_packs=sum(n==2 for n in times.values()))
    common_base = {p for p,k in eligible if (p,3-k) in eligible}
    matched_gains = {(p,k) for p,k in gains if p in common_base}
    return dict(transition=transition, gains=recur(gains), losses=recur(losses), boot=out,
                eligible_both_packs=len(common_base), gains_in_eligible=recur(matched_gains),
                positive_margins=probe,zero_margins=tie),gains,losses,eligible
def run():
    lock=load('freeze.json')
    files={k:digest(k) for k in lock['files']}
    check(files==lock['files'],'changed file in freeze.json')
    files['freeze.json']=digest('freeze.json')
    items={r['id']:r for r in read('sentences.jsonl')}
    check(len(items)==120, 'item count')
    report={}
    sets=[]
    for name in ('qwen','yi'):
        report[name],g,l,e=compare(name,items,files,lock)
        sets.append((g,l,e))
    eligible = sets[0][2]&sets[1][2]
    report['same_pair_same_pack'] = dict(gains=len(sets[0][0]&sets[1][0]), losses=len(sets[0][1]&sets[1][1]),
          eligible_both_models=len(eligible), qwen_in_eligible=len(sets[0][0]&eligible), yi_in_eligible=len(sets[1][0]&eligible))
    for extra in ('analyze.py','sensitivity.py','validate.py','crosscheck.py','estimates.json',
                  'word_contrasts.csv','interventions.csv','sensitivity.json','publication/audit.py',
                  'publication/verify.py','publication/referee_checks.py',
                  'publication/referee_checks.json','qwen_run01.log','yi_run01.log'):
        files[extra]=digest(extra)
    runs={m:dict(settings=load(m+'_run01/settings.json'),finished=load(m+'_run01/finished.json'),
                 equivalent_command=f'python -B infer.py {m} {m}_run01',
                 replay_note='Use a new output path. The original destination is immutable.')
          for m in ('qwen','yi')}
    manifest=dict(scope='Local provenance, not a public preregistration. Review mappings excluded.',
                  runs=runs, analysis_numpy=np.__version__,
                  locked_utc=lock['locked_utc'],inputs_locked=len(lock['files']), rows=2240,
                  additional_checks=['gross transitions','pair recurrence by pack','common-shift threshold diagnostic',
                                     'candidate prefix overlap','single-noun deletions for probes',
                                     'mask match counts','cue and control distances','Latin-letter responses'],
                  sha256=files)
    for path,body in [(BASE/'run-manifest.json',manifest),(HERE/'diagnostics.json',report)]:
        path.write_text(json.dumps(body,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    return report
if __name__=='__main__':
    print(json.dumps(run(),ensure_ascii=False))
