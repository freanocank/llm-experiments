"""Check documentation links, current result summaries and protected-file identities without inference."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
from urllib.parse import urlsplit,unquote

REVIEW=Path(__file__).resolve().parent
ROOT=REVIEW.parents[2]
BEFORE=json.loads((REVIEW/'preflight.json').read_text())
BATCH=ROOT/'repetition-mechanism/behavioral_baseline/system_prompt_crossover_20260919'


def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for c in iter(lambda:f.read(8*1024*1024),b''):h.update(c)
    return {'bytes':p.stat().st_size,'sha256':h.hexdigest()}


changed=[]
for name,old in BEFORE['before'].items():
    p=Path(name); new=digest(p)
    if new!=old: changed.append({'path':name,'before':old,'after':new})
protected_failures=[name for name,old in BEFORE['protected'].items() if not Path(name).is_file() or digest(Path(name))!=old]
assert not protected_failures,protected_failures
rows=[json.loads(x) for x in (BATCH/'main_results.jsonl').read_text().splitlines()]
checks=[json.loads(x) for x in (BATCH/'implementation_checks/results.jsonl').read_text().splitlines()]
assert len(rows)==16 and len(checks)==4 and all(x['status']=='PASS' for x in checks)
assert all(r['status']=='success' and not r['visible_output_empty'] for r in rows)
assert sum(r['stop_reason']=='eos' for r in rows)==5
assert sum(r['stop_reason']=='max_new_tokens' for r in rows)==11
historical=[r for r in rows if r['condition'] in ['A','B']]
assert len(historical)==8 and all(len(r['history_comparisons'])==2 and all(h['equal'] for h in r['history_comparisons']) for r in historical)
for term in ['craft','support']:
    a=next(r for r in rows if r['record_id']==f'instruct__{term}__B')
    b=next(r for r in rows if r['record_id']==f'instruct__{term}__B_empty_system')
    assert a['generated_token_ids']==b['generated_token_ids']
assert all(r['generated_token_count']==1024 for r in rows if r['condition']=='A_plus_S')
assert len([x for x in (ROOT/'repetition-mechanism/behavioral_baseline/experiment/observations.jsonl').read_text().splitlines() if x])==24
new_docs=list((ROOT/'repetition-mechanism/behavioral_baseline/docs').glob('*.md'))
new_docs += [Path('/workspace/local-drafts/01_Base与Instruct/主四组复验_证据更新说明.md')]
readme=REVIEW/'README.md'
readme.write_text('''# 主四组复验文档同步记录

日期：2026-09-19。用户要求更新相关文档。本次只读取已完成结果，更新说明、索引和公众号材料证据入口；没有模型调用或文章正文改写。

## 更新范围

- 项目双语 README、行为研究入口、机器可读批次索引、实验/研究索引与环境来源说明。
- [行为总览](../../../repetition-mechanism/behavioral_baseline/docs/行为实验总览.md)和[引用边界](../../../repetition-mechanism/behavioral_baseline/docs/引用与结论边界.md)，旧 24 条、新 16 条、4 项实现核对分开计数。
- 关联项目的交接与导读；公众号目录的五个阅读入口及本轮证据说明。后续稿件版本已列出，正文不默认包含新复验。
- 注意力头后续批次总索引的过时“仍在运行”说明，已用实际 complete 状态、本批 PASS 与原始记录哈希核对后更正。

## 保护与核查

修改前对 24 份现有文档保存本地快照，记录 967 份保护文件的字节数与 SHA256。保护集包括旧冻结证据、新交叉对照完整批次、公众号正文、HTML、作者留存和原 ZIP；不刷新旧指纹。

[validation.json](validation.json)记录逐文件保护、文档链接和 24／16／4 计数核查；[preflight.json](preflight.json)保存修改前指纹；`changed_repo_documents.json` 与 `changed_manuscript_guides.json`记录文档范围。文档更新脚本只用于记录这次操作，带修改前指纹检查，不应当作重复覆盖工具。

[仓库检查](repository_check.json)另保留全仓状态。根目录既有 `repetition-mechanism.zip` 触发根目录规范提示，属于本轮之前已有的唯一错误；未移动或改写它。文档与证据校验通过不表示该目录提示已消失，也不等于翻译语义通过独立审核。
''',encoding='utf-8')
new_docs.append(readme)
docs=[Path(x['path']) for x in changed if Path(x['path']).suffix=='.md']+new_docs
broken=[];checked_links=0;deferred=[]
for p in docs:
    content=re.sub(r'```.*?```','',p.read_text(),flags=re.S)
    for match in re.finditer(r'\[[^\]\n]*\]\((<[^>]+>|[^)\n]+)\)',content):
        target=match.group(1).strip().strip('<>');parsed=urlsplit(target)
        if parsed.scheme or not parsed.path:continue
        dest=(p.parent/unquote(parsed.path)).resolve();checked_links+=1
        if dest==REVIEW/'validation.json':
            deferred.append(dest)
        elif not dest.exists():
            broken.append({'source':str(p),'target':target,'resolved':str(dest)})
assert not broken,broken
summary={'checked_utc':datetime.now(timezone.utc).isoformat(),'documentation_and_preservation':'PASS','new_inference_calls':0,
 'changed_existing_documents':changed,'new_documents':[{'path':str(p),**digest(p)} for p in new_docs],
 'protected_files_checked':len(BEFORE['protected']),'protected_files_changed':[],
 'local_links_checked':checked_links,'broken_local_links':broken,
 'verified_counts':{'historical_main':24,'current_main':16,'separate_library_checks':4,'AB_full_token_matches_each_history_set':8},
 'semantic_judge':'Agent non-independent initial review; not newly or independently assessed during documentation update.',
 'article_bodies_and_html_and_archives_unchanged':True,
 'repository_check_note':'See repository_check.json; unrelated existing root ZIP remains a layout failure.'}
(REVIEW/'validation.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
assert all(p.is_file() for p in deferred)
print(json.dumps({'status':'PASS','existing_documents_updated':len(changed),'new_documents':len(new_docs),'protected_files_unchanged':len(BEFORE['protected']),'links_checked':checked_links},ensure_ascii=False))
