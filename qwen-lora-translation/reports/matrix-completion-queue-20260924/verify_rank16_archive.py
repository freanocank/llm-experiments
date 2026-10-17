"""Independent read-back checks. No generation, neural scoring or training."""
from pathlib import Path
import datetime
import hashlib
import json
import math
import numpy as np
from sacrebleu.metrics import BLEU, CHRF
from transformers import AutoTokenizer

QUEUE = Path(__file__).resolve().parent
ROOT = QUEUE.parents[1]
RUN = ROOT / 'runs/2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01'
REPORT = ROOT / 'reports/sft-v2-rank16-resumed-20260924'
CONTROL = ROOT / 'reports/sft-expanded-expanded_depth32_lore_ui-20260923'
PAIRED = ROOT / 'reports/sft-v2-rank16-vs-rank8-20260924'

def read(p):
    return json.loads(p.read_text())

def lines(p):
    return [json.loads(x) for x in p.read_text().splitlines()]

def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

checked = []
def verify(p, expected):
    actual = sha(p)
    assert actual == expected, str(p)
    checked.append({'path': str(p.relative_to(ROOT)), 'sha256': actual})

resume = read(ROOT / 'configs/resume_rank16_20260924.json')
parent = ROOT / resume['parent_run']
for item in resume['files']:
    verify(ROOT / item['path'], item['sha256'])
plan = read(QUEUE / 'plan.json')
for name, expected in plan['script_sha256'].items():
    verify(ROOT / 'scripts' / name, expected)
verify(ROOT / 'configs/resume_rank16_20260924.json', plan['resume_plan_sha256'])
manifest = read(RUN / 'run-manifest.json')
assert manifest['status'] == 'complete'
for item in manifest['inputs'] + manifest['outputs']:
    verify(ROOT.parent / item['path'], item['sha256'])
for report, name in ((REPORT, 'analysis-manifest.json'), (CONTROL, 'analysis-manifest.json'), (PAIRED, 'manifest.json')):
    for item in read(report / name)['files']:
        verify(report / item['path'], item['sha256'])

result = read(RUN / 'outputs/result.json')
config = read(RUN / 'inputs/config.json')
train = lines(RUN / 'logs/train_steps.jsonl')
assert len(train) == result['steps'] == 6928
assert [r['step'] for r in train] == list(range(1, 6929))
assert [r['segment_id'] for r in train] == read(RUN / 'inputs/training_order.json')['ids']
assert len({r['segment_id'] for r in train}) == 6928
assert all(math.isfinite(r['loss']) and math.isfinite(r['gradient_norm_before_clip']) for r in train)
assert sum(r['supervised_tokens'] for r in train) == result['supervised_tokens_seen'] == 193092
assert math.isclose(sum(r['loss'] * r['supervised_tokens'] for r in train) / 193092,
                    result['training_token_weighted_loss'], abs_tol=1e-12)
old_train = lines(parent / 'logs/train_steps.jsonl')
assert train[:2000] == old_train[:2000]
assert all(train[i]['loss'] == old_train[i]['loss'] and
           train[i]['gradient_norm_before_clip'] == old_train[i]['gradient_norm_before_clip']
           for i in range(2000, 2321))
restore = read(RUN / 'outputs/resume_check.json')
overlap = read(RUN / 'outputs/resume_overlap_audit.json')
assert restore['status'] == 'PASS' and restore['adam_step'] == 2000 and restore['absolute_difference'] == 0
assert overlap['status'] == 'PASS' and len(overlap['checks']) == 321
assert all(x['loss_difference'] == x['gradient_difference'] == 0 for x in overlap['checks'])
verify(ROOT / config['dataset'] / 'manifest.json', config['dataset_manifest_sha256'])
for item in read(ROOT / config['dataset'] / 'manifest.json')['files']:
    verify(ROOT / config['dataset'] / item['path'], item['sha256'])

canonical = lines(ROOT / 'data/prepared/ek2-real-v0.1/canonical/valid.jsonl')
validation = []
assert [c['step'] for c in result['checkpoints']] == config['validation_steps']
for c in result['checkpoints']:
    v = read(RUN / f"outputs/valid_step_{c['step']:04d}.json")
    assert [x['segment_id'] for x in v['rows']] == [x['segment_id'] for x in canonical]
    recomputed = sum(x['loss'] * x['target_tokens'] for x in v['rows']) / sum(x['target_tokens'] for x in v['rows'])
    assert abs(recomputed - v['loss']) < 1e-12 and c['loss'] == v['loss']
    for file, key in [('adapters.safetensors', 'sha256'), ('optimizer.safetensors', 'optimizer_sha256')]:
        verify(ROOT / c['path'] / file, c[key])
    validation.append({'step': c['step'], 'loss': c['loss']})
selected = min(result['checkpoints'], key=lambda c: (c['loss'], c['step']))
assert selected['step'] == result['selected_step'] == 6928
assert selected['path'] == result['selected_adapter']

summary = read(REPORT / 'summary.json')
paired = read(PAIRED / 'summary.json')
rows = read(REPORT / 'comparison.local.json')
control_rows = read(CONTROL / 'comparison.local.json')
paired_rows = read(PAIRED / 'comparison.local.json')
arm, control_arm = paired['candidate_arm'], paired['control_arm']
raw = lines(RUN / 'outputs/translations.local.jsonl')
scores = read(REPORT / (arm + '_scores.local.json'))
assert len(rows) == len(raw) == len(scores) == len(paired_rows) == 200
assert len({r['group_id'] for r in rows}) == 21
assert result == summary['results'][arm]
verify(RUN / 'run-manifest.json', summary['sources'][arm]['manifest_sha256'])
for rel, expected in paired['sources'].items():
    verify(ROOT / rel, expected)
control_run = ROOT / read(CONTROL / 'summary.json')['sources'][control_arm]['run']
control_config = read(control_run / 'inputs/config.json')
for key in ('model','base_sha256','dataset','dataset_manifest_sha256','train_count','supervised_tokens',
            'validation_steps','checkpoint_selection','epochs','batch_size','seed','last_blocks',
            'lora_direct_scale','dropout','optimizer','lr_schedule','gradient_clip_norm',
            'max_sequence_tokens','truncation','same_prompt_and_validation','learning_rate','initialization'):
    assert control_config[key] == config[key], key
assert (control_config['rank'], config['rank']) == (8, 16)
for name in ('training_order.json','matched_control.json','runtime_source_manifest.json'):
    assert sha(control_run / 'inputs' / name) == sha(RUN / 'inputs' / name)
tokenizer = AutoTokenizer.from_pretrained(str(Path.home() / 'Models/metrics/xlm-roberta-large-tokenizer'), local_files_only=True)
token_lengths = []
for a, b, c, d, original, reference in zip(rows, raw, scores, paired_rows, control_rows, canonical):
    assert (a['segment_id'],a['group_id'],a['source'],a['reference']) == (
        reference['segment_id'],reference['leakage_group_id'],reference['source'],reference['target'])
    assert b == {k:v for k,v in c.items() if k != 'COMET'}
    assert b['segment_id'] == a['segment_id'] == original['segment_id'] == d['segment_id']
    assert a[arm] == d['candidate'] == b['raw_text'].strip()
    assert a[arm + '_COMET'] == d['candidate_COMET'] == c['COMET']
    assert d['control'] == original[control_arm] and d['control_COMET'] == original[control_arm + '_COMET']
    assert all(d[k] == original[k] == a[k] for k in ('source','reference','group_id','deepseek','deepseek_COMET'))
    assert b['stop_reason'] == 'eos' and b['raw_text'].strip() and math.isfinite(c['COMET'])
    lens = {k:len(tokenizer.encode(text, add_special_tokens=True, truncation=False))
            for k,text in [('src',a['source']),('ref',a['reference']),('mt',a[arm])]}
    assert max(lens.values()) <= 512
    token_lengths.append({'segment_id':a['segment_id'], **lens})

metrics = {'BLEU':BLEU(tokenize='zh', smooth_method='exp', effective_order=False),
           'chrF':CHRF(char_order=6, word_order=0, beta=2)}
refs = [r['reference'] for r in paired_rows]
aggregate = {'COMET':{k:float(np.mean([r[k + '_COMET'] for r in paired_rows])) for k in ('control','candidate','deepseek')}}
for name, metric in metrics.items():
    aggregate[name] = {k:metric.corpus_score([r[k] for r in paired_rows], [refs]).score for k in ('control','candidate','deepseek')}
for metric, values in aggregate.items():
    for arm, value in values.items():
        assert abs(value-paired['aggregate_metrics'][metric][arm]) < 1e-10
boot = read(PAIRED / 'bootstrap_deltas.json')
groups = [[i for i,r in enumerate(paired_rows) if r['group_id'] == g] for g in sorted({r['group_id'] for r in paired_rows})]
draws = np.random.default_rng(42).integers(0,21,size=(2000,21))
for contrast, values in paired['contrasts'].items():
    other = contrast.removeprefix('candidate_minus_')
    for metric, value in values.items():
        assert len(boot[contrast][metric]) == 2000 and np.isfinite(boot[contrast][metric]).all()
        assert abs(value['delta']-(aggregate[metric]['candidate']-aggregate[metric][other])) < 1e-10
        assert np.allclose(np.quantile(boot[contrast][metric],[.025,.975]),value['paired_group_bootstrap_95_percent'],atol=1e-12)
    for index in (0,17,1999):
        ids = [i for group in draws[index] for i in groups[group]]
        values = {'COMET':float(np.mean([paired_rows[i]['candidate_COMET']-paired_rows[i][other+'_COMET'] for i in ids]))}
        for name, metric in metrics.items():
            ref = [[refs[i] for i in ids]]
            values[name] = metric.corpus_score([paired_rows[i]['candidate'] for i in ids],ref).score - metric.corpus_score([paired_rows[i][other] for i in ids],ref).score
        for name,value in values.items():
            assert abs(value-boot[contrast][name][index]) < 1e-10
audit = {'status':'PASS','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
         'run_manifest_sha256':sha(RUN/'run-manifest.json'),
         'report_manifest_sha256':sha(REPORT/'analysis-manifest.json'),
         'paired_manifest_sha256':sha(PAIRED/'manifest.json'),
         'steps':6928,'supervised_tokens':193092,'overlap_updates_exact':321,
         'selected_step':6928,'validation':validation,'full_records_scored':200,
         'aggregate_metrics':aggregate,'full_text_token_lengths':token_lengths,'verified_files':checked,
         'neural_rescoring_performed':False,'test_challenge':'NOT_USED'}
(QUEUE/'rank16-independent-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in audit.items() if k not in ('verified_files','full_text_token_lengths')},ensure_ascii=False))
