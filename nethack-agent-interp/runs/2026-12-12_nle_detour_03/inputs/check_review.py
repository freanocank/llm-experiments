"""Check every selector, endpoint and embedded action in offline Chromium."""
from playwright.sync_api import sync_playwright
from policy import O
from review import packed
import os
from pathlib import Path
data=packed()
with sync_playwright() as p:
    browser=p.chromium.launch()
    for w in (320,390,768,1280):
        page=browser.new_page(offline=True,viewport={'width':w,'height':1000})
        errors=[]
        page.on('pageerror',lambda e:errors.append(e.message))
        page.goto((O/'review.html').as_uri())
        def fits():
            assert not errors,errors
            assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth'),w
            assert page.evaluate('Array.from(document.querySelectorAll("article")).every(x=>x.scrollWidth<=x.clientWidth+1)')
        fits()
        sample=os.getenv('REVIEW_SCREENSHOTS')
        if sample:
            page.screenshot(path=str(Path(sample)/('pairs%d.png'%w)),full_page=True)
        assert page.locator('#cards .map .change').count()==8
        page.locator('#route').uncheck()
        assert not page.locator('.map .trace:visible').count()
        page.locator('#family').select_option('t31')
        page.locator('#goal').select_option('west')
        page.locator('#variant').select_option('alt')
        assert page.locator('#cards tbody tr').count()==4
        assert 't31_west' in page.locator('#cards').inner_text()
        fits()
        page.locator('#variant').select_option('straight')
        assert page.locator('#goal').is_disabled() and page.locator('#cards tbody tr').count()==8
        if w==1280:
            assert page.evaluate("""() => {
            for(let n=0;n<32;n++){
              $('family').selectedIndex=n;goalOpts()
              for (let j=0;j<2;j++){
                $('goal').selectedIndex=j
                for(let m of ['alt','pair','straight']){
                  $('variant').value=m;update()
                  let cards=Array.from(document.querySelectorAll('#cards article'))
                  if(cards.length!==2 || cards.some(c=>c.querySelectorAll('.map span').length!==81||c.querySelectorAll('td.pick').length!==(m==='alt'?2:4)))return false
                }
              }
            }return true}""")
        page.locator('#tab2').click()
        page.locator('#run').select_option('t07')
        page.locator('#arm').select_option('oracle')
        assert '地下 2 层' in page.locator('#state').inner_text() and '到达目标' in page.locator('#outcome').inner_text()
        page.locator('#prev').click()
        assert not page.locator('#next').is_disabled()
        page.locator('#next').click()
        assert page.locator('#next').is_disabled()
        fits()
        if sample:page.screenshot(path=str(Path(sample)/('run%d.png'%w)),full_page=True)
        if w==1280:
            frames=page.evaluate("""() => {
              let n=0
              for(let r of data.runs){
                $('run').value=r.id;$('arm').value=r.arm;walk(true)
                for(let j=0;j<r.path.length;j++){
                  $('scrub').value=j;walk()
                  let [l,x,y]=r.path[j]
                  let maps=document.querySelectorAll('#floors .map')
                  if(maps[l-1].children[y*9+x].textContent!=='@'||document.querySelectorAll('#floors .player').length!==1)return -1
                  n++
                }
              }
              return n}""")
            assert frames==sum(len(r['path']) for r in data['runs'])
            print('frames',frames)
        page.locator('#tab1').click()
        fits()
        page.close()
        print('PASS offline Chromium',w)
    browser.close()
