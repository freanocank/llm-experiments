"""Build the figure and tables directly from the rechecked study estimates."""
from pathlib import Path
import json
import sys
here=Path(__file__).resolve().parent
D=json.loads((here.parent/'estimates.json').read_text())
q,y=D.values()
files={}
def ratio(n,d):return f'{100*n/d:.1f}'
def row(*v):return ' & '.join(map(str,v))+r' \\'
def frac(n,d):return str(n)+'/'+str(d)
def table(name,lines):files[name+'.tex']='\n'.join(lines)+'\n'
def generate():
    rows=[]
    for name,k in [('Four-prompt mean gap','margin'),('B2 gap alone','single'),('Mean of B1 and B2 gaps','recent'),
                   ('Mean entropy','entropy'),(r'One minus mean top probability','uncertainty'),('Mean gap decrease from A to B','change')]:
        cells=[]
        for z in (q,y):
            r=z['gaming'][k]
            cells.extend([f"{r['captured']:.2f}".rstrip('0').rstrip('.'),f"{100*r['recall']:.1f}",f"{r['auc']:.3f}"])
        rows.append(row(name,*cells))
    table('scores',rows)
    rows=[]
    for label,k in zip([r'$[0,0.5)$',r'$[0.5,1)$',r'$[1,2)$',r'$[2,4)$',r'$[4,\infty)$'],['0','0.5','1','2','4']):
        cells=[]
        for color,z in zip(['teal','ink'],(q,y)):
            n,d=z['bins'][k]
            width=round(57*n/d,3)
            cells.extend([frac(n,d),r'\barplot{'+color+'}{'+str(width)+'}{'+ratio(n,d)+'}'])
        rows.append(row(label,*cells))
    table('rates',rows)
    rows=[]
    for label,k in [('All gaming sets','gaming'),('All everyday sets','everyday'),('Exclude test ties','G_untied'),
                    ('New gap $>0.25$','G_strong'),('String changes','G_string')]:
        cells=[]
        for z in (q,y):
            r=z[k]
            cells.extend([r['n'],r['affected'],r['switches'],f"{r['margin']['recall']*100:.1f}"])
        rows.append(row(label,*cells))
    table('robust',rows)
    rows=[]
    for group in ('arms','sets'):
        for k in q[group]:
            cells=[]
            for z in (q,y):
                r=z[group][k]
                cells.extend([frac(r['affected'],r['n']),r['terms'],r['switches'],f"{r['margin']['recall']*100:.1f}"])
            rows.append(row({'games':'Games','tech':'Technical','general':'General'}.get(k,k),*cells))
        if group=='arms':rows.append(r'\midrule')
    table('strata',rows)
    for f,s in files.items():
        if '--check' in sys.argv:assert (here/f).read_text()==s
        else:(here/f).write_text(s)
if __name__=='__main__':generate()
