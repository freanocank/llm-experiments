from playwright.sync_api import sync_playwright
from policy import O
from pathlib import Path
import os
with sync_playwright() as p:
    b=p.chromium.launch()
    for width in (320,390,768,1280):
        page=b.new_page(offline=True,viewport=dict(width=width,height=920))
        errors=[]
        page.on('pageerror',lambda err:errors.append(str(err)))
        page.goto((O/'review.html').as_uri())
        for group,n in dict(maps=256,flip=64,pit=16,seek=24,walk=8).items():
            page.locator('[data-page='+group+']').click()
            assert page.locator('#idx option').count()==n
            assert page.locator('#spread article').count()==2
            assert page.locator('#spread .map span').count()==162
            assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
            if os.getenv('SHOTS'):
                page.screenshot(path=str(Path(os.environ['SHOTS'])/f'{group}-{width}.png'),full_page=True)
            page.locator('#idx').select_option(index=n-1)
            page.locator('#contrast').select_option(index=1)
            if group=='maps':
                assert page.locator('.change').count()==4
                page.locator('#contrast').select_option('translate')
                page.locator('#patch').select_option('erase')
                assert page.locator('.change').count()==0
            if group=='flip':assert page.locator('.change').count()==8
            if group=='walk':
                page.locator('#contrast').select_option('bfs')
                page.locator('#prev').click()
                assert not page.locator('#next').is_disabled()
                page.locator('#next').click()
                assert page.locator('#next').is_disabled()
            if width==1280:
                result=page.evaluate("""() => {
                  let n=0;
                  for(let id of Array.from($('idx').options)){
                    $('idx').value=id.value
                    for(let a of Array.from($('contrast').options)){
                      $('contrast').value=a.value;update(true)
                      let limit=page==='walk'?+$('slider').max:0
                      for(let i=0;i<=limit;i++) {
                        if(page==='walk'){$('slider').value=i;update()}
                        const text=$('spread').innerText
                        if(/undefined|NaN/.test(text)||document.querySelectorAll('.player').length!==2)return -1
                        n++
                      }
                    }
                  }
                  return n
                }""")
                print('checked',group,result)
                assert result>=n
            assert not errors,errors
            assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
        page.close()
        print('PASS offline case viewer',width)
    b.close()
