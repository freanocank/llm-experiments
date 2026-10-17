"""Readback of chosen negative provenance and fixed gate; not a human gold audit."""
from collections import Counter
from pathlib import Path
from negative_refresh_support_v2_20261008 import ROOT,check_frozen,read,read_jsonl,verify,save,item,sha,utc

OUT=ROOT/'reports/deployment-error-mining-round2-20261008'
def main():
    check_frozen();audit=read(OUT/'generation-independent-audit.json');verify(audit['files'])
    plan=read(OUT/'plan.json');verify(plan['inputs'])
    source=read(OUT/'source-review.json');review=read(OUT/'preference-review.json')
    raw=read_jsonl(OUT/'generated-candidates.jsonl');selected=read(OUT/'accepted-candidates.json')
    candidates={p['row']['segment_id']:p for p in read(OUT/'source-candidates.json')}
    assert review['generated_file_sha256']==sha(OUT/'generated-candidates.jsonl')
    assert review['source_review_sha256']==sha(OUT/'source-review.json')
    assert len(review['rows'])==54 and len(selected)==len({p['segment_id'] for p in selected})==8
    for i,r in enumerate(review['rows']):
        x=raw[i]
        assert r['output_index']==i+1 and r['segment_id']==x['segment_id'] and r['arm']==x['arm']
        assert r['raw_text_sha256']==__import__('hashlib').sha256(x['raw_text'].encode()).hexdigest()
        assert r['full_output_actually_read'] and not r['human_gold']
    for p in selected:
        x=raw[p['negative_index']-1];c=candidates[p['segment_id']];o=c['row']
        assert p['original_row']==o and p['source']==o['source'] and p['project_target']==o['target']
        assert p['rejected_candidate']==x['raw_text'] and p['negative_generated_token_ids']==x['generated_token_ids']
        assert p['negative_arm']==x['arm'] and p['negative_arm_index']==x['arm_index']
        assert not p['target_rewrite'] and not p['negative_rewrite'] and not p['human_gold']
        assert p['negative_stop_reason']==x['stop_reason']=='eos'
        assert next(r for r in source['rows'] if r['segment_id']==p['segment_id'])['decision']=='KEEP_FOR_GENERATION'
        decisions=[r for r in review['rows'] if r['segment_id']==p['segment_id'] and r['decision']=='SOURCE_SUPPORTED_MATERIAL_ERROR']
        first=min(decisions,key=lambda r:['G_parent','batch2_dpo'].index(r['arm']))
        assert first==p['review'] and first['selected'] and first['output_index']==p['negative_index']
        assert first['source_evidence'] in o['source'] and first['negative_evidence'] in x['raw_text']
    counts={'new_source_supported_unique_pairs':8,'long80_error_pairs':sum(candidates[p['segment_id']]['cues']['words']>=80 for p in selected),
            'actual_role_or_condition_error_pairs':sum(p['review']['counts_for_role_or_condition_gate'] for p in selected)}
    assert counts['long80_error_pairs']==review['selected_long80']==6
    assert counts['actual_role_or_condition_error_pairs']==review['selected_role_or_condition']==4
    assert review['minimum_met'] and all(counts[k]>=v for k,v in plan['minimum_for_new_data'].items())
    assert len(selected)<=plan['maximum_new_pairs']
    paths=[OUT/n for n in ['plan.json','source-candidates.json','source-review.json','generation-freeze.json','generation-prompts.jsonl','generated-candidates.jsonl','generation-complete.json','generation-manifest.json','generation-independent-audit.json','preference-review.json','accepted-candidates.json','world-deadline-context-evidence.json']]
    save(OUT/'mining-audit.json',dict(utc=utc(),status='PROVENANCE_FULL_TOKENS_AND_ISOLATION_PASS_NOT_HUMAN_GOLD',counts=counts,
        isolation=audit['isolation'],all_54_raw_decodes_exact=True,selected_original_and_negative_strings_unchanged=True,
        gate_labels_independently_human_confirmed=False,unique_generator_origins=dict(Counter(p['negative_arm'] for p in selected)),
        files=[item(p) for p in paths],auditor=item(Path(__file__)),challenge_body_read=False,optimizer_updates=0,API_calls=0),exclusive=True)
    print({'status':'CPU_PROVENANCE_GATE_PASS_NOT_HUMAN_GOLD',**counts})

if __name__=='__main__':main()
