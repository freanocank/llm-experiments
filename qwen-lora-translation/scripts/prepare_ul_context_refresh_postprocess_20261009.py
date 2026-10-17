"""Bind independent postprocessing to the new run without editing frozen science."""
import ast
from pathlib import Path
from ul_context_refresh_support_20261009 import *


def main():
    check_frozen()
    out = ROOT/'reports/ul-context-refresh-greedy-diagnostic-20261009'
    out.mkdir(exist_ok=False)
    copies = []

    def write(old, new, changes):
        source = ROOT/'scripts'/old
        target = ROOT/'scripts'/new
        assert not target.exists()
        text = source.read_text()
        text = text.replace('error_token_ul_support_v9_20261009', 'ul_context_refresh_support_20261009')
        for before, after in changes:
            assert before in text, (new, before)
            text = text.replace(before, after)
        ast.parse(text)
        target.write_text(text)
        copies.append({'source': item(source), 'new': item(target)})
        return target

    runner = write('diagnose_error_token_ul_greedy_v9_20261009.py', 'diagnose_ul_context_refresh_greedy_20261009.py', [
        ('error-token-ul-greedy-diagnostic-v9-20261009', 'ul-context-refresh-greedy-diagnostic-20261009'),
        ('reports/error-token-ul-v9-20261009', 'reports/ul-context-refresh-20261009'),
        ('2026-10-09_error_token_ul_dpo_v9_01', '2026-10-09_ul_context_refresh_dpo_01'),
        ('"arm":"error_token_ul61_dpo"', '"arm":"ul_context_refresh61_dpo"'),
    ])
    auditor = write('audit_error_token_ul_greedy_v9_20261009.py', 'audit_ul_context_refresh_greedy_20261009.py', [
        ('error-token-ul-greedy-diagnostic-v9-20261009', 'ul-context-refresh-greedy-diagnostic-20261009'),
        ("('span_anchor61_dpo', 'error-span-anchor-greedy-diagnostic-20261009')", "('span_anchor61_dpo', 'error-span-anchor-greedy-diagnostic-20261009'),\n                        ('error_token_ul61_dpo', 'error-token-ul-greedy-diagnostic-v9-20261009')"),
        ("row['arm'] == 'error_token_ul61_dpo'", "row['arm'] == 'ul_context_refresh61_dpo'"),
        ("text.append('error_token_ul61_dpo: '", "text.append('ul_context_refresh61_dpo: '"),
    ])
    cases = write('prepare_error_token_ul_cases_v9_20261009.py', 'prepare_ul_context_refresh_cases_20261009.py', [
        ('fixed_previous57_case:', 'fixed_previous61_case:'),
        ('all57 prior fixed cases', 'all61 prior fixed cases'),
        ("r['COMET']['error_token_ul61_dpo'] - r['COMET']['deployment61_dpo']", "r['COMET']['ul_context_refresh61_dpo'] - r['COMET']['error_token_ul61_dpo']"),
        ('error_token_ul61_minus_uniform61DPO', 'refreshed_context_minus_original_context_UL'),
        ("r['checks']['error_token_ul61_dpo']", "r['checks']['ul_context_refresh61_dpo']"),
        ("r['literal_checks']['error_token_ul61_dpo']", "r['literal_checks']['ul_context_refresh61_dpo']"),
        ('all_error_token_ul61_structural_candidates', 'all_refreshed_UL_structural_candidates'),
        ("['deployment61_dpo', 'span_anchor61_dpo', 'error_token_ul61_dpo']", "['deployment61_dpo', 'error_token_ul61_dpo', 'ul_context_refresh61_dpo']"),
    ])
    plot = write('plot_error_token_ul_v9_20261009.py', 'plot_ul_context_refresh_20261009.py', [
        ("('deployment61_dpo', '普通61对DPO'", "('error_token_ul61_dpo', '原上下文UL'"),
        ("('error_token_ul61_dpo', '错词抑制61对DPO'", "('ul_context_refresh61_dpo', '两处上下文刷新UL'"),
        ("f'error-token-ul-{name}.{ext}'", "f'ul-context-refresh-{name}.{ext}'"),
        ('同61对完整数据与88顺序：增加alpha0.1真实负例错词抑制', '同61对DPO数据与88顺序：仅刷新两处独立UL条件全文'),
        ("'error_token_ul61_dpo_minus_deployment61_dpo', '错词抑制减普通61'", "'ul_context_refresh61_dpo_minus_error_token_ul61_dpo', '刷新UL减原UL'"),
        ("'error_token_ul61_dpo_minus_G_parent', '错词抑制减G750'", "'ul_context_refresh61_dpo_minus_G_parent', '刷新UL减G750'"),
        ("'error_token_ul61_dpo_minus_DeepSeek10', '错词抑制减DeepSeek'", "'ul_context_refresh61_dpo_minus_DeepSeek10', '刷新UL减DeepSeek'"),
        ("ROOT/cfg['paired_control']['run'], '普通61对'", "ROOT/read(PREREG)['primary_control']['run'], '原上下文UL'"),
        ("ROOT/cfg['arms']['dpo']['run'], '错词抑制61对'", "ROOT/cfg['arms']['dpo']['run'], '两处刷新UL'"),
        ("r['dpo_loss'] if ai else r['loss']", "r['dpo_loss']"),
        ("'普通61对DPO损失', '错词抑制61对 DPO分量'", "'原上下文UL DPO分量', '刷新上下文UL DPO分量'"),
        ('3258完整token／3248实际输入', '刷新3262完整token／3252实际输入（原UL为3258／3248）'),
        ('plot_error_token_ul_v9_20261009.py', 'plot_ul_context_refresh_20261009.py'),
    ])
    plan = read(ROOT/'reports/error-token-ul-greedy-diagnostic-v9-20261009/plan.json')
    old_inputs = list(plan['inputs'])
    new_inputs = [item(p) for p in [runner, auditor, PREREG, PROTOCOL,
        ROOT/'reports/error-token-ul-greedy-diagnostic-v9-20261009/generated-candidates.jsonl']]
    plan.update(utc=utc(), status='REGISTERED_BEFORE_NEW_QUALITY_GENERATION',
        status_at_registration='CURRENT_TECHNICAL_PROBES_NO_NEW_QUALITY_GENERATION',
        adapter=str(endpoint_path()), arm='ul_context_refresh61_dpo',
        review_rule='Read all27 source/project reference/new endpoint/original-contextUL and ordinary61. Include original8 targets, two refreshed contexts, same-prefix persistent error, absent-control and alternate errors. No independent accuracy claim.',
        hypothesis='Check whether two real auxiliary-context replacements alter actual full greedy output without changing DPO61 or alpha; no causal claim from prefix mismatch alone.',
        inputs=old_inputs+new_inputs, read_all_source_reference_outputs=False)
    verify(plan['inputs'])
    save(out/'plan.json', plan, exclusive=True)
    save(QUEUE/'postprocess-plan.json', {
        'utc': utc(), 'status':'PREPARED_NOT_EXECUTED',
        'fixed_previous_eval_cases':item(OLD_REPORT/'selected-cases.json'),
        'policy':'All61 earlier cases plus top2 gain/drop per split versus originalUL and allnew structural flags; full-text review required.',
        'same27_diagnostic_plan':item(out/'plan.json'),
        'programs': copies,
        'new_GPU_runs':0, 'new_translations':0, 'new_scoring_calls':0,
        'sequence':'Wait for finite science queue exit and full500 independent PASS; then cases, serial27 greedy, independent tokenizer audit, actual full reviews, plots, actual visual check, archive.',
        'workbook_builder':'NOT_IMPLEMENTED_FOR_THIS_TRIAL',
        'scope':'No active/frozen science program changed. No additional training or endpoint selection.'
    }, exclusive=True)
    print('POSTPROCESS_PREPARED_NOT_EXECUTED')


if __name__ == '__main__':
    main()
