#!/usr/bin/env python3
"""Render an existing validation analysis as figures and a local comparison page."""
import argparse
import html
import json
from pathlib import Path
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def render_figures(folder,summary,rows):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
    fig,axes=plt.subplots(1,3,figsize=(12,3.6),layout='constrained')
    for ax,name in zip(axes,('COMET','BLEU','chrF')):
        item=summary['metrics'][name];values=[item[a] for a in ('base','sft','deepseek')]
        ax.bar(['Original A','SFT B','DeepSeek E'],values,color=['#81939e','#17646c','#b9824c'],width=.6)
        ax.set(title=name,ylabel='Score',ylim=(0,1 if name=='COMET' else 100))
        for i,v in enumerate(values):ax.text(i,v,f'{v:.4f}' if name=='COMET' else f'{v:.2f}',ha='center',va='bottom')
        ax.grid(axis='y',alpha=.15)
    fig.suptitle('Validation development preview · 200 records / 21 groups',fontsize=13)
    for ext in ('png','svg'):fig.savefig(folder/f'metric_scores.{ext}',dpi=180)
    plt.close(fig)
    fig,axes=plt.subplots(2,3,figsize=(12,6),layout='constrained')
    for row,(contrast,title) in enumerate([('sft_minus_base','SFT minus original'),('sft_minus_deepseek','SFT minus DeepSeek')]):
        for ax,name in zip(axes[row],('COMET','BLEU','chrF')):
            item=summary['contrasts'][contrast][name];d=item['delta'];lo,hi=item['paired_group_bootstrap_95_percent']
            ax.hlines(0,lo,hi,color='#17646c',lw=3);ax.plot(d,0,'o',color='#17646c',ms=8);ax.axvline(0,color='#8f6753',ls='--',lw=1)
            ax.set(title=f'{name}: {title}',yticks=[],xlabel='Paired group-bootstrap 95% interval')
            span=max(abs(lo),abs(hi),abs(d),1e-8)*1.3;ax.set_xlim(-span,span);ax.set_ylim(-1,1)
            ax.text(.5,.8,f'{d:+.4f} [{lo:+.4f}, {hi:+.4f}]',transform=ax.transAxes,ha='center',fontsize=9,bbox={'facecolor':'white','edgecolor':'none','alpha':.9,'pad':2})
    fig.suptitle('Descriptive uncertainty · 2,000 paired group resamples · validation selected the checkpoint',fontsize=11)
    for ext in ('png','svg'):fig.savefig(folder/f'metric_differences.{ext}',dpi=180)
    plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(11,3.6),layout='constrained')
    delta=np.array([r['COMET_delta'] for r in rows]);axes[0].hist(delta,bins=25,color='#17646c',alpha=.8);axes[0].axvline(0,color='#8f6753',ls='--');axes[0].set(title='Per-record COMET changes',xlabel='SFT minus original',ylabel='Records')
    counts=sorted(summary['group_sizes'].values(),reverse=True);axes[1].bar(range(1,len(counts)+1),counts,color='#81939e');axes[1].set(title='Validation group sizes',xlabel='Group rank by size',ylabel='Records');axes[1].set_xticks([1,5,10,15,21])
    for ax in axes:ax.grid(axis='y',alpha=.15)
    for ext in ('png','svg'):fig.savefig(folder/f'differences_and_groups.{ext}',dpi=180)
    plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report',type=Path,required=True);args=p.parse_args();folder=args.report
    if (folder/'comparison.local.html').exists():raise ValueError('Already rendered; create a new analysis version')
    s=json.loads((folder/'summary.json').read_text());rows=json.loads((folder/'comparison.local.json').read_text());selection=json.loads((folder/'example_selection.json').read_text())
    render_figures(folder,s,rows)
    table=[];external=[]
    for name in ('COMET','BLEU','chrF'):
        m=s['metrics'][name];lo,hi=m['paired_group_bootstrap_95_percent'];digits=4 if name=='COMET' else 2
        table.append(f'<tr><th>{name}</th><td>{m["base"]:.{digits}f}</td><td>{m["sft"]:.{digits}f}</td><td>{m["deepseek"]:.{digits}f}</td><td>{m["delta_sft_minus_base"]:+.{digits}f}</td><td>[{lo:+.{digits}f}, {hi:+.{digits}f}]</td></tr>')
        c=s['contrasts']['sft_minus_deepseek'][name];elo,ehi=c['paired_group_bootstrap_95_percent']
        external.append(f'<tr><th>{name}</th><td>{c["delta"]:+.{digits}f}</td><td>[{elo:+.{digits}f}, {ehi:+.{digits}f}]</td></tr>')
    cases=[]
    ups=set(selection['score_increase_examples']);downs=set(selection['score_decrease_examples'])
    for index,r in enumerate(rows):
        tags=[]
        if r['random_review_sample']:tags.append('预选随机样例')
        if r['segment_id'] in ups:tags.append('COMET上升案例')
        if r['segment_id'] in downs:tags.append('COMET下降案例')
        details=' · '.join(tags) or '完整样本'
        risks='；'.join(f'{a}: '+','.join(r[a+'_format_risk_flags']) for a in ('base','sft','deepseek') if r[a+'_format_risk_flags']) or '规则未提示风险（不等于游戏运行验证通过）'
        search=' '.join(r[k] for k in ('key','source','reference','base','sft','deepseek')).lower()
        cases.append(f'''<article class="case" data-index="{index}" data-random="{int(r['random_review_sample'])}" data-delta="{r['COMET_delta']}" data-search="{html.escape(search,quote=True)}">
<header><b>{index+1:03d} · {html.escape(r['key'])}</b><span>{html.escape(details)}</span></header>
<div class="source"><small>英文原文 · {html.escape(r['module'])}</small><p>{html.escape(r['source'])}</p></div>
<div class="translations"><section><small>项目参考译文</small><p>{html.escape(r['reference'])}</p></section><section><small>A · 原版</small><p>{html.escape(r['base'])}</p></section><section><small>B · SFT</small><p>{html.escape(r['sft'])}</p></section><section><small>E · DeepSeek Flash</small><p>{html.escape(r['deepseek'])}</p></section></div>
<footer>COMET {r['base_COMET']:.4f} → {r['sft_COMET']:.4f}；DeepSeek {r['deepseek_COMET']:.4f}；B−A Δ {r['COMET_delta']:+.4f} · chrF {r['base_chrF']:.2f} → {r['sft_chrF']:.2f}；DeepSeek {r['deepseek_chrF']:.2f}<br>格式风险提示：{html.escape(risks)}</footer></article>''')
    page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EK2 原版、SFT 与 DeepSeek：200条验证集对照</title><style>
body{margin:0;background:#f3f5f4;color:#223331;font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif}main{max-width:1280px;margin:auto;padding:36px 24px}h1{font-size:32px;margin:4px 0 14px}h2{margin-top:40px}p{margin:8px 0;white-space:pre-wrap;overflow-wrap:anywhere}.eyebrow,small{color:#5d7471}.notice{background:#e5eee9;border-left:4px solid #357168;padding:15px 20px;border-radius:6px}.panel,.case{background:white;border:1px solid #d9e3df;border-radius:10px;margin:18px 0;overflow:hidden}.panel{padding:20px}table{width:100%;border-collapse:collapse}td,th{text-align:right;padding:10px;border-bottom:1px solid #e3e9e6}th:first-child{text-align:left}img{max-width:100%;display:block}a{color:#17646c}.toolbar{position:sticky;top:0;background:#f3f5f4ed;backdrop-filter:blur(8px);padding:15px 0;display:flex;gap:16px;align-items:center;flex-wrap:wrap;z-index:2}input[type=search]{padding:10px;border:1px solid #aabdb7;border-radius:6px;flex:1;min-width:220px}select{padding:9px;background:white;border:1px solid #aabdb7;border-radius:6px}.case header{padding:14px 18px;display:flex;justify-content:space-between;gap:15px;border-bottom:1px solid #e3e9e6;overflow-wrap:anywhere}.case header span{font-size:12px;color:#56736c;flex-shrink:0}.source{padding:12px 18px;background:#f7f9f8}.translations{display:grid;grid-template-columns:repeat(2,1fr)}.translations section{padding:16px 18px;border-right:1px solid #e3e9e6}.translations section:last-child{border:0;background:#f5faf7}.case footer{font-size:12px;color:#536966;padding:12px 18px;border-top:1px solid #e3e9e6}label{white-space:nowrap}@media(max-width:760px){.translations{grid-template-columns:1fr}.translations section{border-right:0;border-bottom:1px solid #e3e9e6}.case header{display:block}h1{font-size:26px}main{padding:22px 12px}}
</style><main><div class="eyebrow">ELDER KINGS 2 · 本地实验 · 2026-09-22</div><h1>原版、项目 SFT 与 DeepSeek Flash</h1><div class="notice"><b>200条完整验证集，21个分组；每条都比较 A／B／E。</b><br>本页是开发阶段预览：这批验证数据参与过checkpoint选择，因此不能当作独立的最终测试结果。分数不等于翻译准确率，也不替代本地化专业判断。</div>
<div class="panel"><table><thead><tr><th>指标</th><th>A 原版</th><th>B SFT</th><th>E DeepSeek</th><th>B−A</th><th>配对分组95%区间</th></tr></thead><tbody>@@TABLE@@</tbody></table><p><small>COMET与BLEU分别报告。BLEU为中文zh分词的corpus BLEU；chrF为字符指标。2,000次分组重采样，seed42；区间没有消除模型选择偏差。</small></p></div>
<div class="panel"><img src="metric_scores.png" alt="三组总体指标"></div><div class="panel"><h2>外部对照：SFT 减去 DeepSeek Flash</h2><table><thead><tr><th>指标</th><th>B−E</th><th>配对分组95%区间</th></tr></thead><tbody>@@EXTERNAL@@</tbody></table><p><small>这是系统间对照；模型、分词器与服务不同，不是仅改变 LoRA 的因果对比。DeepSeek 非思考模式，temperature 0，同一原文和提示词，不含参考译文。返回模型别名可随服务升级变化，原始响应已留档。</small></p></div><div class="panel"><img src="metric_differences.png" alt="配对指标差异与区间"></div><div class="panel"><img src="differences_and_groups.png" alt="逐条分数变化与分组大小"></div>
<h2>矩阵进度</h2><p>本页包含原版 A、SFT B、DeepSeek E 的无资料条件开发对照。C／D／F 的 GRPO 尚未训练，第二列共享资料尚未冻结。正式300条test和100条challenge仍封存，不能把本页冒充完整12格结果。</p>
<h2>全部逐条对照</h2><p>预选100条按文本模块与源文长度分层抽样，在生成和评分前固定。另各取最多6个不同分组的COMET上升／下降案例，专门解释差异，不能拿这些极端例子估计总体胜率。</p>
<div class="toolbar"><input id="search" type="search" placeholder="搜索原文、译文或key"><label><input id="random" type="checkbox">只看预选100条</label><select id="sort"><option value="original">原始顺序</option><option value="high">COMET变化从高到低</option><option value="low">COMET变化从低到高</option></select><b id="count"></b></div><div id="cases">@@CASES@@</div>
<p><small>所有译文、参考及原始输出仅本地保存。项目参考译文保持原样，未独立认证为金标准。原始生成、模型版本、输入哈希和评分环境均有运行记录。</small></p></main>
<script>const cases=[...document.querySelectorAll('.case')],box=document.querySelector('#cases');function update(){const q=document.querySelector('#search').value.toLowerCase(),random=document.querySelector('#random').checked,sort=document.querySelector('#sort').value;cases.sort((a,b)=>sort==='original'?+a.dataset.index-+b.dataset.index:sort==='high'?+b.dataset.delta-+a.dataset.delta:+a.dataset.delta-+b.dataset.delta);let n=0;for(const e of cases){const show=(!q||e.dataset.search.includes(q))&&(!random||e.dataset.random==='1');e.hidden=!show;if(show)n++;box.appendChild(e)}document.querySelector('#count').textContent=n+' / 200条'}for(const id of ['search','random','sort'])document.getElementById(id).addEventListener('input',update);update();</script></html>'''
    (folder/'comparison.local.html').write_text(page.replace('@@TABLE@@',''.join(table)).replace('@@EXTERNAL@@',''.join(external)).replace('@@CASES@@',''.join(cases)))
    lookup={r['segment_id']:r for r in rows};lines=['# 按COMET变化选出的解释案例','\n这些是指标选例，不代表总体质量胜率；完整统计使用全部200条。']
    for key,title in [('score_increase_examples','分数上升'),('score_decrease_examples','SFT较原版分数下降'),('sft_above_deepseek_examples','SFT分数高于DeepSeek'),('sft_below_deepseek_examples','SFT分数低于DeepSeek')]:
        lines.append('\n## '+title)
        for sid in selection[key]:
            r=lookup[sid];external=key in ('sft_above_deepseek_examples','sft_below_deepseek_examples')
            delta=r['COMET_delta_vs_deepseek'] if external else r['COMET_delta'];label='B−E' if external else 'B−A'
            lines.extend([f'\n### {r["key"]} · COMET {label} Δ {delta:+.4f}',f'\n原文：{r["source"]}',f'\n参考：{r["reference"]}',f'\nA原版：{r["base"]}',f'\nB SFT：{r["sft"]}',f'\nE DeepSeek：{r["deepseek"]}',f'\nCOMET：A {r["base_COMET"]:.4f} / B {r["sft_COMET"]:.4f} / E {r["deepseek_COMET"]:.4f}'])
    (folder/'selected_examples.local.md').write_text('\n'.join(lines)+'\n')
    shutil.copyfile(__file__,folder/'render_valid_comparison.py')
    print(json.dumps({'cases':len(rows),'random_sample':sum(r['random_review_sample'] for r in rows),'html':str(folder/'comparison.local.html')}))

if __name__=='__main__':main()
