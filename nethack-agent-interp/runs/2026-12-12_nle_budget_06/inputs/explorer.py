"""Render a self-contained, read-only companion from frozen model and game calls."""
from continuation import *
def build():
    data=[]
    traces=lines(F)
    routes={(r['id'],r['branch']+'_'+r['level']):r for r in traces}
    dirs=list(D)
    assert len(routes)==len(traces)==256
    for j,(t,r) in enumerate(zip(fixtures(),lines(RAW),strict=True)):
        verify_one(t,r)
        d=dict(id=t['id'],d=t['distance'],a=dirs.index(t['axis']),map=''.join(visible(t,t['initial'])),
               cost=[len(t['reference'][a]['path']) for a in dirs],s={},route={})
        for level,branch,action in pairs(t,r):
            k=branch+'_'+level
            idx=dirs.index(action)
            v=r['answers'][name(level,branch)]['logits']
            d['s'][k]=[idx,[v[a] for a in dirs]]
            if j<32:
                ep=routes[t['id'],k]
                assert ep['actions'][0]==action
                d['route'][k]=[[dirs.index(a) for a in ep['actions']],ep['end']]
        data.append(d)
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':'))
    assert '<' not in raw and len(data)==96
    fragment=(I/'inspect.html').read_text().replace('__ROWS__',raw)
    assert len(fragment.encode())<1000000 and '__ROWS__' not in fragment
    return (I/'offline.html').read_text().replace('__INSPECT__',fragment),fragment
def browsercheck(dest):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b=p.chromium.launch()
        for width in [320,390,740,1080]:
            page=b.new_page(viewport=dict(width=width,height=940),offline=True,color_scheme='dark' if width==390 else 'light')
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(dest.as_uri())
            assert page.locator('[data-field=case] option').count()==96
            for idx in (0,1,31,32,95):
                page.select_option('[data-field=case]',f'b{idx:02d}')
                for a in BRANCHES:
                    page.select_option('[data-field=arm]',a)
                    for level in ['tight','slack']:
                        page.locator('[data-level='+level+']').click()
                        assert page.evaluate("""() => {
                           const el=document.getElementById('nh-budget-six')
                           return document.documentElement.scrollWidth<=innerWidth && el.querySelectorAll('.chosen').length===1 &&
                                  el.querySelectorAll('.pick').length===1 && el.querySelectorAll('.nhField span').length===81
                        }""")
                        assert ('实走' in page.locator('[data-role=outcome]').inner_text())==(idx<32)
            assert not errors,errors
            if os.getenv('PROOF_DIR'):
                page.select_option('[data-field=case]','b01')
                page.select_option('[data-field=arm]','numeric')
                page.screenshot(path=os.path.join(os.environ['PROOF_DIR'],str(width)+'.png'),full_page=True)
            page.close()
        b.close()
    print('PASS 160 offline interactions at 4 widths')
if __name__=='__main__':
    assert __debug__
    mode=sys.argv[1]
    assert mode in ('create','verify','full','fragment')
    page,part=build();dest=O/'review.html'
    if mode=='create':
        with dest.open('x') as f:f.write(page)
    assert page==dest.read_text()
    if mode=='fragment':
        with Path(sys.argv[2]).open('x') as f:f.write(part)
    if mode=='full':browsercheck(dest)
    print('PASS explorer',len(page.encode()))
