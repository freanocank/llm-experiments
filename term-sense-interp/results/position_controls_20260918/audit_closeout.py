from __future__ import annotations

import hashlib
import json
import math
import re
import statistics
import tomllib
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]


def read(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    findings=json.loads((OUT/'findings.json').read_text())
    validation=json.loads((OUT/'validation.json').read_text())
    assert validation['passed'] and validation['complete']
    patches=read(OUT/'runs/qwen7b_base_plain/patches.jsonl')
    terms=sorted({r['term'] for r in patches})
    grouped=defaultdict(list)
    for r in patches:grouped[r['block'],r['position_name'],r['patch']['kind']].append(r)
    means={}
    for key,rows in grouped.items():
        expected={'self':20,'same_daily':20,'same_game':40,'cross_game':80,'random':80}[key[2]]
        assert len(rows)==expected and len({r['term'] for r in rows})==20
        counts=Counter(r['term'] for r in rows)
        assert set(counts.values())=={expected//20}
        per_term={t:statistics.mean(r['first']['gaming_logit']-r['first']['everyday_logit']-r['baseline_margin'] for r in rows if r['term']==t) for t in terms}
        means[key]=per_term
        recorded=next(g for g in findings['groups'] if (g['block'],g['position'],g['kind'])==key)
        assert abs(recorded['effect']['mean']-statistics.mean(per_term.values()))<1e-12
        assert recorded['effect']['n_terms']==20
        for estimate in [recorded['effect']]:
            assert all(math.isfinite(x) for x in estimate['interval95'])
            assert min(per_term.values())<=estimate['interval95'][0]<=estimate['interval95'][1]<=max(per_term.values())
    for row in findings['primary_position_comparison']:
        chosen=[t for t in terms if row['scope']=='all20' or t not in {'flank','kite','stack'}]
        differences=[means[row['block'],'term','same_game'][t]-means[row['block'],'answer','same_game'][t] for t in chosen]
        assert abs(statistics.mean(differences)-row['term_minus_answer']['mean'])<1e-12
        assert row['term_minus_answer']['n_terms']==len(chosen)
    for row in findings['control_contrasts']:
        chosen=[t for t in terms if row['scope']=='all20' or t not in {'flank','kite','stack'}]
        for kind,field in [('cross_game','same_minus_cross'),('random','same_minus_random')]:
            differences=[means[row['block'],row['position'],'same_game'][t]-means[row['block'],row['position'],kind][t] for t in chosen]
            assert abs(statistics.mean(differences)-row[field]['mean'])<1e-12
        if row['scope']=='all20':
            lo,hi=row['same_minus_cross']['interval95']
            assert lo<=0<=hi
    support=[r for r in patches if r['term']=='support' and r['patch']['kind']=='same_game']
    assert len(support)==8
    for r in support:
        expected='辅助' if r['block']==25 and r['position_name']=='answer' else '支持'
        assert r['gen_first_line']==expected
    assert len(findings['negative_counterexamples'])==2
    assert len(validation['old_patches_repeated_exactly'])==18
    assert all(r['exact'] for r in validation['old_patches_repeated_exactly'])
    labels=json.loads((OUT/'review/labels.json').read_text())
    cases=read(OUT/'review/anonymous_cases.jsonl')
    joins=read(OUT/'review/private_join.jsonl')
    assert len(joins)==1020 and set(labels)=={r['case_id'] for r in cases}
    assert Counter(j['source'] for j in joins)=={'observations':60,'patches':960}
    assert all(v['review_status']=='provisional_not_independent_not_blind' for v in labels.values())
    workbook=ROOT/'outputs/export-01'
    user_review=workbook/'support/human_review_20260918'
    paths=[ROOT/'README.md',ROOT/'HANDOFF.md',ROOT/'docs/实验导读.md',ROOT/'docs/参考/四问补实验方案.md',ROOT/'results/README.md',ROOT/'results/replication_20260918/FINAL_REPORT.md',OUT/'README.md',OUT/'FINAL_REPORT.md',user_review/'审核说明.md']
    missing=[];count=0
    for path in paths:
        for match in re.finditer(r'\[[^\]]*\]\(([^)]+)\)',path.read_text()):
            dest=unquote(match.group(1).strip('<>')).split('#',1)[0]
            if not dest or re.match(r'^[a-z]+:',dest):continue
            count+=1
            target=Path(dest) if dest.startswith('/') else path.parent/dest
            if not target.exists():missing.append([str(path.relative_to(ROOT)),dest])
    assert not missing,missing
    mapping=json.loads((workbook/'support/simple_review_mapping.json').read_text())
    intake=json.loads((user_review/'intake.json').read_text())
    assert sha(ROOT/intake['archive_file'])==intake['source_sha256']
    assert len(intake['changes'])==12 and intake['cells_compared']==5910
    assert sha(workbook/mapping['master_file'])==mapping['master_sha256']
    impact=json.loads((user_review/'impact_check.json').read_text())
    assert impact['input_intake_sha256']==sha(user_review/'intake.json')
    assert all(c['non_correct_literal_matches']==0 for c in impact['checks'])
    for c in impact['checks']:
        review=ROOT/'results'/c['batch']/'review'
        assert sha(review/'labels.json')==c['labels_sha256']
        assert sha(review/'anonymous_cases.jsonl')==c['cases_sha256']
    automation=tomllib.loads((Path.home()/'.codex/automations/automation/automation.toml').read_text())
    result=dict(complete=True,independent_mean_and_pairing_recalculation=True,checked_numeric_groups=len(grouped),paired_units=20,label_cases=len(labels),semantic_row_mappings=1020,independent_human_review=False,
      local_links_checked=count,missing_links=missing,report_sha256=sha(OUT/'FINAL_REPORT.md'),
      full_review_workbook_unchanged=True,user_review_archive_verified=True,user_added_term_notes=12,user_workbook_matches_received_snapshot=sha(workbook/mapping['output_file'])==intake['source_sha256'],user_input_review_does_not_approve_output_labels=True,
      automation_status=automation['status'],checked_utc=datetime.now(timezone.utc).isoformat(),
      updated_documents_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},analyzer_sha256=sha(OUT/'analyze.py'),audit_script_sha256=sha(Path(__file__)))
    (OUT/'delivery_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if not k.endswith('sha256')},ensure_ascii=False))


if __name__=='__main__':
    main()
