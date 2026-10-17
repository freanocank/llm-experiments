"""Actual same61 objective comparison, with distinct objective loss scales."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import MaxNLocator, FormatStrFormatter
from ul_context_refresh_support_20261009 import *


def main():
    assert not (REPORT/'figure-source-manifest.json').exists()
    assert read(REPORT / 'independent-audit.json')['status'] == 'PASS'
    cfg, summary = read(PROTOCOL), read(REPORT / 'summary.json')
    sources = [item(PROTOCOL), item(REPORT / 'summary.json')]
    figures = []
    plt.rcParams.update({'font.family': FontProperties(fname='/System/Library/Fonts/Supplemental/Arial Unicode.ttf').get_name(),
                         'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})
    styles = [('error_token_ul61_dpo', '原上下文UL', '#2D5278'),
              ('ul_context_refresh61_dpo', '两处上下文刷新UL', '#B4872A')]

    def export(fig, name):
        for ext in ['png', 'svg']:
            p = REPORT / f'ul-context-refresh-{name}.{ext}'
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
    fig.suptitle('同61对DPO数据与88顺序：仅刷新两处独立UL条件全文\n44更新；6唯一错词token，7局部监督曝光；分数轴放大，非等算力', fontsize=13)
    export(fig, 'scores')
    contrasts = [('ul_context_refresh61_dpo_minus_error_token_ul61_dpo', '刷新UL减原UL'),
                 ('ul_context_refresh61_dpo_minus_G_parent', '刷新UL减G750'),
                 ('ul_context_refresh61_dpo_minus_DeepSeek10', '刷新UL减DeepSeek')]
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
    for ai, (run, label, color) in enumerate([(ROOT/read(PREREG)['primary_control']['run'], '原上下文UL', '#2D5278'),
                                           (ROOT/cfg['arms']['dpo']['run'], '两处刷新UL', '#B4872A')]):
        steps = read_jsonl(run/'logs/train_steps.jsonl'); assert len(steps) == 44
        sources.append(item(run/'logs/train_steps.jsonl'))
        x = [r['step'] for r in steps]; loss = np.array([r['dpo_loss'] for r in steps])
        axes[0, ai].plot(x, loss, color=color, alpha=.2, linewidth=.6)
        axes[0, ai].plot(x, [np.mean(loss[max(0,i-8):i+1]) for i in range(44)], color=color, label=label)
        paths = [run/f'outputs/valid_step_{n:04}.json' for n in [0, 22, 44]]
        sources += [item(p) for p in paths]
        axes[1,0].plot([0,22,44], [read(p)['loss'] for p in paths], color=color, marker='o', label=label)
        axes[1,1].plot(x, [r['gradient_norm_before_clip'] for r in steps], color=color, label=label)
        axes[2,0].plot(x, np.cumsum([r['seconds'] for r in steps]), color=color, label=label)
        axes[2,1].plot(x, np.cumsum([r['chosen_tokens'] for r in steps]), color=color, label=label)
        axes[3,0].plot(x, [r['peak_metal_gb']*1e9/(1024**3) for r in steps], color=color, label=label+'含技术探针')
    axes[0,0].set_ylim(0,.75); axes[0,1].set_ylim(0,.75)
    axes[3,0].set_ylim(0,49); axes[3,0].axhline(48, color='#777', linestyle=':', label='物理48GiB')
    focused=[r for r in steps if r['focus_tokens']]
    axes[3,1].plot([r['step'] for r in focused],[r['error_unlikelihood_average_over_batch'] for r in focused],marker='o',color='#B4872A',label='有局部项的更新；不同条目')
    titles = ['原上下文UL DPO分量', '刷新上下文UL DPO分量', '完整200条原生验证loss',
              '裁剪前梯度范数', '更新及辅助诊断累计秒', '累计原译监督token', '累计Metal峰值 GiB', '错词UL批均值（各步条目不同）']
    for ax, title in zip(axes.flat, titles):
        ax.set_title(title); ax.set_xlabel('Adam更新步'); ax.grid(alpha=.18); ax.legend(fontsize=8)
    fig.suptitle('同61对／G750／LR1e-6／44更新88曝光；22步只诊断\nDPO原译7961、负例7788不变；UL两次求导共刷新3262完整token／3252实际输入（原UL为3258／3248）；种子梯度丢弃', fontsize=13)
    export(fig, 'training')
    save(REPORT/'figure-source-manifest.json', {'status':'CREATED_AWAITING_VISUAL_INSPECTION',
         'sources':sources, 'figures':figures, 'generator':item(ROOT/'scripts/plot_ul_context_refresh_20261009.py')}, exclusive=True)


if __name__ == '__main__':
    main()
