"""Post-hoc robustness: preserve the paired denominator while changing tie resolution."""
from collections import Counter
import json,sys
from policy import O,lines,DIR
from analyze import index,tied
def summarize():
    q=index(lines(O/'patch.jsonl'),'id','recipient','kind')
    paths=index(lines(O/'paths.jsonl'),'id','first')
    cases=lines(O/'fixtures.jsonl')[8:]
    assert len(cases)==64 and all(r['split']=='test' for r in cases)
    data={}
    for d in ['all',*DIR]:
        group=[r for r in cases if d in ('all',r['goal_dir'])]
        summary=Counter()
        for r in group:
            i=r['id']
            rec=q[i,'false','patch']
            baseline=q[i,'false','self']
            a=rec['action']
            b=baseline['action']
            assert b==r['wrong_dir']
            best=[k for k in DIR if rec['logits'][k]==max(rec['logits'].values())]
            if len(best)>1:assert b in best
            cf=b if len(best)>1 else a
            outcome=lambda k:paths[i,k]['success']
            summary.update(n=1,tied=int(len(best)>1),positive=int(rec['margin']>baseline['margin']),
                           changed=int(a!=b),correct=int(a==d or a==r['goal_dir']),
                           correct_keep_base=int(cf==r['goal_dir']),before=int(outcome(b)),after=int(outcome(a)),
                           after_keep_base=int(outcome(cf)),within5_from_correct=int(outcome(r['goal_dir'])))
        data[d]=dict(summary)
    refs={r['rendered']:r for r in lines(O/'policy.jsonl') if r['condition']=='none'}
    matches=[x for x in lines(O/'continuations.jsonl') if x['rendered'] in refs]
    assert all(x['logits']==refs[x['rendered']]['logits'] for x in matches)
    return dict(ties='On a tied patch, retain the baseline choice if it is tied for top.',groups=data,
                duplicated_neutral_inputs=len(matches),all_duplicated_logits_equal=True)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    result=summarize()
    file=O/'sensitivity.json'
    if sys.argv[1:]==['--write']:
        with file.open('x') as fp:json.dump(result,fp,indent=2)
    else:assert result==json.loads(file.read_text())
    print(json.dumps(result))
