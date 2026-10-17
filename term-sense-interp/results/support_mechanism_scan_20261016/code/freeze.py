"""Exploratory follow-up selected after, and bound to, the complete first batch."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
FIRST=ROOT/'results/support_mechanism_20261016'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    frozen=HERE/'frozen'
    frozen.mkdir(exist_ok=False)
    previous=json.loads((FIRST/'frozen/design.json').read_text())
    observed=[json.loads(x) for x in (FIRST/'frozen/observations.jsonl').read_text().splitlines()]
    observations=[r for r in observed if r['record_id'] in ['factorial_0000','factorial_1111']]
    sites=[dict(block=b,component=c) for b in range(1,26) for c in ['attn','mlp']]
    sites += [dict(block=b,component='resid') for b in range(1,25)]
    patches=[]
    for index,site in enumerate(sites):
        for kind in ['forward','reverse','self','random']:
            patches.append(dict(record_id=f"patch_b{site['block']:02d}_{site['component']}_{kind}",
                family='patch',kind=kind,target_record_id='factorial_1111' if kind=='reverse' else 'factorial_0000',
                source_record_id='factorial_0000' if kind in ['reverse','self'] else 'factorial_1111',
                seed=2026102600+index,**site))
    assert len(sites)==74 and len(patches)==296
    for name,records in [('observations',observations),('patches',patches)]:
        (frozen/f'{name}.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records))
    bindings=['frozen/design.json','runs/qwen7b_base_plain/records.jsonl',
              'runs/qwen7b_base_plain/tensors/factorial_0000.pt',
              'runs/qwen7b_base_plain/tensors/factorial_1111.pt',
              'analysis/summary.json','code/run.py','evidence/independent_verification.json']
    design=dict(schema='support-mechanism-scan-20261016-v1',frozen_utc=datetime.now(timezone.utc).isoformat(),
        authorization=previous['authorization'],model=previous['model'],dtype=previous['dtype'],
        device=previous['device'],max_new_tokens=previous['max_new_tokens'],
        rationale='完整首轮中后段六个单模块正向替换未改变支持首词；25整残差可翻转；描述投影24MLP差异较大。向前补全矩阵以检验局部作用，不只选24层。',
        study_type='根据首轮结果选择范围的探索性后续，非独立样本确认。',
        observation_units=2,patch_units=296,generation_units=298,separate_technical_prefills=0,
        positions='只替换prefill最后token；1起算block；attn/MLP均在残差相加之前。',
        scope='第1–25层attn/MLP，第1–24层整残差；首轮已有第26–28层attn/MLP与25层残差，合并为81站点。',
        controls='每站点两个方向；自替换和一个等距离随机方向均作用于日常示例目标。',
        primary_outcomes=['实际首token与首行','logit(辅助)-logit(支持)'],
        checks=dict(expected_unique_keys=298,baseline_exact_first_batch=True,self_patch_exact=True,
                    random_distance_ratio=[.95,1.05],intervention_hook_calls=1),
        first_batch_sha256={name:sha(FIRST/name) for name in bindings},
        data_sha256={p.name:sha(p) for p in frozen.glob('*.jsonl')},
        code_sha256={p.name:sha(p) for p in (HERE/'code').glob('*.py')},
        limitations=previous['limitations']+['扫描结论均限于同一对prompt；相邻层和模块作用相互依赖。'])
    (frozen/'design.json').write_text(json.dumps(design,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(sites=len(sites),generations=298),ensure_ascii=False))


if __name__=='__main__':
    main()
