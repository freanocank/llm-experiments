"""Self-contained local Chinese case reader. Embed only recorded items and token labels."""
import csv,json,re
from design import B,read,obj,tokenizers,MODELS,verify
from forecast import EARLY,gap
from analyze import G,E

def data():
    verify('design_lock.json','prediction_lock.json')
    with (B/'outcomes.csv').open() as f:
        rows=list(csv.DictReader(f))
    data={}
    for m,tok in tokenizers().items():
        def piece(t):
            p=tok.convert_ids_to_tokens(t)
            return p if re.fullmatch(r'<0x\w\w>',p) else tok.decode([t]).replace('\n','↵').replace(' ','␠')
        raw={(r['id'],r['arm']):r for stage in ('early','test') for r in read(B/f'{m}_{stage}_run01/records.jsonl')}
        ids=obj(B/(m+'_inputs.json'))
        items=[]
        for r in rows:
            if r['model']!=m:continue
            i=r['id']
            d=dict(i=i,t=r['term'],s=r['source'],f=int(r['first']),mean=-float(r['margin']),
                   flag=float(r['inspection_weight']),g=r['G']=='True',stable=r['consensus']=='True',clear=r['clear']=='True',
                   group=r['family'],o=r['original'],a={})
            for key in EARLY+G+E:
                z=raw[i,key]
                q=ids[key]['items'][i]
                d['a'][key]=dict(o=z['output'],ids=z['tokens'][:-1],gap=gap(z),
                                 ranks=[[t,piece(t),l] for t,l in zip(z['top'],z['logits'])][:4],
                                 at=q['target'],pos=q['last'])
            items.append(d)
        stats=obj(B/'estimates.json')[m]['gaming']
        assert sum(i['flag'] for i in items)==stats['margin']['budget']
        assert sum(i['flag'] for i in items if i['g'])==stats['margin']['captured']
        assert len(items)==stats['n'] and sum(i['g'] for i in items)==stats['affected']
        data[m]=sorted(items,key=lambda x:(x['mean'],x['i']))
    return data
if __name__=='__main__':
    html=(B/'viewer.html.in').read_text()
    (B/'逐句复核.html').write_text(html.replace('@@DATA@@',json.dumps(data(),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')))
