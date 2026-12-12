"""Check the original paper and complete archive without inference or third-party libraries."""
import hashlib,json,re,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]
repo=R.parents[2]
O=R/'outputs'
def read(n):return json.loads((O/n).read_bytes())
def rows(n):return [json.loads(s) for s in (O/n).read_text().splitlines()]
def verify():
    paper=(R/'paper.md').read_text()
    assert len(paper.split('<!-- page -->'))==20 and (O/'paper.pdf').read_bytes().startswith(b'%PDF-')
    guide=(O/'guide.md').read_text()
    assert re.findall(r'^\| (\d\d)　',guide,re.M)==[f'{n:02}' for n in range(1,16)]
    links=0
    for p in [*R.glob('*.md'),*O.glob('*.md')]:
        for link in re.findall(r'\]\(([^)]*)\)',p.read_text()):
            if link.startswith(('http:','https:','#')):continue
            assert (p.parent/link.split('#')[0]).is_file(),(p,link)
            links+=1
    print('PASS guides, 15 questions, 20 sections, local links',links)
    data={r['id']:r for r in rows('transfer.jsonl')+rows('checker_maps.jsonl')}
    assert len(data)==384
    for k,j in [('c00_0','c00_2'),('b00_01_0','b00_01_1')]:
        assert [data[i]['optimal'] for i in (k,j)]==['west','east']
        assert '\n'.join('     '+a+'         '+b for a,b in zip(data[k]['grid'],data[j]['grid'],strict=True)) in paper
    b=read('statistics_v2.json')
    for name,label in dict(raw='4B 原始提案',probe='冻结旧读出器',steer='加入读出方向',erase='删除读出分量',invert='反转读出分量',degree='比较两侧出口的可走邻格数').items():
        a=b['behavior'][name]
        assert f"| {label} | {a['center']['correct']} | {a['offset']['correct']} | {a['translation_change']} |" in paper
    assert min(v['holm'] for v in b['hypotheses'].values())>.05
    assert b['follows_probe']==256 and b['interventions']['erase']['clean_changes']==1
    assert read('checker_summary.json')['steer']['key']['both']==1
    for tag,d in read('order.json').items():
        assert d['default_disagreements']==0
        assert f"| {tag} | {d['invariant']} | {d['changed']} | {d['hits']} | {d['range'][0]}–{d['range'][1]} |" in paper
    assert len(rows('native.jsonl'))==256 and len(rows('checker_native.jsonl'))==128
    assert len(rows('wild_episodes.jsonl'))==56 and len(rows('tradeoff_runs.jsonl'))==112
    assert len(rows('memory_runs.jsonl'))+len(rows('memory_end_runs.jsonl'))==300
    assert len(rows('search_agent.jsonl'))==264 and len(rows('search_executed.jsonl'))==240
    assert len(rows('loop_calls.jsonl'))==64 and len(rows('loop_shift_calls.jsonl'))==16
    print('PASS paper examples, transfer and order rows, native and decision counts')
def archive():
    m=json.loads((R/'run-manifest.json').read_bytes())
    assert m['status']=='complete' and m['validation_status']=='passed'
    items=m['inputs']+m['outputs']
    seen=set()
    for record in items:
        p=repo/record['path']
        assert p not in seen and p.stat().st_size==record['bytes'],p
        with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==record['sha256'],p
        seen.add(p)
    assert all(p in seen for d in ('inputs','outputs','logs') for p in (R/d).iterdir() if p.is_file() and not p.name.startswith('.'))
    print('PASS manifest',len(items),'files')
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['draft'])
    verify()
    if not sys.argv[1:]:archive()
