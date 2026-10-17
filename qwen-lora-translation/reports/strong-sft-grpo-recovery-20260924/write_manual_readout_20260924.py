import hashlib
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
now = datetime.now(timezone.utc)
stamp = now.strftime('%Y%m%dT%H%M%SZ')
summary_path = ROOT / 'reports/strong-sft-grpo-g-20260924/summary.json'
summary = json.loads(summary_path.read_text())
audit_path = OUT / 'manual-completed-G-audit-20260924T0814.json'
audit = json.loads(audit_path.read_text())
assert audit['status'] == 'PASS' and audit['selected_step'] == 250
repeated = json.loads((ROOT / 'reports/deepseek-repeat-scores-20260923/summary.json').read_text())
run = ROOT / 'runs/2026-09-24_sft_v2_rank16_low_lr_01'
steps = [json.loads(s) for s in (run / 'logs/train_steps.jsonl').read_text().splitlines()]
latest = steps[-1]
assert latest['step'] > 7590 and latest['step'] - 6928 == len(steps)
processes = subprocess.check_output(['ps', '-p', '23312,35924', '-o', 'pid=,etime=,pcpu=,command='], text=True)
assert 'run_sft_v2_low_lr_20260924.py' in processes
replay = json.loads((run / 'outputs/first_update_replay_check.json').read_text())
assert replay['status'] == 'PASS' and replay['adapter_tensors_exact'] and replay['adam_tensors_exact']
progress = {'utc': now.isoformat(), 'processes': processes, 'low_lr_total_step': latest['step'],
            'low_lr_new_updates': len(steps), 'low_lr_goal_new_updates': 3464,
            'low_lr_training_log_lines': len(steps), 'low_lr_peak_metal_GB': latest['peak_metal_gb'],
            'G_audit_sha256': hashlib.sha256(audit_path.read_bytes()).hexdigest(),
            'G_summary_sha256': hashlib.sha256(summary_path.read_bytes()).hexdigest(),
            'new_recurring_monitor': False, 'G_chart_and_excel_archive': 'PENDING'}
snapshot = OUT / f'manual-progress-{stamp}.json'
snapshot.write_text(json.dumps(progress, ensure_ascii=False, indent=2) + '\n')

metrics = summary['aggregate_metrics']
model_rows = [('较强 SFT', {m: metrics[m]['S'] for m in ('COMET', 'BLEU', 'chrF')}),
              ('较强 SFT 后 GRPO G（第250组）', {m: metrics[m]['G'] for m in ('COMET', 'BLEU', 'chrF')}),
              ('DeepSeek 十轮均值', {m: repeated['ten_round_statistics'][m]['mean'] for m in ('COMET', 'BLEU', 'chrF')})]
table = '\n'.join(f"| {name} | {scores['COMET']:.5f} | {scores['BLEU']:.3f} | {scores['chrF']:.3f} |" for name, scores in model_rows)
report = OUT / 'G完成结果与低学习率进展.md'
assert not report.exists()
report.write_text(f'''# G 组结果与续训进展

核查时间：{now.astimezone(ZoneInfo('Asia/Shanghai')).strftime('%Y-%m-%d %H:%M:%S')}，北京时间。

G 已完成 1003 组、4012 个候选的完整训练和评分。按训练前约定的最低验证 MetricX 选中第 250 组，然后完成同一 200 条开发验证的全文 COMET、BLEU、chrF。实际回读全部候选、分数、选点和清单哈希通过，未重新神经评分。

| 模型 | COMET | BLEU | chrF |
|---|---:|---:|---:|
{table}

G 相对起点 SFT 的 COMET 提高 0.00314，BLEU 下降 0.241。相对 DeepSeek 十轮均值，COMET 高 0.00255，BLEU 低 1.241。当前属于自动指标之间的取舍，尚未达到同一模型 COMET 和 BLEU 同时超过对照的目标。

配对分析使用原固定单轮 DeepSeek：G−DeepSeek 的 COMET 差为 0.00226，文本组自举 95% 描述区间为 [-0.00417, 0.00827]，仍跨零；G−SFT 区间也跨零。这是反复用于方案选择的开发集和单种子实验，不能当作独立测试或稳定整体领先的证据。原单轮 DeepSeek 与十轮均值不混为同一对照。

低学习率 SFT 已按原队列实际启动，本次核查新增 {len(steps)}/3464 步，累计 {latest['step']} 步。恢复验证 loss 及首次 adapter/Adam 更新回放逐项一致。仍从原 SFT 第 6928 步及 Adam 起跑，只改学习率至 1e-6；在累计 8660/10392 步比较完整200条结果。先完成这一组，不临时增大 rank、延长 G 或修改奖励。

训练进程仍在且日志持续增长，没有新增定时自动检测。G 的独立结果核验已完成，训练曲线和主 Excel 追加尚待留档；15:45 的汇报 ZIP 是冻结旧快照，不含本次新分数。最终 test/challenge 未使用。
''')

status_path = ROOT / 'status.json'
shutil.copyfile(status_path, OUT / f'status-before-manual-update-{stamp}.json')
status = json.loads(status_path.read_text())
status.update({'stage': 'G_COMPUTE_VERIFIED_ARCHIVE_PENDING_LOW_LR_SFT_RUNNING',
               'updated_utc': now.isoformat(), 'last_verified_utc': now.isoformat(),
               'automatic_evaluation': 'G_FULL_200_COMET_BLEU_CHRF_VERIFIED; LOW_LR_SFT_ENDPOINTS_PENDING'})
next_stage = status['sft_v2_next_stage_20260924']
next_stage.update({'GRPO': 'COMPLETE_FULL_200_SCORED_VERIFIED_ARCHIVE_PENDING',
                   'grpo_queue_pid': None, 'grpo_training_pid': None,
                   'grpo_groups_at_last_observation': 1003, 'G_last_manual_groups': 1003,
                   'last_manual_observation_utc': now.isoformat(),
                   'last_manual_observation': str(snapshot.relative_to(ROOT)),
                   'next_strategy': 'Finish authorized low-LR SFT from fixed SFT step6928; no additional trials queued'})
status['strategy_after_rank32'].update({'G_quality_scores': {m: metrics[m]['G'] for m in ('COMET', 'BLEU', 'chrF')},
                                      'G_selected_step': 250,
                                      'lower_LR_SFT_continuation': 'RUNNING_GPU_RESTORE_AND_REPLAY_VERIFIED'})
status['sft_v2_low_lr_20260924'].update({'stage': 'PROCESS_RUNNING', 'training_pid': 35924,
                                      'technical_GPU_preflight': 'PASS_RESTORE_LOSS_AND_EXACT_FIRST_UPDATE_REPLAY',
                                      'training': 'RUNNING', 'latest_total_step': latest['step'],
                                      'new_updates_completed': len(steps),
                                      'last_observation': str(snapshot.relative_to(ROOT))})
status_path.write_text(json.dumps(status, ensure_ascii=False, indent=2) + '\n')

with (ROOT / 'docs/13-持续训练与筛选记录.md').open('a') as f:
    f.write(f'''\n### 2026-09-24 G完整分数与低学习率实跑核查

- G已完成1003组/4012候选，预定最低MetricX仍选第250组；完整200条COMET 0.848824335、BLEU45.287948、chrF55.297098。本次实际重跑只读CPU审计，全文、全部候选、来源/产物SHA、选点与三指标复算通过，收据 `reports/strong-sft-grpo-recovery-20260924/manual-completed-G-audit-20260924T0814.json`。无神经重评分/API。
- 相比同起点SFT，COMET+0.003139、BLEU-0.240635；相对DeepSeek十轮均值，COMET+0.002550、BLEU-1.241083。与原固定单轮DeepSeek的COMET配对组区间[-0.004175,0.008270]仍跨零。不能把单项开发分数提高当作稳定整体超越。
- 低学习率队列已实际转入PID35924，原200条恢复loss差0、首次adapter/Adam回放差0。{now.isoformat()}核实新增{len(steps)}/3464步、累计{latest['step']}步且日志增长，原配置继续，不重启、不从G权重续训、不新增定时检测。
- 简明读数 `reports/strong-sft-grpo-recovery-20260924/G完成结果与低学习率进展.md`。G曲线与主Excel留档仍待完成；此前ZIP保留冻结，不覆盖。最终test/challenge未使用。\n''')
print(json.dumps({'readout': str(report), 'new_updates': len(steps), 'total_step': latest['step'],
                  'remaining_new_updates': 3464 - len(steps), 'G_metrics': {m: metrics[m]['G'] for m in metrics}}, ensure_ascii=False))
