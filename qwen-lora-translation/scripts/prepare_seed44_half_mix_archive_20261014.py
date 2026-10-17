import csv
import json
from seed44_half_mix_20261014 import *


def main():
    assert read(QUEUE/'full500-independent-audit.json')['status']=='PASS';cfg=read(PROTOCOL);key=cfg['result_key']
    verify(read((REPORT/'training-side.jsonl').with_suffix('.complete.json'))['files'])
    allrows=[];cases=[];structures=[]
    for split in ['dev200','regression300']:
        rows=read(REPORT/f'{split}.comparison.json');allrows.extend({'split':split,**r} for r in rows)
        ranked=sorted(rows,key=lambda r:r['COMET'][key]-r['COMET']['Seed44_parent'])
        cases.extend({'split':split,**r} for r in ranked[:5]+ranked[-5:])
        structures.extend({'split':split,**r} for r in rows if r['checks'][key]['syntax_review_flags'] or r['checks'][key]['large_dynamic_repetition'])
    previous=read(ROOT/'reports/seed44-semantic-20261014/training-side-comparison.json')
    mixed={r['segment_id']:r for r in read_jsonl(REPORT/'training-side.jsonl')}
    side=[]
    for r in previous:
        x=mixed[r['segment_id']];assert x['source']==r['source'] and x['reference']==r['reference']
        side.append({**r,'full_DPO':r['new'],'half':x['raw_text'],'half_stop':x['stop_reason']})
    save(REPORT/'selected-cases.json',cases,exclusive=True);save(REPORT/'all-structural-candidates.json',structures,exclusive=True)
    save(REPORT/'training-side-comparison.json',side,exclusive=True)
    save(REPORT/'archive-data.json',{'key':key,'summaries':{s:read(REPORT/f'{s}.summary.json') for s in ['dev200','regression300']},
         'rows':allrows,'cases':cases,'structural_candidates':structures,'side':side},exclusive=True)
    with (REPORT/'500条半幅参数对照.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['数据集','词条ID','原文','参考','原Seed44','完整DPO','半幅参数版','DeepSeek01','原Seed44 COMET','完整DPO COMET','半幅 COMET','人工偏好','人工备注'])
        for r in allrows:w.writerow([r['split'],r['segment_id'],r['source'],r['reference'],r['translations']['Seed44_parent'],r['translations']['seed44_semantic61_dpo'],r['translations'][key],r['translations']['DS_01'],r['COMET']['Seed44_parent'],r['COMET']['seed44_semantic61_dpo'],r['COMET'][key],'',''])
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,3,figsize=(14,3),constrained_layout=True)
    for ax,m in zip(axes,['COMET','BLEU','chrF']):
        for y,split in enumerate(['dev200','regression300']):
            r=read(REPORT/f'{split}.summary.json')['contrasts'][m]['Seed44_parent'];d=r['delta'];lo,hi=r['ci95']
            ax.errorbar(d,y,xerr=[[d-lo],[hi-d]],fmt='o',capsize=3,color='#7C3AED')
        ax.axvline(0,color='#64748B',linestyle='--');ax.set_yticks([0,1],['Dev200','Exposed300']);ax.set_title(m+' change from Seed44');ax.grid(axis='x',alpha=.15)
    fig.savefig(REPORT/'paired-quality-deltas.png',dpi=160);fig.savefig(REPORT/'paired-quality-deltas.svg');plt.close(fig)
    print('FULL500_HALF_MIX_ARCHIVE_DATA_READY_READING_PENDING',flush=True)


if __name__=='__main__':main()
