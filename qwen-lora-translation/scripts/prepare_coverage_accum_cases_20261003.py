"""Execute the recorded illustrative selection after independent full audit."""
import hashlib
import re
from coverage_accum_support_20261003 import *


def main():
    assert read(REPORT/'independent-audit.json')['status'] == 'PASS'
    cfg = read(PROTOCOL)
    plan = QUEUE/'case-review-plan.json'
    assert read(plan)['registered_before_new_quality_scores']
    for split in ['dev200','regression300']:
        rows = read(REPORT/f'{split}.comparison.json')
        reasons = {}
        def add(row, why):
            reasons.setdefault(row['segment_id'], []).append(why)
        def order_hash(row):
            return hashlib.sha256(('coverage-case42:'+row['segment_id']).encode()).hexdigest()
        for control, count in [('sft',2),('batch1_dpo',1)]:
            changed = [r for r in rows if r['translations']['dpo'] != r['translations'][control]
                       and r['COMET']['dpo'] is not None and r['COMET'][control] is not None]
            ordered = sorted(changed, key=lambda r:(r['COMET']['dpo']-r['COMET'][control],r['segment_id']))
            for r in ordered[:count]:add(r,f'lowest{count}_COMET_DPO_minus_{control}')
            for r in ordered[-count:]:add(r,f'greatest{count}_COMET_DPO_minus_{control}')
        add(sorted(rows,key=lambda r:(-len(r['source'].split()),r['segment_id']))[0],'longest_source_whitespace_words')
        multi = [r for r in rows if len(set(re.findall(r'\[([A-Za-z_][A-Za-z_0-9]*)\.',r['source']))) >= 2]
        if multi:add(sorted(multi,key=order_hash)[0],'SHA_multiple_dynamic_root_cue')
        add(sorted(rows,key=order_hash)[0],'SHA_full_population')
        flagged = [r for r in rows if r['checks']['dpo']['syntax_review_flags'] or r['checks']['dpo']['large_dynamic_repetition']]
        for r in sorted(flagged,key=order_hash)[:2]:add(r,'SHA_structure_review_cue')
        selected = []
        for r in rows:
            if r['segment_id'] not in reasons:continue
            keys = ['G_parent','batch1_dpo','sft','dpo','DS_01']
            selected.append({'segment_id':r['segment_id'],'group_id':r['group_id'],
                'source':r['source'],'reference':r['reference'],'module':r['module'],
                'translations':{k:r['translations'][k] for k in keys},
                'COMET':{k:r['COMET'][k] for k in keys},'reasons':reasons[r['segment_id']],
                'DPO_syntax_review_flags':r['checks']['dpo']['syntax_review_flags'],
                'literal_checks':r['literal_checks'],
                'assistant_review':'PENDING','human_review':'NOT_RUN'})
        save(REPORT/f'{split}.case-candidates.json',{'utc':utc(),'source':item(REPORT/f'{split}.comparison.json'),
            'plan':item(plan),'population':len(rows),'selected':len(selected),'rows':selected,
            'selection_does_not_change_endpoint':True,'not_population_error_rate':True},exclusive=True)
    resources = []
    for arm, spec in cfg['arms'].items():
        run = ROOT/spec['run']; result = read(run/'outputs/result.json');fit = read(run/'outputs/training-pair-fit.json')
        resources.append({'arm':arm,'steps':result['steps'],'chosen_tokens':result['chosen_tokens'],
            'optimized_rejected_tokens':result['optimized_rejected_tokens'],
            'initial_valid_loss':result['initial_valid_loss'],'final_valid_loss':result['final_valid_loss'],
            'update_seconds_excludes_validation':result['update_seconds'],'peak_metal_GB':result['peak_metal_gb'],
            'positive_training_margins':fit['positive_margins'],'both_training_likelihoods_lower':fit['both_likelihoods_lower'],
            'training_fit_is_not_quality_evidence':True})
    save(REPORT/'training-fit-and-resources.json',{'arms':resources,'protocol':item(PROTOCOL)},exclusive=True)


if __name__ == '__main__':main()
