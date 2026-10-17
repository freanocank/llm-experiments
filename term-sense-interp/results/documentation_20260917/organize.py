"""本次文档重组的执行记录。不是日常运行入口；禁止重复执行。"""
from pathlib import Path
import hashlib,json,shutil,zipfile,os,re,datetime
ROOT=Path(__file__).resolve().parents[2]; E=Path(__file__).resolve().parent
assert not (E/'migration.json').exists(),'已执行，不能再次移动'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
protected={str(p.relative_to(ROOT)):sha(p) for base in ['scripts','tests','data','results'] for p in (ROOT/base).rglob('*') if p.is_file() and '__pycache__' not in str(p) and E not in p.parents}
(E/'protected_before.json').write_text(json.dumps(protected,ensure_ascii=False,indent=2)+'\n')
move={}
for p in (ROOT/'notes').rglob('*'):
 if not p.is_file():continue
 rel=str(p.relative_to(ROOT));sub=p.relative_to(ROOT/'notes')
 if sub.parts[0]=='学习附件':dest=Path('docs/附件')/Path(*sub.parts[1:])
 elif sub.parts[0]=='历史学习':dest=Path('docs/历史/学习材料')/Path(*sub.parts[1:])
 elif sub.parts[0]=='阶段报告':dest=Path('docs/历史/阶段报告')/Path(*sub.parts[1:])
 elif sub.parts[0]=='参考资料':dest=Path('docs/历史/参考资料')/Path(*sub.parts[1:])
 elif sub.name=='16-修复与学习指南.md':dest=Path('docs/参考/修复与测量口径.md')
 elif sub.name=='README.md':dest=Path('docs/历史/目录记录/notes-原索引.md')
 elif sub.name=='可解释性研究主线.md':dest=Path('docs/历史/交接记录/原研究目的索引-旧.md')
 else:dest=Path('docs/历史/目录记录')/sub
 move[rel]=str(dest)
for p in (ROOT/'review').rglob('*'):
 if not p.is_file():continue
 rel=str(p.relative_to(ROOT));sub=p.relative_to(ROOT/'review')
 groups={'history':'交接记录','历史审查':'审查记录','执行记录':'执行记录'}
 if sub.parts[0] in groups:dest=Path('docs/历史')/groups[sub.parts[0]]/Path(*sub.parts[1:])
 elif sub.name=='.DS_Store':dest=Path('docs/历史/目录记录/review.DS_Store')
 elif sub.name=='00-索引.md':dest=Path('docs/历史/目录记录/review-原索引.md')
 else:dest=Path('docs/历史/验收记录')/sub
 move[rel]=str(dest)
for p in (ROOT/'outputs').rglob('*'):
 if p.is_file():move[str(p.relative_to(ROOT))]=str(Path('docs/历史/交付副本')/p.relative_to(ROOT/'outputs'))
move['学习指南.md']='docs/历史/学习材料/体系化学习笔记-本轮整理前.md'
move['EXPERIMENT_LOG.md']='docs/历史/实验日志.md'
# HANDOFF保留短入口，完整长版作为历史快照；README也是可恢复的快照。
copies={'HANDOFF.md':'docs/历史/交接记录/HANDOFF-本轮整理前.md','README.md':'docs/历史/目录记录/README-本轮整理前.md'}
assert len(set(move.values())|set(copies.values()))==len(move)+len(copies)
for rel in [*move.values(),*copies.values()]:assert not (ROOT/rel).exists(),rel
all_docs={**move,**copies}
with zipfile.ZipFile(E/'before_documents.zip','w',zipfile.ZIP_DEFLATED) as z:
 for rel in all_docs:z.write(ROOT/rel,rel)
records=[]
for old,new in all_docs.items():
 p=ROOT/old;q=ROOT/new;q.parent.mkdir(parents=True,exist_ok=True)
 h=sha(p)
 if old in copies:shutil.copy2(p,q)
 else:shutil.move(str(p),str(q))
 records.append({'old':old,'new':new,'action':'snapshot' if old in copies else 'move','before_sha256':h})
# 更新搬迁文档的明确Markdown本地链接，链接以原文所在目录解析；证据/JSON/日志内容保持原样。
# 不把过时叙述改成新结论，原始字节同时保存在before_documents.zip。
link_changes=[]
def remap_target(old_path,target,new_path):
 if target.startswith(('https://','http://','mailto:','#','data:')):return target
 angle=target.startswith('<') and target.endswith('>');t=target[1:-1] if angle else target
 if ' "' in t:return target
 if '#' in t:t,frag=t.split('#',1);frag='#'+frag
 else:frag=''
 suffix=''
 m=re.search(r':\d+$',t)
 if m:suffix=m.group();t=t[:m.start()]
 orig=Path(t) if Path(t).is_absolute() else ROOT/Path(old_path).parent/t
 orig=Path(os.path.normpath(orig))
 try:rel=str(orig.relative_to(ROOT))
 except ValueError:return target
 dest=ROOT/move.get(rel,rel)
 if not dest.exists():return target
 result=str(dest) if Path(t).is_absolute() else os.path.relpath(dest,(ROOT/new_path).parent)
 result+=suffix+frag
 return '<'+result+'>' if angle else result
for r in records:
 q=ROOT/r['new']
 if q.suffix=='.md':
  text=q.read_text();new=re.sub(r'\]\(([^)]+)\)',lambda m:']('+remap_target(r['old'],m.group(1),r['new'])+')',text)
  if new!=text:q.write_text(new);link_changes.append(r['new'])
 r['after_sha256']=sha(q)
for base in ['notes','review','outputs']:
 p=ROOT/base
 for d in sorted([x for x in p.rglob('*') if x.is_dir()],key=lambda x:len(x.parts),reverse=True):d.rmdir()
 p.rmdir()
for rel,h in protected.items():assert sha(ROOT/rel)==h,rel
(E/'migration.json').write_text(json.dumps({'executed_at':datetime.datetime.now().astimezone().isoformat(),'records':records,'link_updated_files':link_changes,'protected_file_count':len(protected),'protected_files_unchanged':True,'original_bytes_archive':'before_documents.zip'},ensure_ascii=False,indent=2)+'\n')
print(f'重组完成：移动{len(move)}份文件，保存{len(copies)}份入口快照；{len(protected)}份既有代码、数据和结果哈希未变。')
