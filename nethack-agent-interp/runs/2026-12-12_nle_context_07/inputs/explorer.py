"""Rebuild the read-only local companion with each input taken from a dsh receipt."""
from context import I,O,lines,fixtures,DATA,D,sys,json,validate,renderer
dest=O/'review.html'
def build(tokenize=False):
    directions=list(D)
    ts=fixtures()
    result={t['id']:dict(id=t['id'],seed=t['seed'],axis=directions.index(t['axis']),d=t['distance'],
      cost=[len(t['reference'][d]['path']) for d in D],data=[],arms={}) for t in ts}
    render=renderer() if tokenize else None
    def add(r,name,a,b):
        s=result[r['id']]
        def record(z):
            q=z['messages'][1]['content']
            validate(q,z)
            if render:assert render(q)==(z['rendered'],z['input_ids'])
            obj=dict(a=directions.index(z['action']),q=q,v=[z['logits'][d] for d in D],n=len(z['input_ids']))
            if obj not in s['data']:s['data'].append(obj)
            return s['data'].index(obj)
        assert name not in s['arms']
        s['arms'][name]=[record(a),record(b)]
    base={}
    for r in lines(DATA):
        add(r,r['style']+r['mask'],r['base'],r['edit'])
        if r['style']=='fixed' and r['mask']=='111':base[r['id']]=r['base']
    for r in lines(O/'meaning_calls.jsonl'):
        for mode in ('same','reverse'):add(r,mode+'111',base[r['id']],r[mode])
    second={}
    for r in lines(O/'placement_calls.jsonl'):
        if r['condition']=='early_yx' and r['mask']=='111':second[r['id']]=r['base']
        add(r,r['condition']+r['mask'],r['base'],r['edit'])
    for r in lines(O/'order_calls.jsonl'):
        if 'base' in r:
            add(r,'early_yx111',r['base'],r['edit'])
            second[r['id']]=r['base']
        add(r,'same_yx111',second[r['id']],r['same'])
    assert all(len(s['arms'])==(25 if j<12 else 12) for j,s in enumerate(result.values()))
    parts={}
    for s in result.values():
        for z in s['data']:
            text=z.pop('q')
            z['ix']=[parts.setdefault(q,len(parts)) for q in text.split(chr(10))]
    string=json.dumps(dict(rows=list(result.values()),parts=list(parts)),separators=(',',':'),ensure_ascii=False)
    assert '<' not in string
    part=(I/'inspect.html').read_text().replace('__ROWS__',string)
    page=(I/'offline.html').read_text().replace('__INSPECT__',part)
    assert len(page.encode())<1000000,len(page.encode())
    return page
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as api:
        b=api.chromium.launch()
        for w in (320,390,740,1120):
            page=b.new_page(viewport=dict(width=w,height=980),offline=True,color_scheme='dark' if w==390 else 'light')
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(dest.as_uri())
            n=page.evaluate("""()=>{
              const f=k=>document.querySelector('[data-id="'+k+'"]')
              const set=(k,v)=>{f(k).value=v;f(k).dispatchEvent(new Event("change"))}
              let count=0
              for(const s of f("case").options){
                set("case",s.value)
                for(const k of f("mode").options){
                  if(k.disabled)continue
                  set("mode",k.value)
                  for(const opt of f("mask").options){
                    if(opt.disabled)continue
                    set("mask",opt.value)
                    if(f("body").rows.length!==4||f("body").querySelectorAll("mark").length!==2||f("before").textContent===f("after").textContent||f("gap").textContent.includes("NaN"))throw Error("selection")
                    count++
                  }
                }
              }
              return count
            }""")
            assert n==732 and not errors,(w,n,errors)
            page.locator('summary').click()
            for idx,mode in [('c02','omit'),('c00','late_yx'),('c14','fixed'),('c47','same')]:
                page.select_option('[data-id=case]',idx)
                page.select_option('[data-id=mode]',mode)
                assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth'),(idx,w)
            assert not errors,errors
            page.close()
            print('offline Chromium',w,n,'states')
        b.close()
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('create','verify','tokens','full')
    mode=sys.argv[1];doc=build(mode=='tokens')
    if mode=='create':
        with dest.open('x') as f:f.write(doc)
    assert dest.read_text()==doc
    if mode=='full':browser()
    print('PASS review',mode,len(doc.encode()))
