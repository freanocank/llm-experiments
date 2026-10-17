"""Archive figures for the fixed-coverage half-learning-rate experiment."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from replay_lr_support_20260928 import ROOT, REPORT, PROTOCOL, read, read_jsonl, item, save


def main():
    audit = read(REPORT / 'independent-audit.json')
    assert audit['status'] == 'PASS'
    cfg, summary = read(PROTOCOL), read(REPORT / 'summary.json')
    sources = [item(PROTOCOL), item(REPORT / 'summary.json')]
    font = '/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
    plt.rcParams.update({'font.family': FontProperties(fname=font).get_name(),
                         'axes.spines.top': False, 'axes.spines.right': False, 'font.size': 10})
    styles = [('random_matched', '随机匹配', '#2D5278', 'o'),
              ('targeted', '复杂变量', '#B4872A', 's')]
    fig, axes = plt.subplots(2, 3, figsize=(14, 8), layout='constrained')
    for ri, (split, title) in enumerate([('dev200', '开发200条'), ('regression300', '暴露回归300条')]):
        d = summary['splits'][split]
        for ci, metric in enumerate(['COMET', 'BLEU', 'chrF']):
            a = axes[ri, ci]
            for arm, label, color, marker in styles:
                a.plot([0, 1], [d['metrics'][metric][arm + '_full_lr'], d['metrics'][metric][arm + '_half_lr']],
                       color=color, marker=marker, label=label)
            a.axhline(d['comparisons'][metric]['DeepSeek10_mean'], color='#555555', linestyle='--', label='DeepSeek十轮均值')
            a.set_xticks([0, 1], ['原学习率2.5e-6', '半学习率1.25e-6'])
            a.set_title(title + ' · ' + metric)
            a.set_ylabel(metric)
            a.set_xlim(-.15, 1.15)
            a.grid(axis='y', alpha=.18)
            a.legend(fontsize=8)
    fig.suptitle('固定256条与256次更新的学习率对照\n各抽样与自己的原学习率配对；点值来自完整人群，连线仅连接两个已测条件', fontsize=13)
    for ext in ['png', 'svg']:
        fig.savefig(REPORT / f'replay-lr-scores.{ext}', dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(12, 7), layout='constrained')
    for ri, (split, title) in enumerate([('dev200', '开发200条'), ('regression300', '暴露回归300条')]):
        for ci, metric in enumerate(['COMET', 'BLEU']):
            a = axes[ri, ci]
            labels = []
            for i, (arm, label, color, marker) in enumerate(styles):
                for j, control in enumerate([arm + '_full_lr', 'DeepSeek10']):
                    y = 3 - (i * 2 + j)
                    v = summary['splits'][split]['comparisons'][metric]['pairs'][arm + '_half_lr_minus_' + control]
                    lo, hi = v['ci95']
                    a.errorbar(v['delta'], y, xerr=[[v['delta'] - lo], [hi - v['delta']]],
                               color=color, marker=marker, capsize=3, linestyle='none')
                    labels.append(label + ('减原学习率' if j == 0 else '减DeepSeek'))
            a.axvline(0, color='#555555', linestyle='--')
            a.set_yticks([3, 2, 1, 0], labels)
            a.set_xlabel(metric + '差值（半学习率−对照）')
            a.set_title(title)
            a.grid(axis='x', alpha=.18)
    fig.suptitle('差值及95%描述性区间\n文本分组配对重采样2000次，DeepSeek比较含API轮次波动；重复探索，不构成独立确认', fontsize=13)
    for ext in ['png', 'svg']:
        fig.savefig(REPORT / f'replay-lr-intervals.{ext}', dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(12, 7.5), layout='constrained')
    for arm, label, color, marker in styles:
        run = ROOT / cfg['arms'][arm]['run']
        old = ROOT / cfg['arms'][arm]['original_run']
        logs = read_jsonl(run / 'logs/train_steps.jsonl')
        assert len(logs) == 256
        sources.append(item(run / 'logs/train_steps.jsonl'))
        x = [r['step'] for r in logs]
        loss, tokens = np.array([r['loss'] for r in logs]), np.array([r['supervised_tokens'] for r in logs])
        smooth = [np.average(loss[max(0, i-31):i+1], weights=tokens[max(0, i-31):i+1]) for i in range(256)]
        axes[0, 0].plot(x, loss, color=color, alpha=.12, linewidth=.7)
        axes[0, 0].plot(x, smooth, color=color, label=label)
        for location, name, ls in [(run, '半学习率', '-'), (old, '原学习率', '--')]:
            paths = [location / f'outputs/valid_step_{s:04}.json' for s in [0, 128, 256]]
            sources.extend(item(p) for p in paths)
            axes[0, 1].plot([0, 128, 256], [read(p)['loss'] for p in paths], color=color, marker=marker,
                            linestyle=ls, label=label + name)
        axes[1, 0].plot(x, [r['gradient_norm_before_clip'] for r in logs], color=color, label=label, alpha=.85)
        axes[1, 1].plot(x, [r['peak_metal_gb'] for r in logs], color=color, label=label)
    for a, title, unit in [(axes[0, 0], '训练损失：原始值与32步监督token加权均值', '交叉熵'),
                            (axes[0, 1], '开发200条验证损失', '交叉熵'),
                            (axes[1, 0], '裁剪前梯度范数', '范数'),
                            (axes[1, 1], '累计Metal内存峰值', '十进制GB')]:
        a.set_title(title)
        a.set_xlabel('回放更新步数')
        a.set_ylabel(unit)
        a.grid(axis='y', alpha=.18)
        a.legend(fontsize=8)
    axes[0, 1].set_xticks([0, 128, 256])
    fig.suptitle('半学习率两组完整256步训练记录\n两组各13616监督token；训练样本不同，训练loss高低不能直接当作质量排名', fontsize=13)
    for ext in ['png', 'svg']:
        fig.savefig(REPORT / f'replay-lr-training.{ext}', dpi=160)
    plt.close(fig)
    save(REPORT / 'figure-source.json', {'sources': sources, 'font': font,
         'figures': [item(REPORT / f'replay-lr-{name}.{ext}') for name in ['scores', 'intervals', 'training'] for ext in ['png', 'svg']],
         'scope': 'exploratory development and exposed regression, full populations'}, exclusive=True)
    print('Three figures generated; visual review pending.')


if __name__ == '__main__':
    main()
