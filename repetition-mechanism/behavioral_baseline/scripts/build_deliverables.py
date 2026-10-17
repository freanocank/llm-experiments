"""Build an editable manuscript, a styled local HTML copy, and full transcripts."""
from pathlib import Path
import hashlib
import html
import json
import re
from markdown_it import MarkdownIt

ROOT=Path(__file__).resolve().parents[1]
EXP=ROOT/'experiment'
VARIANTS=['qwen7b_base_plain','qwen7b_base_chat','qwen7b_instruct_plain','qwen7b_instruct_chat']
LABELS=dict(zip(VARIANTS,['Base＋普通文本','Base＋聊天格式','Instruct＋普通文本','Instruct＋聊天格式']))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def render(markdown, title, dest):
    # CommonMark can leave Chinese bold spans literal when a closing punctuation
    # character touches the next Chinese word. Convert authored emphasis only,
    # outside fenced transcripts, without touching any experimental text.
    normalized=[]
    in_fence=False
    for line in markdown.splitlines():
        if line.startswith('```'):
            in_fence=not in_fence
        if not in_fence:
            line=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',line)
        normalized.append(line)
    body=MarkdownIt('commonmark',{'html':True}).enable('table').render('\n'.join(normalized))
    # Export HTML is portable with its sibling figures folder.
    body=body.replace(str(ROOT/'figures')+'/', '../figures/')
    style='''
*{box-sizing:border-box}body{margin:0;background:#f0f2f3;color:#24313b;font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
.toolbar{max-width:880px;margin:0 auto;padding:18px 24px;display:flex;gap:10px;flex-wrap:wrap;align-items:center}
button{font:inherit;padding:9px 14px;border:1px solid #b6c2cb;border-radius:6px;background:white;color:#24557b;cursor:pointer}
.status{font-size:13px;color:#51616d}.paper{max-width:880px;background:#fff;margin:0 auto 40px;padding:40px 62px;border-top:5px solid #345d80}
#article{font-size:16px;line-height:1.9;overflow-wrap:anywhere}h1{font-size:30px;line-height:1.5;margin:0 0 24px}h2{font-size:22px;line-height:1.6;border-left:4px solid #b17e2f;padding-left:13px;margin-top:42px}h3{font-size:18px;margin-top:30px}
p{margin:18px 0}a{color:#245d85;text-decoration:underline;text-underline-offset:3px}strong{color:#173f5d}blockquote{margin:22px 0;padding:2px 18px;border-left:3px solid #b17e2f;background:#f7f4ed;color:#45545f}
pre{background:#f4f6f7;border:1px solid #e0e5e8;border-radius:5px;padding:16px;white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word;font-size:13px;line-height:1.65}code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}p code{font-size:.9em;background:#f2f4f5;padding:2px 4px}
table{border-collapse:collapse;width:100%;table-layout:fixed;margin:22px 0;font-size:13px;line-height:1.7}th,td{border:1px solid #dbe2e7;padding:10px 8px;text-align:left;vertical-align:top;overflow-wrap:anywhere}th{background:#edf2f5;font-weight:650}tr:nth-child(even) td{background:#fafbfc}img{display:block;max-width:100%;height:auto;margin:24px auto}hr{border:0;border-top:1px solid #dce3e8;margin:30px 0}
@media(max-width:600px){.toolbar{padding:12px 16px}.paper{padding:25px 18px;margin-bottom:0}#article{font-size:16px}h1{font-size:26px}h2{font-size:21px}pre{font-size:12px;padding:12px}table{font-size:12px}th,td{padding:8px 5px}}
@media print{body{background:white}.toolbar{display:none}.paper{max-width:none;border:0;padding:0}h2,h3{break-after:avoid}pre,table{break-inside:auto}}
'''
    # Inline the main content styles into the copied fragment so pasting does
    # not depend entirely on this page's stylesheet. This is not a WeChat test.
    script='''
const article=document.getElementById('article');
document.getElementById('select').onclick=()=>{const r=document.createRange();r.selectNodeContents(article);const s=window.getSelection();s.removeAllRanges();s.addRange(r);document.getElementById('status').textContent='正文已选中，可按 ⌘C / Ctrl+C 复制。';};
document.getElementById('copy').onclick=async()=>{try{const clone=article.cloneNode(true);const original=[article,...article.querySelectorAll('*')];const copied=[clone,...clone.querySelectorAll('*')];const props=['color','background-color','font-family','font-size','font-weight','line-height','text-align','margin','padding','border','border-left','border-radius','white-space','overflow-wrap','word-break','width','max-width','height','border-collapse','table-layout'];copied.forEach((node,i)=>{const computed=getComputedStyle(original[i]);node.setAttribute('style',props.map(p=>p+':'+computed.getPropertyValue(p)).join(';'));});await navigator.clipboard.write([new ClipboardItem({'text/html':new Blob([clone.outerHTML],{type:'text/html'}),'text/plain':new Blob([article.innerText],{type:'text/plain'})})]);document.getElementById('status').textContent='正文已复制。插图请在目标编辑器中单独检查或插入。';}catch(e){document.getElementById('select').click();document.getElementById('status').textContent='请按 ⌘C / Ctrl+C 复制已选中的正文。';}};
'''
    page=f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title><style>{style}</style></head><body><nav class="toolbar" aria-label="文稿操作"><button id="copy">复制正文（保留格式）</button><button id="select">选中正文</button><span class="status" id="status" role="status">本地排版预览；公众号后台未实测。</span></nav><main class="paper"><article id="article">{body}</article></main><script>{script}</script></body></html>'
    dest.write_text(page)


def main():
    check=json.loads((EXP/'validation.json').read_text())
    assert check['status']=='PASS'
    source_manifest=json.loads((ROOT/'source/manifest.json').read_text())
    assert sha(source_manifest['source_article'])==source_manifest['sha256'], 'Original article changed.'
    rows=[json.loads(s) for s in (EXP/'observations.jsonl').read_text().splitlines()]
    metrics=json.loads((EXP/'metrics.json').read_text())['metrics']
    by_id={r['record_id']:r for r in rows}
    annotations=json.loads((ROOT/'analysis/interpretation.json').read_text())
    template=(ROOT/'scripts/manuscript.template.md').read_text()
    substitutions={}
    for shots in [0,1,8]:
        r=by_id[f'qwen7b_base_plain__craft__shots{shots}']
        substitutions[f'CRAFT_{shots}_PROMPT']=r['task_prompt']
    for term in ['craft','support']:
        table=['| 设置 | 0 组 | 1 组 | 8 组 |','|---|---:|---:|---:|']
        for variant in VARIANTS:
            cells=[]
            for shots in [0,1,8]:
                r=by_id[f'{variant}__{term}__shots{shots}']
                cells.append(f"{r['generated_token_count']}／{'结束' if r['stop_reason']=='eos' else '上限'}")
            table.append('| '+LABELS[variant]+' | '+' | '.join(cells)+' |')
        substitutions[term.upper()+'_TABLE']='\n'.join(table)
    substitutions['FIGURES']='\n\n'.join(f'![{term} 在 0、1、8 组示例下的生成长度]({ROOT}/figures/{term}_shots.png)' for term in ['craft','support'])
    excerpts=[]
    parts=[]
    for c in annotations['case_comparisons']:
        r=by_id[c['record_id']]
        if c.get('full'):
            excerpt=r['gen']; scope='全部可见输出'
        else:
            excerpt='\n'.join(r['gen'].splitlines()[:c['lines']]); scope=f"连续节选前 {c['lines']} 行"
        excerpts.append(dict(record_id=c['record_id'], scope=scope, text=excerpt,
            source_sha256=sha(EXP/'observations.jsonl')))
        parts += ['### '+c['title'],c['before'],f'**实测输出｜{r["term"]} · {LABELS[r["variant"]]} · {r["shots"]} 组（{scope}）**',
            '```text\n'+excerpt+'\n```',c['after']]
    substitutions['CASE_COMPARISONS']='\n\n'.join(parts)
    for name in ['main_findings','semantic_discussion','conclusions']:
        substitutions[name.upper()]=annotations[name]
    for key,value in substitutions.items():
        assert '@@'+key+'@@' in template,key
        template=template.replace('@@'+key+'@@',value)
    assert not re.search(r'@@[A-Z_0-9]+@@',template)
    article=ROOT/'article/Base与Instruct_示例数量补测修订稿.md'
    article.write_text(template)
    render(template,'Base与Instruct｜示例数量补测修订稿',article.with_suffix('.html'))
    appendix=['# 0／1／8 组示例：24 份完整输入与输出',
        '全部记录来自 2026-09-19 同一冻结批次。两词 × 两模型 × 两格式 × 三种示例数量。八条八组条件是对旧结果的复跑核验。',
        '以下输出保留所有可见文字，包括异常字符、重复和上限截断；代码框不是新增提示。特殊结束标记由分词器隐藏，另列 token ID 和停止原因；逐词元记录在 experiment/observations.jsonl。',
        '首行后的额外内容、严格连续循环与自然结束分别计数。下表不是译文准确率。',
        (EXP/'results_table.md').read_text()]
    for m in metrics:
        r=by_id[m['record_id']]
        appendix += [f"## {r['term']} · {LABELS[r['variant']]} · {r['shots']} 组",f"记录 ID：`{r['record_id']}`",
            f"输入 {m['prompt_tokens']} 词元；生成 {m['generated_tokens']} 词元；停止原因 `{m['stop']}`；终止词元 `{r['terminal_token_id']}`。",
            '### 完整输入（包含实际聊天边界）','```text\n'+r['prompt']+'\n```',
            '### 完整可见输出','```text\n'+r['gen']+'\n```']
    appendix_text='\n\n'.join(appendix)+'\n'
    appendix_path=ROOT/'article/实验补充_24份完整输入与输出.md'
    appendix_path.write_text(appendix_text)
    render(appendix_text,'实验补充｜24份完整输入与输出',appendix_path.with_suffix('.html'))
    (ROOT/'analysis/manuscript_excerpts.json').write_text(json.dumps(excerpts,ensure_ascii=False,indent=2)+'\n')
    # Independently check the old aggregate table being retained in the article.
    short=[json.loads(s) for s in (ROOT/'source/short_comparison.jsonl').read_text().splitlines()]
    short_counts={}
    for v in VARIANTS:
        group=[r for r in short if r['variant']==v]
        short_counts[v]={'n':len(group),'extra_lines':sum(bool(r['extra_lines']) for r in group),'eos':sum(r['stop_reason']=='eos' for r in group)}
    assert [short_counts[v]['n'] for v in VARIANTS]==[120]*4
    assert [short_counts[v]['extra_lines'] for v in VARIANTS]==[120,120,118,6]
    assert [short_counts[v]['eos'] for v in VARIANTS]==[0,0,3,120]
    assert any(r['gen']=='风筝（在这里指“风筝走位”）' for r in short)
    manifest=dict(article_sha256=sha(article),appendix_sha256=sha(appendix_path),
        experiment_output_sha256=sha(EXP/'observations.jsonl'),old_short_counts=short_counts,
        excerpt_count=len(excerpts),all_excerpts_exact=True,appendix_records=len(metrics),
        unresolved_placeholders=False,original_article_modified=False,
        official_sources=[{'url':u,'checked_local_date':'2026-09-19'} for u in [
            'https://huggingface.co/Qwen/Qwen2.5-7B','https://huggingface.co/Qwen/Qwen2.5-7B-Instruct',
            'https://huggingface.co/docs/transformers/chat_templating','https://arxiv.org/html/2412.15115v1#S4']])
    (ROOT/'analysis/manuscript_validation.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(manifest,ensure_ascii=False))


if __name__=='__main__':
    main()
