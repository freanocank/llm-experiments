"""Make the self-contained Chinese comparison chart from the offline scores."""
from analyze import analyze,aggregate
from recompute import read,here
import json
scores,groups=analyze()
assert len(scores) in (6,12)
single=len(scores)==6
data={}
for block in ([1] if single else [0,1,2]):
 for name in ('all','train','term'):
  rows=[]
  for threshold in (57344,65536,104857):
   sub=[x for x in scores if (not block or x['block']==block) and x['threshold']==threshold and (name=='all' or name==x['task'])]
   a=aggregate(sub)
   if not block:
    for k in ('wall','wait','comp','rest'):a[k]/=2
   for field in ('extract','recall','final','reviews'):
    a[field]=sum(t[field] for t in sub)
   a['flex']=sum(t['secondary']['extract'] for t in sub)
   rows.append(a)
  data[str(block)+name]=rows
cache=[]
for r in read('cache.json'):
 if r['run']=='ceiling-6':continue
 if r['gb'] in [q['gb'] for q in cache]: continue
 group=groups[r['gb']]
 cache.append(dict(gb=r['gb'],hit=group['last_hit'][0],wait=group['avg']))
content="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>上下文压缩 · 预测与实测</title><style>
*{box-sizing:border-box}body{margin:0 auto;max-width:980px;padding:36px 22px 52px;color:#182e35;background:#f4f5ef;font:16px/1.6 system-ui,sans-serif;font-variant-numeric:tabular-nums}h1,h2,p{margin:0 0 10px}h1{font-size:clamp(25px,4vw,40px);letter-spacing:-.04em}h2{font-size:20px}small,p,footer{color:#49626a;font-size:14px}header{margin:0 0 22px}section{padding:20px 22px;background:white;border:1px solid #dde3dc;border-radius:14px;margin:15px 0}.caps{font:600 13px/2 monospace;color:#09736b;letter-spacing:.08em}nav{display:flex;gap:5px;flex-wrap:wrap;margin-bottom:12px}select,button{color:inherit;background:transparent;font:inherit;border:1px solid #bbc9c7;border-radius:5px;font-size:14px;cursor:pointer;padding:6px 12px}button[aria-pressed=true]{background:#183c46;color:white;border-color:#183c46}.row{display:grid;grid-template-columns:78px 1fr 98px;gap:10px;align-items:center;margin:15px 0}.right{text-align:right}.lane{display:flex;align-items:center;height:25px;width:100%;position:relative;background:#f3f5f5}.bar{display:block;height:100%;background:var(--c,#08796f)}.pair .lane{height:16px;margin:3px 0}.pair .lane:first-child{--c:#a2b0b7}.pair b,.pair small{display:block;font-size:14px;line-height:19px}.line{font-size:13px;display:flex;flex-wrap:wrap;gap:4px 14px;color:#466069}.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}.grid section{margin:0}.chip{display:inline-block;width:11px;height:11px;margin-right:5px;background:var(--c,#08796f)}.num{font-weight:600}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px;white-space:nowrap}td,th{border-bottom:1px solid #e6ebe9;padding:8px 6px;text-align:right}td:first-child,th:first-child{text-align:left}caption{text-align:left;font-weight:600}footer{margin-top:20px}a{color:#066961}
@media(max-width:760px){.grid{display:block}.grid section{margin:12px 0}body{padding:18px 10px}section{padding:15px}.row{font-size:14px;grid-template-columns:58px 1fr 80px;gap:5px}}
</style><header><div class=caps>DSH × QWEN4 &nbsp; / &nbsp; 2026.12.15 &nbsp; / &nbsp; M5 PRO</div>
<h1>提早压缩，能省下多少等待？</h1><p>在同一台机器上，用两个八轮任务检验原来的 56,546 token 预测。三档阈值都使用 2 GiB 缓存。</p></header>
<nav aria-label="任务"><button data-task="all" aria-pressed="true">两项合计</button><button data-task="train">训练记录</button><button data-task="term">术语复核</button><select id="block" aria-label="轮次"><option value="0">两轮平均耗时</option><option value="1">第一轮</option><option value="2">反向复测</option></select></nav>
<main aria-live="polite"><div class=grid><section><h2>每次主调用等多久</h2><div class=line><span><i class=chip style="--c:#a2b0b7"></i>预测 · 秒</span><span><i class=chip></i>实测 · 秒</span></div><div id=proxy></div><small>所有首块等待与摘要时间之和，除以主调用次数。两项合计按调用次数加权。</small></section>
<section><h2>完成任务一共花多久</h2><div class=line><span><i class=chip></i>首块等待</span><span><i class=chip style="--c:#d8823d"></i>摘要</span><span><i class=chip style="--c:#75879e"></i>其余</span></div><div id=cost></div><small id=explain></small></section></div>
<section><h2>误差、行动与交付</h2><div class=scroll><table><thead><tr><th>阈值</th><th>等待误差</th><th>主调用</th><th>失败 / 摘要尝试</th><th>闭卷</th><th>末轮回查</th><th>最终</th></tr></thead><tbody id=rows></tbody></table></div><p id=quality></p><small>每项每档两次完整运行。合并时计数和得分为两次之和，任务用时取均值。65,536 另有两次在首次压缩前反复检索，人工停止，未计入完成用时。后续按任务固定目录。其余耗时包括生成、工具、客户端等。</small></section></main>
<section><h2>单独改变缓存预算</h2><p>库存表由 103,891 增至 104,707 token。各档两次，横条表示平均首字等待。此组直接调用服务，独立于上方任务。</p><div id=cache></div><small>这对输入最多能复用 50 个完整块，共 102,400 个 token。未追加更长输入，6 GiB 的容量上限仍未知。</small></section>
<footer><a href="README_ZH.md">实验记录</a> · <a href="agent.json">逐次记录</a> · <a href="cache.json">缓存数据</a> · <a href="stops.json">中止记录</a></footer>
<script>
const data=__DATA__,observations=__CACHE__,q=id=>document.getElementById(id),fmt=n=>n.toLocaleString('en-US'),num=(n,d=1)=>n.toFixed(d);
const bar=(n,c='#08796f')=>'<i class="bar" style="width:'+n+'%;--c:'+c+'"></i>';
const row=(label,plot,right,cls='')=>'<div class="row '+cls+'"><strong>'+label+'</strong><div>'+plot+'</div><div class=right>'+right+'</div></div>';
const lane=s=>'<div class="lane">'+s+'</div>';
function show(key){
 document.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.task===key));
 let set=data[q('block').value+key],max=Math.max(...set.map(t=>t.wall)),n=(key==='all'?2:1)*(q('block').value==='0'?2:1);
 q('proxy').innerHTML=set.map(t=>row(fmt(t.threshold),lane(bar(t.estimate*100/30,'#a2b0b7'))+lane(bar(t.actual*100/30)),'<small>'+num(t.estimate,2)+'</small><b>'+num(t.actual,2)+'</b>','pair')).join('');
 q('cost').innerHTML=set.map(t=>row(fmt(t.threshold),lane(bar(t.wait*100/max)+bar(t.comp*100/max,'#d8823d')+bar(t.rest*100/max,'#75879e')),'<b>'+num(t.wall)+' 秒</b><br><small>'+t.calls+' 次调用合计</small>')).join('');
 let ranked=[...set].sort((a,b)=>a.wall-b.wall);
 q('explain').textContent='本组最快的是 '+fmt(ranked[0].threshold)+'，比第二名少用 '+num(ranked[1].wall-ranked[0].wall)+' 秒。';
 q('rows').innerHTML=set.map(t=>'<tr>'+[fmt(t.threshold),(t.error_pct>=0?'+':'')+num(t.error_pct)+'%',t.calls,t.failures+' / '+t.attempts,t.recall+' / '+(n*18),t.reviews,t.final+' / '+(n*24)].map(s=>'<td>'+s+'</td>').join('')+'</tr>').join('');
 q('quality').textContent='前六轮按原格式得分依次为 '+set.map(t=>t.extract).join('、')+' 分。另按字段名兼容对象后为 '+set.map(t=>t.flex).join('、')+' 分，满分 '+n*18+'。';
}
q('cache').innerHTML=observations.map(t=>row(t.gb+' GiB',lane(bar(t.wait*100/45)),'<b>'+num(t.wait,2)+' 秒</b><br><small>命中 '+fmt(t.hit)+'</small>')).join('');
q('block').onchange=()=>show(document.querySelector('button[aria-pressed="true"]').dataset.task);
document.querySelectorAll('button').forEach(b=>b.onclick=()=>show(b.dataset.task));show('all')
</script></html>"""
if single:
 content=content.replace('<option value="0">两轮平均耗时</option>','').replace('<option value="2">反向复测</option>','').replace('每项每档两次完整运行。合并时计数和得分为两次之和，任务用时取均值。','每项每档一次完整运行。')
(here/'index.html').write_text(content.replace('__DATA__',json.dumps(data)).replace('__CACHE__',json.dumps(cache)))
