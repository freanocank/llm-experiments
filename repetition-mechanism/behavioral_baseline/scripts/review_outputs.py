"""Show every distinct output segment without printing long identical cycles."""
from pathlib import Path
import json
from transformers import AutoTokenizer

ROOT=Path(__file__).resolve().parents[1]


def main():
    exp=ROOT/'experiment'
    plan=json.loads((exp/'plan.json').read_text())
    metrics=json.loads((exp/'metrics.json').read_text())['metrics']
    rows={r['record_id']:r for r in [json.loads(x) for x in (exp/'observations.jsonl').read_text().splitlines()]}
    tok=AutoTokenizer.from_pretrained(plan['models']['base']['model_path'],local_files_only=True)
    out=['# 完整输出的重复段压缩审读',
         '用于作者侧审读；不是原始输出。每条严格重复的完整 token 区间按“前段＋循环单元×次数＋后段”展示。未检出的记录显示全文。原始可见全文及 token 序列另外保留。特殊 token 和字节边界以原记录为准。']
    for m in metrics:
        r=rows[m['record_id']]
        out.append('## '+m['record_id'])
        loop=m['exact_loop']
        ids=r['generated_token_ids']
        if loop['detected']:
            a=loop['longest']; start=a['start_token_0based']; period=a['period_tokens']; end=a['end_token_exclusive']
            unit=ids[start:start+period]
            assert ids[:start]+unit*a['complete_repeats']+ids[end:]==ids
            out += ['前段：','```text\n'+tok.decode(ids[:start],skip_special_tokens=False)+'\n```',
                f"循环单元：相邻重复 {a['complete_repeats']} 次（单元 {period} token）",'```text\n'+tok.decode(unit,skip_special_tokens=False)+'\n```',
                '后段：','```text\n'+tok.decode(ids[end:],skip_special_tokens=False)+'\n```']
        else:
            out.append('```text\n'+r['gen']+'\n```')
    path=ROOT/'analysis/output_review.md'
    path.write_text('\n\n'.join(out)+'\n')
    print(path)


if __name__=='__main__':
    main()
