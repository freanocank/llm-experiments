"""Unplanned diagnostics requested by internal reviewers. Original runs remain intact.
No inference, no new task labels and no use of participant data.
"""
from collections import defaultdict
from statistics import mean
import json, math
from audit import read, ci, HERE, check

def group_ci(rows):
    by_term = defaultdict(list)
    for term,x in rows:
        by_term[term].append(x)
    return ci(by_term)

def analyse(model,items):
    P={(p['id'],p['pack'],p['kind']):p for p in read(model+'_inputs.jsonl') if p['task']=='word'}
    R={(p['id'],p['pack'],p['arm'],p['condition']):p for p in read(model+'_run01/records.jsonl') if p['task']=='word'}
    def record(i,a,k=1,op='clean'):
        return R[i,k,a,op]
    def hit(i,s,a,k=1,op='clean'):
        text=record(i,a,k,op)['output'].strip().casefold()
        return int(text in {v.casefold() for v in items[i][s]})
    def pair(i,a,k=1,op='clean'):
        return hit(i,'G',a,k,op)*hit(i[:-1]+'O','O',a,k,op)
    def gap(i,k=1,op='clean'):
        return record(i,'B',k,op)['margin']-record(i,'A',k,op)['margin']
    # Alternative scoring rule for source-language spellings. No changes to
    # the frozen lists or denominators. Work on the pooled A/B word task.
    letters=[]
    for i,c in items.items():
        for k in (1,2):
            for a in 'AB':
                answer=record(i,a,k)['output'].strip()
                if answer.isascii() and answer.isalpha():
                    letters.append(dict(item=i,pack=k,arm=a,answer=answer,
                                        previous=record(i,'A',k)['output'],specialist=hit(i,'G',a,k)))
    def alt(i,s,a,k):
        ans=record(i,a,k)['output'].strip()
        return 0 if ans.isascii() and ans.isalpha() else hit(i,s,a,k)
    totals={}
    for a in 'AB':
        totals[a]=dict(G=0,O=0,pairs=0)
    differences=[]
    changes=[]
    for i,c in items.items():
        if c['sense']!='G':
            continue
        j=i[:-1]+'O'
        for k in (1,2):
            diffs={}
            paired={}
            for a in 'AB':
                sg,so=alt(i,'G',a,k),alt(j,'G',a,k)
                diffs[a]=sg-so
                paired[a]=sg*alt(j,'O',a,k)
                totals[a]['G']+=sg
                totals[a]['O']+=so
                totals[a]['pairs']+=paired[a]
            differences.append((c['term'],diffs['B']-diffs['A']))
            changes.append((c['term'],paired['B']-paired['A']))
    check(len(differences)==len(changes)==120,'word task denominator')
    alt_scores=dict(outputs=letters,counts=totals,D=group_ci(differences),paired_change=group_ci(changes))
    overlaps=set()
    scores=[]
    successes=set()
    eligible=set()
    for i,c in items.items():
        for k in (1,2):
            a,b=[P[i,k,t] for t in 'AB']
            def tokens(p):
                x,y=p['demos']
                return p['ids'][x:y]
            if c['sense']=='G':
                if not pair(i,'A',k):
                    eligible.add((i[:-1],k))
                    if pair(i,'B',k):
                        successes.add((i[:-1],k))
                if a['distinct']:
                    scores.append((c['term'],gap(i,k)-gap(i[:-1]+'O',k)))
            if not a['distinct']:
                continue
            for sense,ids in zip('GO',a['candidates']):
                left,right=tokens(a).count(ids[0]),tokens(b).count(ids[0])
                if left!=right:
                    overlaps.add((c['term'],k,sense,ids[0],left,right))
    excluded={z[0] for z in overlaps}
    kept=[(t,v) for t,v in scores if t not in excluded]
    probes=[i for i,c in items.items() if c['probe'] and c['sense']=='G']
    check(len(scores)==116 and len(probes)==20,'denominators')
    distances={}
    for sense in ['GO','G','O']:
        traces=[record(i,'A',op='reference')['trace'] for i,c in items.items() if c['probe'] and c['sense'] in sense]
        cue=[z for r in traces for z in r['dist']]
        control=[z for r in traces for z in r['ctrl_dist']]
        distances[sense]=dict(n=len(cue),cue=mean(cue),control=mean(control))
    def cue_minus_ctrl(i):
        return (gap(i,op='control')-gap(i,op='cue'))/2
    def attenuation(i):
        return gap(i,op='reference')-gap(i,op='mask')
    def leave_one_out(foo):
        rows=[(items[i]['term'],foo(i)-foo(i[:-1]+'O')) for i in probes]
        term_names=sorted(set(t for t,_ in rows))
        omitted={t:group_ci([(x,v) for x,v in rows if x!=t]) for t in term_names}
        return dict(full=group_ci(rows),omitted=omitted,
                    contributions={t:mean(v for x,v in rows if x==t) for t in term_names})
    masking={}
    for op in ['reference','mask']:
        arms={}
        for a in 'AB':
            arms[a]=dict(G=sum(hit(i,'G',a,op=op) for i in probes),
                         O=sum(hit(i[:-1]+'O','G',a,op=op) for i in probes),
                         pairs=sum(pair(i,a,op=op) for i in probes))
        masking[op]=arms
    def diff(i,op):
        return pair(i,'B',op=op)-pair(i,'A',op=op)
    mask_change=group_ci([(items[i]['term'],diff(i,'reference')-diff(i,'mask')) for i in probes])
    check(len(kept)%4==0,'balanced exclusions')
    return dict(latin_letter_check=alt_scores,prefix_changes=sorted(overlaps),remaining_terms=len(kept)//4,
                remaining_margin_interaction=group_ci(kept),distances=distances,
                cue_control=leave_one_out(cue_minus_ctrl),mask=leave_one_out(attenuation),
                mask_counts=masking,mask_pair_attenuation=mask_change),eligible,successes

def run():
    items={c['id']:c for c in read('sentences.jsonl')}
    data={}
    E,G={},{}
    read_estimates=json.loads((HERE.parent/'estimates.json').read_text())
    for m in ('qwen','yi'):
        out,E[m],G[m]=analyse(m,items)
        data[m]=out
        ck=read_estimates[m]['mechanism']['G_minus_O']
        for actual,expected in [('cue_control','cue_vs_control'),('mask','attenuation')]:
            check(all(math.isclose(v,z) for v,z in zip(out[actual]['full'],ck[expected])),'reference mismatch')
    joint=E['qwen']&E['yi']
    shared=G['qwen']&G['yi']
    data['common_baseline']=dict(eligible=len(joint),pairs=len({p for p,k in joint}),
                                 nouns=len({items[p+'G']['term'] for p,k in joint}),
                                 union=len((G['qwen']|G['yi'])&joint),
                                 overlap=sorted((items[p+'G']['term'],int(p[-1]),k) for p,k in shared))
    return data
if __name__=='__main__':
    r=run()
    (HERE/'referee_checks.json').write_text(json.dumps(r,indent=2)+'\n')
    for m in ('qwen','yi'):
        d=r[m]
        print(m,d['prefix_changes'],d['remaining_terms'],d['remaining_margin_interaction'],d['distances'])
        print(d['mask_counts'],d['mask_pair_attenuation'])
        for k in ('cue_control','mask'):
            x=d[k]
            print(k,'range',min(p[0] for p in x['omitted'].values()),max(p[0] for p in x['omitted'].values()),'without level',x['omitted']['level'])
    print(r['common_baseline'])
