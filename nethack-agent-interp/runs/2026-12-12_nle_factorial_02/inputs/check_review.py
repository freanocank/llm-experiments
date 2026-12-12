"""Browser checks for the portable audit page. Runs offline and uses no model."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from study import text
from stats import O,D,index,read
def main(dest=None):
    raw=index(read('neutral'))
    dual=index(read('binding'),('id','goal','mark'))
    cameras=index(read('camera'))
    compact=index(read('compact'))
    hints=index(read('factorial'),('id','goal','hint'))
    op=dict(north='south',east='west',south='north',west='east')
    with sync_playwright() as p:
        b=p.chromium.launch()
        for w in [320,390,768,1280]:
            page=b.new_page(viewport=dict(width=w,height=940),offline=True)
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto((O/'review.html').as_uri())
            assert page.locator('#grid span').count()==81
            assert page.locator('#sample option').count()==48
            assert page.locator('#dir option').count()==4
            assert page.locator('#prompt').text_content()==raw['t00','north']['messages'][1]['content']
            assert page.locator('#grid').text_content()==''.join(raw['t00','north']['messages'][1]['content'].splitlines()[1:10]).replace(' ','')
            if dest:page.screenshot(path=str(dest/f'overview{w}.png'),full_page=True)
            for m in ['dual','hint','camera','patch','walk']:
                page.locator(f'button[data-m="{m}"]').click()
                for val in page.locator('#option option').evaluate_all('els=>els.map(x=>x.value)'):
                    page.select_option('#option',val)
                    fits=page.evaluate('''()=>[document.body, document.querySelector('.side'), document.querySelector('#numbers')].every(e=>e.scrollWidth<=e.clientWidth+1)''')
                    assert fits,(w,m,val)
                    if m=='camera':
                        expected={'shift':cameras,'compact':compact,'center':raw}[val]['t00','north']
                    elif m=='dual':expected=dual['t00','north' if val=='G' else 'south',val]
                    elif m=='hint' and val!='unknown':expected=hints['t00','north',val]
                    else:expected=raw['t00','north']
                    assert page.locator('#prompt').text_content()==expected['messages'][1]['content'],(m,val)
                if m=='walk':
                    page.locator('#step button').last.click()
                    assert '第二步' in page.locator('#screen').text_content()
                if dest and w==1280:page.screenshot(path=str(dest/f'{m}.png'),full_page=True)
            if w==1280:
                count=page.evaluate('''()=>{
                  let views=0
                  for(const [key,r] of Object.entries(data.trials)){
                    const [id,d]=key.split('-');$('sample').value=id;$('dir').value=d
                    for(const k of Object.keys(opts)){
                      chooseMode(k)
                      for(const o of Object.keys(opts[k])){
                        $('option').value=o;time=0;draw()
                        if($('grid').childElementCount!==81||$('numbers').textContent.includes('undefined'))throw Error(key+k+o)
                        if(k==='walk'){
                          for(const t of [1,2]){
                            time=t;draw()
                            if($('grid').textContent!==r.arms[o].screens[t-1].join(''))throw Error('path mismatch')
                          }
                        }
                        views++
                      }
                    }
                  }
                  return views
                }''')
                assert count==192*(4+5+10+2+3)
                print('PASS interactive data views',count)
            assert not errors,errors
            print('PASS browser width',w)
            page.close()
        b.close()
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    main(Path(sys.argv[1]) if len(sys.argv)>1 else None)
