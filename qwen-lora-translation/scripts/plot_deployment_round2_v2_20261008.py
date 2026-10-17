"""Actual same53 objective comparison, with distinct objective loss scales."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import MaxNLocator, FormatStrFormatter
from deployment_round2_support_v2_20261008 import *


def main():
    assert not (REPORT/'figure-source-manifest.json').exists()
    assert read(REPORT / 'independent-audit.json')['status'] == 'PASS'
    cfg, summary = read(PROTOCOL), read(REPORT / 'summary.json')
    sources = [item(PROTOCOL), item(REPORT / 'summary.json')]
    figures = []
    plt.rcParams.update({'font.family': FontProperties(fname='/System/Library/Fonts/Supplemental/Arial Unicode.ttf').get_name(),
                         'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})
    styles = [('deployment53_dpo', '原53对DPO', '#2D5278'),
              ('deployment61_dpo', '原53加8对DPO', '#B4872A')]

    def export(fig, name):
        for ext in ['png', 'svg']:
            p = REPORT / f'deployment-round2-{name}.{ext}'
            fig.savefig(p, dpi=150)
            figures.append(item(p))
        plt.close(fig)

    fig, axes = plt.subplots(2, 3, figsize=(14, 8), layout='constrained')
    for ri, (split, label) in enumerate([('dev200', '开发200条'), ('regression300', '已暴露回归300条')]):
        d = summary['splits'][split]
        for ci, metric in enumerate(['COMET', 'BLEU', 'chrF']):
            ax = axes[ri, ci]
            for i, (key, text, color) in enumerate(styles):
                v = d['metrics'][metric][key]
                ax.plot(i, v, 'o', color=color, markersize=8)
                ax.annotate(f'{v:.5f}' if metric == 'COMET' else f'{v:.3f}', (i, v), xytext=(0, 10), textcoords='offset points', ha='center')
            ax.axhline(d['comparisons'][metric]['DeepSeek10_mean'], color='#555', linestyle='--', label='DeepSeek十轮均值')
            if d['metrics'][metric]['G_parent'] is not None:
                ax.axhline(d['metrics'][metric]['G_parent'], color='#888', linestyle=':', label='冻结G750起点')
            ax.set_xticks([0, 1], [s[1] for s in styles]); ax.set_xlim(-.5, 1.5)
            ax.margins(y=.3); ax.set_title(label + ' · ' + metric)
            ax.grid(axis='y', alpha=.18); ax.legend(fontsize=8)
    fig.suptitle('原53对完整保留、加8对新组错误：同G750与44更新88曝光\n分数轴放大；61对比53对，原译7961比7731、负例7788比7533 token，非等算力', fontsize=13)
    export(fig, 'scores')
    contrasts = [('deployment61_dpo_minus_deployment53_dpo', '61减原53DPO'),
                 ('deployment61_dpo_minus_G_parent', '61减G750'),
                 ('deployment61_dpo_minus_DeepSeek10', '61减DeepSeek')]
    fig, axes = plt.subplots(2, 2, figsize=(12, 7), layout='constrained')
    for ri, (split, label) in enumerate([('dev200', '开发200条'), ('regression300', '已暴露回归300条')]):
        for ci, metric in enumerate(['COMET', 'BLEU']):
            ax = axes[ri, ci]
            names = []
            for i, (key, text) in enumerate(contrasts):
                v = summary['splits'][split]['comparisons'][metric]['pairs'][key]
                names.append(text if v['ci95'] is not None else text + '（无法全文评分）')
                if v['ci95'] is not None:
                    ax.hlines(2-i, *v['ci95'], color='#2D5278'); ax.plot(v['delta'], 2-i, 'o', color='#B4872A')
            ax.axvline(0, color='#777', linestyle='--'); ax.set_yticks([2, 1, 0], names)
            ax.set_ylim(-.5, 2.5); ax.set_title(label); ax.set_xlabel(metric + '差值及95%描述区间')
            ax.grid(axis='x', alpha=.18); ax.xaxis.set_major_locator(MaxNLocator(5))
            if metric == 'COMET': ax.xaxis.set_major_formatter(FormatStrFormatter('%.3f'))
    fig.suptitle('分组配对重采样2000次，DeepSeek包含轮次波动\n开发与回归反复暴露，不是新的独立确认', fontsize=13)
    export(fig, 'intervals')
    fig, axes = plt.subplots(4, 2, figsize=(12, 12), layout='constrained')
    for ai, (run, label, color) in enumerate([(ROOT/cfg['paired_control']['run'], '原53DPO', '#2D5278'),
                                           (ROOT/cfg['arms']['dpo']['run'], '原53加8对', '#B4872A')]):
        steps = read_jsonl(run/'logs/train_steps.jsonl'); assert len(steps) == 44
        sources.append(item(run/'logs/train_steps.jsonl'))
        x = [r['step'] for r in steps]; loss = np.array([r['loss'] for r in steps])
        axes[0, ai].plot(x, loss, color=color, alpha=.2, linewidth=.6)
        axes[0, ai].plot(x, [np.mean(loss[max(0,i-8):i+1]) for i in range(44)], color=color, label=label)
        paths = [run/f'outputs/valid_step_{n:04}.json' for n in [0, 22, 44]]
        sources += [item(p) for p in paths]
        axes[1,0].plot([0,22,44], [read(p)['loss'] for p in paths], color=color, marker='o', label=label)
        axes[1,1].plot(x, [r['gradient_norm_before_clip'] for r in steps], color=color, label=label)
        axes[2,0].plot(x, np.cumsum([r['seconds'] for r in steps]), color=color, label=label)
        axes[2,1].plot(x, np.cumsum([r['chosen_tokens'] for r in steps]), color=color, label=label)
        axes[3,0].plot(x, [r['peak_metal_gb']*1e9/(1024**3) for r in steps], color=color, label=label+'含技术探针')
    axes[3,0].set_ylim(0,49); axes[3,0].axhline(48, color='#777', linestyle=':', label='物理48GiB')
    axes[3,1].axis('off'); axes[3,1].text(.02,.85,'两组均为DPO，beta=0.1。\n原53对字典不改，加入8对新组错误。\n数据53→61，分组24→32。\n\n监督token7731→7961。\n负例token7533→7788。\n原53曝光78次，新8曝光10次。\n训练样本顺序改变，loss曲线不可视作质量胜负。', va='top', fontsize=11)
    titles = ['原53 DPO损失', '原53加8对 DPO损失', '完整200条原生验证loss',
              '裁剪前梯度范数', '更新及辅助诊断累计秒', '累计原译监督token', '累计Metal峰值 GiB']
    for ax, title in zip(axes.flat, titles):
        ax.set_title(title); ax.set_xlabel('Adam更新步'); ax.grid(alpha=.18); ax.legend(fontsize=8)
    fig.suptitle('同G750／原53加8／LR1e-6／44更新88曝光\n固定44末点；22步仅诊断，样本与token开销不同', fontsize=13)
    export(fig, 'training')
    save(REPORT/'figure-source-manifest.json', {'status':'CREATED_AWAITING_VISUAL_INSPECTION',
         'sources':sources, 'figures':figures, 'generator':item(ROOT/'scripts/plot_deployment_round2_v2_20261008.py')}, exclusive=True)


if __name__ == '__main__':
    main()
