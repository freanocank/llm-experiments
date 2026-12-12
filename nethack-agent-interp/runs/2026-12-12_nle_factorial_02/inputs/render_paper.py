"""Print the bilingual-abstract manuscript. No external assets or network."""
from pathlib import Path
import html,base64
from markdown_it import MarkdownIt
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1]
md=MarkdownIt('commonmark').enable('table')
parts=(R/'paper.md').read_text().strip().split('\n<!-- page -->\n')
style="""
@page{size:A4;margin:0}
*{box-sizing:border-box}
body{margin:0;color:#163144;font:10.8pt/1.72 "PingFang SC","Hiragino Sans GB",Arial,sans-serif;-webkit-print-color-adjust:exact}
.page{width:210mm;height:296.9mm;padding:15mm 19mm 17mm;position:relative;break-after:page}
.page:last-child{break-after:auto}
header,footer{display:flex;justify-content:space-between;align-items:center;font:600 8.5pt/1.4 Arial,"PingFang SC",sans-serif;letter-spacing:.8pt;color:#2b6863}
header{border-bottom:1.5pt solid #275f61;padding-bottom:3mm;margin-bottom:7mm}
footer{position:absolute;bottom:12mm;left:19mm;right:19mm;border-top:.6pt solid #c6d6d5;padding-top:3mm}
h1,h2,h3{font-weight:600;margin:0}
h1{font-size:22pt;line-height:1.42;letter-spacing:-.6pt;margin-bottom:3mm}
h2{font-size:18pt;line-height:1.4;margin-bottom:5mm}
h3{font-size:12.2pt;color:#16655c;margin:4.2mm 0 1.7mm}
p{margin:2.1mm 0 3mm}
img{display:block;width:100%;height:auto;margin:4mm 0}strong{font-weight:600}
a{color:#185e68;text-underline-offset:2px}
blockquote{margin:4mm 0;padding:1.2mm 4mm;border-left:2.5pt solid #26766d;background:#eef6f4}
blockquote p{margin:1.4mm 0}
code{font:9.5pt "Menlo",monospace;color:#144e56}
pre{padding:3mm 4mm;background:#f0f5f7;line-height:1.17}
pre code{font:9.3pt/1.28 Menlo,monospace}
table{width:100%;border-collapse:collapse;margin:3.5mm 0;font-size:9.65pt;font-variant-numeric:tabular-nums}
th,td{border-bottom:.5pt solid #d7e1e3;padding:1.68mm 2.1mm;line-height:1.43;text-align:left}
th{background:#e7f1f1;color:#134b4c;font-weight:600;border-top:1pt solid #649490}
p:has(>em:only-child){font:9.35pt/1.52 "PingFang SC",Arial,sans-serif;color:#496071}
em{font-style:normal}
ol,ul{padding-left:5mm}li{margin:0 0 1.3mm}
"""
def render(raw):
    text=md.render(raw)
    for name in ['example.svg','arrival.svg']:
        link=f'outputs/{name}'
        if link in text:
            payload=base64.b64encode((R/link).read_bytes()).decode('ascii')
            text=text.replace(link,'data:image/svg+xml;base64,'+payload)
    return text.replace('10^(-14)','10<sup>−14</sup>').replace('10^(-6)','10<sup>−6</sup>')
partshtml=[]
for j,raw in enumerate(parts,1):
    partshtml.append(f"""<section class="page">
    <header><span>NET HACK　 /　 AGENT INTERPRETABILITY</span><span>研究记录　02　 ·　 2026.12.12</span></header>
    <article>{render(raw)}</article>
    <footer><span>NET HACK LEARNING ENVIRONMENT　 /　 工作稿　·　未同行评审</span><span>{j:02}　/　{len(parts):02}</span></footer></section>""".replace('NET HACK','NETHACK'))
doc='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>模型读出了目标，为什么没有走过去？</title><style>'+style+'</style><body>'+''.join(partshtml)+'</body></html>'
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(offline=True)
    page.set_content(doc)
    page.evaluate("Promise.all(Array.from(document.images).map(el=>el.decode()))")
    page.emulate_media(media='print')
    page.evaluate('document.fonts.ready')
    room=page.locator('.page').evaluate_all("els=>els.map(e=>Math.round(e.querySelector('footer').getBoundingClientRect().top-e.querySelector('article').getBoundingClientRect().bottom))")
    print('footer clearance (px)',room)
    assert min(room)>12
    page.pdf(path=str(R/'outputs/paper.pdf'),prefer_css_page_size=True,print_background=True,tagged=True,outline=True)
    browser.close()
