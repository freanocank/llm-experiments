"""Interpret all fixed items/batches and prepare source-bound archive values."""
from pathlib import Path
import json,hashlib,datetime
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/ul-gradient-contribution-v3-20261009'
def read(p):return json.loads(p.read_text())
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def item(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
def main():
    assert not(OUT/'archive-data.json').exists()
    s=read(OUT/'summary.json');assert read(OUT/'independent-audit.json')['status']=='PASS'
    p=read(OUT/'plan.json');data=read(OUT/'inputs.json');byid={r['segment_id']:r for r in data['pairs']}
    masks={r['segment_id']:r for r in read(Path(p['masks']['path']))['rows']}
    labels=dict(zip(p['masked_segment_ids'],['凡人→人类','动态句→已经到来','性别→侍女','许可→没来得及']))
    notes=[
        '抑制项有可测贡献。单条0.1UL/DPO范数比为8.01%–27.17%，batch2为4.37%–24.11%，不能描述为完全不起作用。',
        '8个单条及10个批次的点积均正。余弦为0.052–0.268，未观察到相反梯度；它们也远非完全同向。',
        'batch2合成相对纯DPO偏转2.49°–13.02°。范数比或夹角不能直接换算翻译质量、修复概率或参数变化百分比。',
        '实际旧greedy复核仍为3保持、5未解决。四个抑制目标里侍女早已保持消失，另外三错仍在；不能把局部梯度方向当实际修复。',
        '这些是在G750和UL44两个固定参数点重新组合的批次，不是历史9/19/24/27/39步的梯度轨迹。',
        '方向导数只针对无穷小SGD方向，clip1按CPU float64含epsilon1e-6复算；没有Adam历史，也不代表实际下一步权重。',
        '原同图chosen/rejected logp18条全部差0；全26组×496梯度、完整词表UL及独立范数/双线性恒等核查通过，参数前后摘要一致。',
        '首版和独立进程版均因24GiB资源线停止，旧失败保留。v3另登记32GiB线；实际最高28.775688GiB，数值容差未放宽。',
        '26逻辑梯度组中2组复用v2完整记录，24组新算：17 DPO、7 UL；新算199.63秒。没有优化器更新、新训练曝光、译文、COMET或API。',
        '下一步优先核查原负例前缀与已存实际greedy前缀是否匹配；暂不提高alpha或加轮，不把前缀不同先认定为原因。']
    case_notes=[
        '原点单条抑制/DPO比20.75%，末点26.91%；对应两个批次为7.99%/11.12%和24.11%/19.71%。方向均正，但真实greedy仍把凡人缩为人类。',
        '单条比8.31%→13.40%，批次4.37%→10.11%；正余弦较弱。虽局部线性方向降低UL，实际仍在动态完整句后添加已经到来。',
        '单条比21.05%→27.17%，批次13.96%→19.35%；四例中贡献较大且方向正。实际已无侍女，但普通61早已做到，不能归功本轮UL。',
        '单条比8.01%→16.25%，批次7.08%→9.76%；方向正。实际许可条件仍被翻成没来得及，不能用这些概率梯度证明修复。']
    interpretation={'status':'ALL8_ITEMS_AND10_BATCHES_ACTUALLY_REVIEWED','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'headlines':notes,'case_notes':dict(zip(p['masked_segment_ids'],case_notes)),
        'decision':'NO_ALPHA_OR_EPOCH_INCREASE_BASED_ONLY_ON_THIS_DIAGNOSTIC',
        'next_hypothesis':'Inspect frozen original-negative versus existing greedy-prefix identity first; mismatch not yet measured or established causal.',
        'new_training':False,'human_gold':False}
    save(OUT/'interpretation.json',interpretation)
    plt.rcParams.update({'font.family':FontProperties(fname='/System/Library/Fonts/Supplemental/Arial Unicode.ttf').get_name(),'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    figures=[]
    for key,title,xticks in [('per_item','四个固定条目',[labels[sid] for sid in p['masked_segment_ids']]),('per_batch','五个原batch2组合（固定参数点重算）',[str(g['historic_step']) for g in p['groups']])]:
        fig,axes=plt.subplots(1,3,figsize=(14,4.7),layout='constrained');x=np.arange(len(xticks))
        for j,(metric,label,mult) in enumerate([('weighted_UL_to_DPO_norm','0.1UL / DPO 范数比（%）',100),('DPO_UL_cosine','DPO与UL余弦',1),('DPO_combined_angle_degrees','合成方向偏转（度）',1)]):
            ax=axes[j]
            for offset,(point,color) in zip([-.18,.18],[('G750','#2D5278'),('UL44','#B4872A')]):
                ys=[r[metric]*mult for r in s[key] if r['point']==point]
                bars=ax.bar(x+offset,ys,.34,label=point,color=color)
                ax.bar_label(bars,fmt='%.2f',fontsize=8,padding=3)
            ax.set_xticks(x,xticks,rotation=15 if key=='per_item' else 0,ha='right' if key=='per_item' else 'center')
            ax.set_title(label);ax.set_ylim(bottom=0);ax.margins(y=.22);ax.grid(axis='y',alpha=.18);ax.legend(fontsize=9)
        fig.suptitle(title+'\n仅原负例上下文下的固定参数点诊断；零更新，不是实际Adam轨迹或翻译质量',fontsize=12)
        for ext in ['png','svg']:
            path=OUT/(key+'.'+ext);fig.savefig(path,dpi=150);figures.append(item(path))
        plt.close(fig)
    save(OUT/'figure-source-manifest.json',{'sources':[item(OUT/'summary.json')],'figures':figures})
    rows=[]
    for scope,key in [('单条','per_item'),('批次','per_batch')]:
        for r in s[key]:
            label=labels[r['segment_id']] if scope=='单条' else str(r['historic_group_label'])+' · '+labels[r['masked_segment_id']]
            ids=r['segment_id'] if scope=='单条' else ', '.join(r['segment_ids'])
            rows.append([scope,r['point'],label,r['DPO_norm'],r['weighted_UL_norm'],r['weighted_UL_to_DPO_norm'],r['DPO_UL_cosine'],r['DPO_combined_angle_degrees'],r['UL_directional_derivative_negative_DPO'],r['UL_directional_derivative_negative_combined'],r['DPO_clip1_scale_float64'],r['combined_clip1_scale_float64'],ids,'',''])
    generation=ROOT/'reports/error-token-ul-greedy-diagnostic-v9-20261009/generated-candidates.jsonl'
    generated={r['segment_id']:r['raw_text'] for r in map(json.loads,generation.read_text().splitlines())}
    case_rows=[]
    for sid,note in zip(p['masked_segment_ids'],case_notes):
        pair=byid[sid];metrics=[next(r for r in s['per_item'] if r['segment_id']==sid and r['point']==point) for point in ['G750','UL44']]
        case_rows.append([labels[sid],pair['source'],pair['project_target'],pair['rejected_candidate'],masks[sid]['actual_overlapping_text'],metrics[0]['weighted_UL_to_DPO_norm'],metrics[1]['weighted_UL_to_DPO_norm'],note,'侍女缺失此前已保持' if sid==p['masked_segment_ids'][2] else '指定错误仍在','','',generated[sid]])
    chart_item=[['条目','G750','UL44']]+[[labels[sid]]+[next(r['weighted_UL_to_DPO_norm'] for r in s['per_item'] if r['segment_id']==sid and r['point']==point) for point in ['G750','UL44']] for sid in p['masked_segment_ids']]
    chart_batch=[['批次','G750','UL44']]+[[str(g['historic_step'])]+[next(r['DPO_UL_cosine'] for r in s['per_batch'] if r['historic_group_label']==g['historic_step'] and r['point']==point) for point in ['G750','UL44']] for g in p['groups']]
    sources=[item(OUT/f) for f in ['summary.json','independent-audit.json','execution-accounting.json','interpretation.json','plan.json','inputs.json','figure-source-manifest.json']]+[item(generation),item(Path(p['masks']['path']))]
    save(OUT/'archive-data.json',{'sources':sources,'result_headers':['范围','参数点','目标/原批次','DPO范数','0.1UL范数','范数比','梯度余弦','偏转角度','UL沿-DPO方向导数','UL沿-合成方向导数','纯DPO clip系数','合成clip系数','条目ID','我的判断','我的评价'],
        'rows':rows,'notes':notes,'case_headers':['错误目标','完整英文原文','项目原译','完整训练负例','实际抑制词元','G750范数比','UL44范数比','助手观察','实际greedy目标状态','我的判断','我的评价','已存UL44完整greedy'],
        'case_rows':case_rows,'chart_item':chart_item,'chart_batch':chart_batch,'manual_cells':44})
    print(json.dumps({'rows':len(rows),'cases':len(case_rows),'plots':2,'manual_cells':44}))
if __name__=='__main__':main()
