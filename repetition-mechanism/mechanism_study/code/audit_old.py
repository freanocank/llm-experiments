"""Read-only audit. No model or tokenizer is loaded."""
import json
import shutil
from common import ROOT, PROJECT, OLD, audit_rows, digest, now, save_json, save_jsonl, load_jsonl

rows = load_jsonl(OLD)
assert len(rows) == 8
assert len({(r['variant'], r['term']) for r in rows}) == 8
for r in rows:
    assert len(r['trace']) == len(r['generated_token_ids'])
    assert [x['token_id'] for x in r['trace']] == r['generated_token_ids']
    assert not any(x in {151643,151645} for x in r['generated_token_ids'][:-1])
    assert (r['generated_token_ids'][-1] in {151643,151645}) == (r['stop_reason'] == 'eos')
snapshot = ROOT / 'frozen' / 'old_long_examples.jsonl'
if snapshot.exists():
    assert digest(snapshot) == digest(OLD)
else:
    shutil.copyfile(OLD, snapshot)
plan = PROJECT / 'results/article_longgen_20260918/plan.json'
target = ROOT / 'frozen' / 'source_model_plan.json'
if not target.exists():
    shutil.copyfile(plan, target)
else:
    assert digest(plan) == digest(target)
audit = audit_rows(rows)
save_jsonl(ROOT/'support/legacy/old_behavior_audit.jsonl', audit)
save_json(ROOT/'support/legacy/old_source_manifest.json', {'audited_utc': now(), 'source':str(OLD),
    'source_sha256':digest(OLD), 'snapshot_sha256':digest(snapshot),
    'model_plan_source':str(plan), 'model_plan_sha256':digest(plan), 'n':len(rows),
    'trace_ids_match':True, 'stop_consistency':True,
    'scope':'Historical 8-shot cases only, not the new 24-run batch.',
    'cycle_rule':'At least 3 exact consecutive token periods, period<=256; choose longest, shortest period, earliest start.'})
for r in audit:
    print(r['variant'], r['term'], r['stop_reason'], r['exact_cycle'])
