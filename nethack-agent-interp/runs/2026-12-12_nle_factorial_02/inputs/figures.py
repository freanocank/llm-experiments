"""Two vector figures derived from the recorded actions and scores. All inputs are local."""
import html,json,sys
from stats import read,index,IDS,GOALS,O,D,ARMS
zh=['北','东','南','西']
def esc(t):return html.escape(str(t),quote=True)
teal='#006C62';ink='#173447';amber='#AC510F';gray='#59707F'
def label(x,y,t,size=16,color=ink,anchor='start',weight=400,font='system-ui, PingFang SC, sans-serif'):
    return f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}" font-size="{size}" font-family="{font}">{esc(t)}</text>'
def dot(x,y,r,color):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>'
def line(x,y,x2,y2,color='#C2D1D5',w=1):return f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}"/>'
def figure(name,desc,h,art):
    title=esc(name);detail=esc(desc)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{h}" viewBox="0 0 760 {h}" role="img" aria-label="{detail}"><title>{title}</title><desc>{detail}</desc><rect width="760" height="{h}" fill="#F5F8F8"/>'+''.join(art)+'</svg>\n'
def arrivals():
    path=index(read('executions'),('id','goal','arm'))
    s=[label(20,32,'两步到达数',19,ink,weight=600),label(138,32,'每个方向 48 题',15,gray)]
    s.extend([dot(473,25,6.5,amber),label(488,31,'原始选择',16),dot(607,25,6.5,teal),label(622,31,'外部校正',16)])
    x=lambda v:104+v*11
    for j in range(0,49,8):
        s.extend([line(x(j),56,x(j),241,'#D0DEE0'),label(x(j),266,j,15,gray,'middle')])
    desc=[]
    for n,g in enumerate(D):
        y=78+n*47
        before,after=[sum(path[i,g,k]['success'] for i in IDS) for k in ARMS[:2]]
        lo,hi=sorted([before,after])
        l,r=x(lo),x(hi)
        s.extend([label(22,y+6,zh[n]+'向',17,ink),line(l,y,r,y,'#93AEB4',3),
          dot(x(before),y,7,amber),dot(x(after),y,7,teal),
          label(l-14,y+6,lo,17,ink,'end',600),label(r+14,y+6,hi,17,ink,'start',600),
          label(724,y+6,f'{after-before:+d}',17,teal if after>=before else amber,'end',600)])
        desc.append(f'{zh[n]}向 {before} 到 {after}')
    return figure('按目标方向拆分到达结果','，'.join(desc),285,s)
def example():
    r=next(x for x in read('maps') if x['id']=='t00')
    g=r['grids']['north']
    row=index(read('neutral'))['t00','north']
    b=json.loads((O/'calibration.json').read_text())['1']
    s=[]
    for n,txt in enumerate(g):
        for j,c in enumerate(txt):
            x,y=31+j*23,33+n*23
            if c in '@G':s.append(dot(x,y-6,11,ink if c=='@' else teal))
            s.append(label(x,y,c,16,'#FFFFFF' if c in '@G' else gray,'middle',500,'Menlo, monospace'))
    s.extend([line(249,20,249,220),label(275,37,'开局 t00　/　目标向北两格',18,ink,weight=600)])
    x0=[284,425,592,716]
    for j,k in enumerate(['方向','原始得分','开发集均值','校正后']):
        s.append(label(x0[j],77,k,15,gray,'end' if j else 'start'))
    s.append(line(275,88,725,88))
    for n,d in enumerate(D):
        z=row['logits'][d]
        new=z-b[d]
        top=d==row['action']
        for j,k in enumerate([zh[n],f'{z:.3f}',f'{b[d]:.3f}',f'{new:+.3f}']):
            col=teal if j==3 and d=='north' else amber if j==1 and top else ink
            s.append(label(x0[j],112+n*31,k,17,col,'end' if j else 'start',600 if col!=ink else 400))
    assert row['action']=='south' and max(D,key=lambda d:row['logits'][d]-b[d])=='north'
    return figure('一个实际开局的方向选择','t00 的目标向北，原始选择南，校正后选北。各值保留三位小数。',243,s)
if __name__=='__main__':
    for name,content in [('arrival.svg',arrivals()),('example.svg',example())]:
        if sys.argv[1:]==['--create']:
            with (O/name).open('x') as fp:fp.write(content)
        else:assert not sys.argv[1:] and content==(O/name).read_text()
        print('PASS',name)
