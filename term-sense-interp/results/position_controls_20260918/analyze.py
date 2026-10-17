from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PREVIOUS = ROOT/'results/replication_20260918'
RUN = OUT/'runs/qwen7b_base_plain'
sys.path.insert(0,str(ROOT/'scripts'))
from _run_guard import _save, digest

VERDICTS = ('correct','incorrect','uncertain')
OVERLAP = {'flank','kite','stack'}


def read(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name,obj):
    path=OUT/name
    path.parent.mkdir(parents=True,exist_ok=True)
    _save(path,obj)


def jsonl(path,rows):
    path.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))


def csvfile(name,rows):
    with (OUT/name).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def interval(values):
    x=np.asarray(values,dtype=float)
    rng=np.random.default_rng(20260918)
    means=rng.choice(x,size=(5000,len(x)),replace=True).mean(axis=1)
    return dict(n_terms=len(x),mean=float(x.mean()),interval95=np.quantile(means,[.025,.975]).tolist(),positive_terms=int((x>0).sum()),negative_terms=int((x<0).sum()),zero_terms=int((x==0).sum()))


def distribution(values):
    return dict(n=len(values),mean=float(np.mean(values)),minimum=min(values),median=float(np.median(values)),maximum=max(values))


def content(r,rubric):
    return dict(term=r['term'],sentence=r['sentence'],answer_first_line=r['gen_first_line'],first_line_complete=r['first_line_complete'],criterion=rubric[r['term']]['gaming_criterion'])


def case_id(r,rubric):
    return hashlib.sha256(json.dumps(content(r,rubric),ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:16]


def prepare_review(observations,patches,rubric):
    review=OUT/'review'; review.mkdir(exist_ok=True)
    labels=json.loads((review/'labels.json').read_text()) if (review/'labels.json').exists() else {}
    old_labels=json.loads((PREVIOUS/'review/labels.json').read_text())
    old_cases={r['case_id']:r for r in read(PREVIOUS/'review/anonymous_cases.jsonl')}
    old_hash=sha(PREVIOUS/'review/labels.json')
    cases,joins={},[]
    for r in observations+patches:
        if r['condition']=='daily_original':
            continue
        cid=case_id(r,rubric)
        cases[cid]=dict(case_id=cid,**content(r,rubric))
        joins.append(dict(record_id=r['record_id'],case_id=cid,source='patches' if 'patch' in r else 'observations'))
        if cid not in labels and cid in old_labels:
            assert cases[cid]==old_cases[cid]
            labels[cid]=dict(old_labels[cid],label_origin='carried_from_replication_20260918',source_case_id=cid,source_labels_sha256=old_hash)
    ordered=sorted(cases.values(),key=lambda r:(r['term'],r['sentence'],r['answer_first_line']))
    jsonl(review/'anonymous_cases.jsonl',ordered)
    jsonl(review/'private_join.jsonl',joins)
    jsonl(review/'pending_cases.jsonl',[r for r in ordered if r['case_id'] not in labels])
    save('review/labels.json',labels)
    save('review/method.json',dict(status='Agent preliminary, non-independent, non-blind',independent_human_review=False,
        reviewed_fields=['term','sentence','answer_first_line','first_line_complete','criterion'],case_key='Same content hash as previous batch; identical cases inherit original Agent assessment with source hash.',
        examples='Accept context-appropriate synonyms for every term; farm lane/jungle resource farming; kite kiting and distancing while preserving agent/patient roles.',
        inherited_rubric_clarification='Frozen farm first clause is narrow; user explicitly accepts resource acquisition through minions and jungle monsters. All synonyms require context, not exact candidate equality.',
        user_input_workbook_does_not_review_output=True,unknowns_retained=True,counts=dict(cases=len(cases),row_mappings=len(joins),labeled=len(set(cases)&set(labels)),pending=len(set(cases)-set(labels)))))
    return labels,cases,joins


def validate(observations,patches,design):
    import torch
    from transformers import AutoTokenizer
    errors=[]

    def check(value,message):
        if not value:
            errors.append(message)

    frozen_integrity=json.loads((OUT/'frozen/integrity.json').read_text())
    for rel,value in frozen_integrity.items(): check(sha(OUT/rel)==value,'frozen drift: '+rel)
    for rel,value in design['source_sha256'].items(): check(sha(ROOT/rel)==value,'source drift: '+rel)
    technical=json.loads((OUT/'technical_v1/checks.json').read_text())
    technical_identity=json.loads((OUT/'technical_v1/identity.json').read_text())
    check(technical['status']=='passed','technical smoke not passed')
    for name,h in technical_identity['code_sha256'].items(): check(sha(OUT/'code'/name)==h,'technical code drift: '+name)
    vectors={}
    ties=[]; lens_errors=[]
    tok=AutoTokenizer.from_pretrained(design['model']['model_path'],local_files_only=True)
    baseline={r['record_id']:r for r in observations}
    old={r['record_id']:r for r in read(PREVIOUS/'runs/qwen7b_base_plain/observations.jsonl')}
    model_small_checked=False
    for stage,rows in [('observations',observations),('patches',patches)]:
        frozen=read(OUT/'frozen'/f'{stage}.jsonl'); expected={r['record_id']:r for r in frozen}
        keys=[r['record_id'] for r in rows]
        check(len(set(keys))==len(keys) and set(keys)<=set(expected),stage+' unexpected/duplicate IDs')
        manifest=json.loads((RUN/f'{stage}.run.json').read_text())
        identity=manifest['identity']
        check(manifest['signature']==digest(identity),stage+' manifest signature')
        check(identity['records_sha256']==digest(frozen),stage+' input digest')
        check(identity['expected_keys']==[[r['record_id']] for r in frozen],stage+' expected keys')
        for n,h in identity['sources_sha256'].items():check(sha(OUT/'code'/n)==h,stage+' code drift '+n)
        for n,h in identity['settings']['helper_sha256'].items():check(sha(ROOT/'scripts'/n)==h,stage+' helper drift '+n)
        settings=identity['settings']
        check(settings['dtype']=='bfloat16' and settings['device']=='mps' and settings['max_new']==32 and settings['logits_processors']==[] and not settings['do_sample'],stage+' precision/generation changed')
        check(settings['frozen_sha256']==frozen_integrity,stage+' frozen settings mismatch')
        if not model_small_checked:
            model=Path(identity['model_path'])
            for n,h in identity['model_config_tokenizer_sha256'].items():check(sha(model/n)==h,'model config/tokenizer drift '+n)
            for n,stats in identity['weight_file_stats'].items():
                f=model/n; stat=f.stat()
                check([str(f.resolve()),stat.st_size,stat.st_mtime_ns]==stats,'model weight stats drift '+n)
            model_small_checked=True
        checks=json.loads((RUN/f'{stage}.checks.json').read_text())
        check(checks['self_generated_equal'] and checks['self_margin_delta']==0 and checks['reference_top1_equal'] and abs(checks['reference_margin_delta'])<=.125,stage+' integrated checks')
        for r in rows:
            rid=r['record_id']; spec=expected[rid]; first=r['first']
            for key in ['term','condition','sentence','prompt','cand_everyday','cand_gaming','positions','block','position_name']:
                check(r[key]==spec[key],rid+' '+key+' drift')
            check(r['prompt_token_ids']==spec['frozen_prompt_token_ids'],rid+' frozen tokens')
            tokenhash=hashlib.sha256(json.dumps(r['prompt_token_ids'],ensure_ascii=False,sort_keys=True).encode()).hexdigest()
            check(r['prompt_token_sha256']==tokenhash,rid+' token hash')
            check(first['margin']==first['gaming_logit']-first['everyday_logit'],rid+' D arithmetic')
            check(r['generated_token_ids']==[t['token_id'] for t in r['trace']] and r['hook_calls']==1,rid+' hook/trace alignment')
            check(first['selected_token_id']==r['generated_token_ids'][0] and first['selected_logit']==r['trace'][0]['raw_logit'],rid+' first selection alignment')
            check(first['selected_logit']==first['top10'][0]['logit'] and any(x['id']==first['selected_token_id'] and x['logit']==first['selected_logit'] for x in first['top10']),rid+' max score')
            if first['selected_token_id']!=first['top10'][0]['id']:ties.append(rid)
            check(all(t['selection_logit']==t['raw_logit'] and math.isfinite(t['raw_logit']) and math.isfinite(t['logprob']) and t['logprob']<=1e-6 for t in r['trace']),rid+' invalid/modified trace')
            text=tok.decode(r['generated_token_ids'],skip_special_tokens=True)
            check(text==r['gen'] and text.lstrip().split('\n',1)[0].strip()==r['gen_first_line'],rid+' decoding/first line')
            check(r['first_line_complete']==('\n' in text.lstrip() or r['stop_reason']=='eos'),rid+' first line completeness')
            if stage=='observations':
                encoded=tok(r['prompt'],add_special_tokens=False,return_offsets_mapping=True)
                check(encoded['input_ids']==r['prompt_token_ids'],rid+' tokenizer mismatch')
                termpos=r['positions']['term'];answerpos=r['positions']['answer']
                start,end=termpos['char_span']
                check(r['prompt'][start:end]==r['term'] and r['prompt'][start-1:end+1]=='\n'+r['term']+'\n' and r['prompt'].splitlines()[-2]==r['term'],rid+' standalone term span')
                span=[i for i,(a,b) in enumerate(encoded['offset_mapping']) if a<end and b>start]
                check(span==termpos['term_token_indices'] and span[-1]==termpos['token_index'] and answerpos['token_index']==len(r['prompt_token_ids'])-1,rid+' exact position')
                for info in r['positions'].values():check(r['prompt_token_ids'][info['token_index']]==info['token_id'] and tok.decode([info['token_id']])==info['token'],rid+' position token')
                for role in ['everyday','gaming']:
                    prompt_ids=r['prompt_token_ids'];all_ids=tok(r['prompt']+r['cand_'+role],add_special_tokens=False)['input_ids']
                    check(all_ids[:len(prompt_ids)]==prompt_ids and all_ids[len(prompt_ids):]==r['candidate_token_ids'][role],rid+' candidate continuation')
                check(r['prompt_token_ids']==old[rid]['prompt_token_ids'] and r['generated_token_ids']==old[rid]['generated_token_ids'] and r['first']==old[rid]['first'],rid+' old baseline not exact')
                check([x['block'] for x in r['layer_readouts']]==list(range(1,29)),rid+' layer coverage')
                for layer in r['layer_readouts']:check(layer['margin']==layer['gaming_logit']-layer['everyday_logit'] and all(math.isfinite(layer[k]) for k in ['margin','gaming_logit','everyday_logit']),rid+' layer arithmetic')
                lens_errors.append(r['lens_final_selfcheck_max_abs_error'])
                check(abs(r['layer_readouts'][-1]['margin']-first['margin'])<=.5,rid+' final lens alignment')
                expected_vectors={f'{rid}__b{b}__{p}' for b in [14,25] for p in ['term','answer']}
                check(set(r['vector_sha256'])==expected_vectors,rid+' vector coverage')
                for vid,h in r['vector_sha256'].items():
                    file=RUN/'vectors'/f'{vid}.pt';check(sha(file)==h,vid+' vector hash')
                    v=torch.load(file,weights_only=True,map_location='cpu')
                    check(v.shape==(3584,) and v.dtype==torch.bfloat16 and bool(torch.isfinite(v).all()),vid+' vector type/shape/finite')
                    vectors[vid]=v
            else:
                patch=r['patch'];base=baseline[patch['target_record_id']]
                check(all(patch[k]==v for k,v in spec['patch'].items()),rid+' patch specification')
                check(r['baseline_margin']==base['first']['margin'] and r['margin_change']==first['margin']-base['first']['margin'],rid+' patch arithmetic')
                check(r['prompt_token_ids']==base['prompt_token_ids'],rid+' target changed')
                check(r['same_output_as_baseline']==(r['generated_token_ids']==base['generated_token_ids']),rid+' same-output flag')
                position=r['positions'][r['position_name']]['token_index']
                check(r['changed_positions'] in ([],[[0,position]]),rid+' unintended position changed')
                source=vectors[patch['source_vector_id']];target=vectors[patch['target_vector_id']]
                radius=float((source.float()-target.float()).norm())
                check(abs(radius-patch['reference_distance'])<=1e-6,rid+' reference distance')
                check(abs(r['intervention_distance']-patch['intended_distance'])<=1e-6,rid+' used/intended distance')
                if patch['kind']=='self':
                    check(r['first']==base['first'] and r['same_output_as_baseline'] and r['changed_positions']==[] and r['intervention_distance']==0,rid+' self replacement failed')
                if patch['kind'] in ['cross_game','random']:
                    check(radius>0 and .95<=r['intervention_distance']/radius<=1.05,rid+' distance matching')
                if patch['kind']=='same_game':check(abs(r['intervention_distance']-radius)<=1e-6,rid+' same-game distance')
        if stage=='patches':
            for vid,h in settings['vector_sha256'].items():check(sha(RUN/'vectors'/f'{vid}.pt')==h,'manifest source vector drift '+vid)
    def comparable(r):
        p=r['patch']
        donor=p.get('donor_record_id',p['source_record_id'])
        return p['kind'],p['target_record_id'],p['source_record_id'],donor
    old_patches={comparable(r):r for r in read(PREVIOUS/'runs/qwen7b_base_plain/patches.jsonl') if r['patch']['kind'] in ['same_game','cross_game']}
    overlap_checks=[]
    for r in patches:
        if r['block']==25 and r['position_name']=='answer' and comparable(r) in old_patches:
            old_patch=old_patches[comparable(r)]
            exact=r['generated_token_ids']==old_patch['generated_token_ids'] and r['first']==old_patch['first']
            check(exact,r['record_id']+' old patch not exact')
            overlap_checks.append(dict(record_id=r['record_id'],old_record_id=old_patch['record_id'],exact=exact))
    complete=len(observations)==80 and len(patches)==960
    if complete:
        check(len(overlap_checks)==18,'old patch overlap count')
        queue=json.loads((OUT/'queue.status.json').read_text());check(queue['status']=='complete' and len(queue['stages'])==2,'queue incomplete')
        for stage in ['observations','patches']:
            check(json.loads((RUN/f'{stage}.status.json').read_text())['status']=='complete',stage+' status not complete')
            check(json.loads((RUN/f'{stage}.run.json').read_text())['status']=='complete',stage+' manifest not complete')
    ratios=[r['intervention_distance']/r['patch']['reference_distance'] for r in patches if r['patch']['kind'] in ['cross_game','random']]
    return dict(complete=complete,passed=complete and not errors,errors=errors,observations=len(observations),patches=len(patches),vectors=len(vectors),patch_kinds=dict(Counter(r['patch']['kind'] for r in patches)),matched_distance_ratios=distribution(ratios) if ratios else None,max_lens_error=max(lens_errors),topk_argmax_exact_ties=ties,old_patches_repeated_exactly=overlap_checks,model_weight_identity='resolved path, size and mtime; not full weight byte hash',technical_checks=technical,independent_human_review=False)


def summarize(observations,patches,labels,rubric):
    by_id={r['record_id']:r for r in observations}
    terms=sorted({r['term'] for r in observations})
    verdict=lambda r:labels.get(case_id(r,rubric),{}).get('verdict','not_reviewed')
    flat=[]
    for r in patches:
        p=r['patch'];base=by_id[p['target_record_id']];source=by_id[p['source_record_id']]
        donor=by_id.get(p.get('donor_record_id'))
        before,after,reference=verdict(base),verdict(r),verdict(source) if source['condition']!='daily_original' else 'not_game_scored'
        flat.append(dict(record_id=r['record_id'],term=r['term'],block=r['block'],position=r['position_name'],kind=p['kind'],source_id=p['source_record_id'],donor_id=p.get('donor_record_id',''),seed=p.get('seed',''),source_answer=source['gen_first_line'],donor_answer=donor['gen_first_line'] if donor else '',baseline_answer=base['gen_first_line'],answer=r['gen_first_line'],baseline_D=r['baseline_margin'],D=r['first']['margin'],delta_D=r['margin_change'],reference_distance=p['reference_distance'],used_distance=r['intervention_distance'],before=before,after=after,source_verdict=reference,eligible_repair=p['kind']=='same_game' and before=='incorrect' and reference=='correct',changed_first_line=r['gen_first_line']!=base['gen_first_line'],changed_full_tokens=not r['same_output_as_baseline'],first_line_complete=r['first_line_complete'],extra_lines=r['has_extra_lines'],case_id=case_id(r,rubric)))
    grouped=defaultdict(list)
    for r in flat:grouped[r['block'],r['position'],r['kind']].append(r)
    summaries=[];term_rows=[];contrasts=[]
    for (block,position,kind),rows in sorted(grouped.items()):
        averages=[float(np.mean([r['delta_D'] for r in rows if r['term']==t])) for t in terms]
        eligible=[r for r in rows if r['eligible_repair']]
        summaries.append(dict(block=block,position=position,kind=kind,n=len(rows),effect=interval(averages),distance=distribution([r['used_distance'] for r in rows]),first_line_changed=sum(r['changed_first_line'] for r in rows),full_tokens_changed=sum(r['changed_full_tokens'] for r in rows),semantic_transitions=dict(Counter(r['before']+'->'+r['after'] for r in rows)),eligible_attempts=len(eligible),eligible_terms=sorted({r['term'] for r in eligible}),eligible_outcomes=dict(Counter(r['after'] for r in eligible)),D_up_correct_to_incorrect=sum(r['delta_D']>0 and r['before']=='correct' and r['after']=='incorrect' for r in rows)))
    for block in [14,25]:
        for position in ['term','answer']:
            for term in terms:
                subset=[r for r in flat if r['block']==block and r['position']==position and r['term']==term]
                row=dict(term=term,block=block,position=position)
                for kind in ['self','same_daily','same_game','cross_game','random']:
                    selected=[r for r in subset if r['kind']==kind]
                    row[kind+'_delta']=float(np.mean([r['delta_D'] for r in selected]))
                    row[kind+'_distance']=float(np.mean([r['used_distance'] for r in selected]))
                row['same_minus_cross']=row['same_game_delta']-row['cross_game_delta']
                row['same_minus_random']=row['same_game_delta']-row['random_delta']
                for si in [1,2]:
                    row[f'same_game_s{si}_delta']=next(r['delta_D'] for r in subset if r['kind']=='same_game' and r['source_id'].endswith(f'game_s{si}_everyday'))
                term_rows.append(row)
        for term in terms:
            a=next(r for r in term_rows if r['term']==term and r['block']==block and r['position']=='term')
            b=next(r for r in term_rows if r['term']==term and r['block']==block and r['position']=='answer')
            contrasts.append(dict(term=term,block=block,term_delta=a['same_game_delta'],answer_delta=b['same_game_delta'],term_minus_answer=a['same_game_delta']-b['same_game_delta'],term_distance=a['same_game_distance'],answer_distance=b['same_game_distance']))
    primary=[];controls=[]
    for scope,selected_terms in [('all20',terms),('exclude_overlap17',[t for t in terms if t not in OVERLAP])]:
        for block in [14,25]:
            selected=[r for r in contrasts if r['block']==block and r['term'] in selected_terms]
            primary.append(dict(scope=scope,block=block,term=interval([r['term_delta'] for r in selected]),answer=interval([r['answer_delta'] for r in selected]),term_minus_answer=interval([r['term_minus_answer'] for r in selected])))
            for position in ['term','answer']:
                selected=[r for r in term_rows if r['block']==block and r['position']==position and r['term'] in selected_terms]
                controls.append(dict(scope=scope,block=block,position=position,same_minus_cross=interval([r['same_minus_cross'] for r in selected]),same_minus_random=interval([r['same_minus_random'] for r in selected])))
    csvfile('patch_outcomes.csv',flat);csvfile('term_effects.csv',term_rows);csvfile('position_contrasts.csv',contrasts)
    csvfile('all_outputs.csv',[dict(record_id=r['record_id'],term=r['term'],sentence=r['sentence'],first_line=r['gen_first_line'],full_output=r['gen'],D=r['first']['margin'],first_line_complete=r['first_line_complete'],extra_lines=r['has_extra_lines'],semantic_verdict=verdict(r) if r['condition']!='daily_original' else 'not_game_scored') for r in observations+patches])
    game=[r for r in observations if r['condition']!='daily_original']
    return dict(semantic_status='Agent preliminary, non-independent, non-blind',independent_human_review=False,n_terms=20,observations=80,patches=960,primary_position_comparison=primary,control_contrasts=controls,groups=summaries,baseline_game_verdicts=dict(Counter(verdict(r) for r in game)),eligible_repairs=[r for r in flat if r['eligible_repair']],negative_counterexamples=[r for r in flat if r['before']=='correct' and r['after']=='incorrect' and r['delta_D']>0],output_scope=dict(all_first_lines_complete=all(r['first_line_complete'] for r in observations+patches),extra_lines=sum(r['has_extra_lines'] for r in observations+patches),stopped_at_limit=sum(r['stop_reason']=='max_new_tokens' for r in observations+patches)),statistical_scope='Per-term paired bootstrap, 5000, seed 20260918, pointwise uncorrected; sources and repeated controls nested within term; exploratory nonrandom word sample.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--review-only',action='store_true');args=ap.parse_args()
    design=json.loads((OUT/'frozen/design.json').read_text())
    rubric={r['term']:r for r in json.loads((OUT/'frozen/rubric.json').read_text())}
    observations=read(RUN/'observations.jsonl');patches=read(RUN/'patches.jsonl')
    labels,cases,joins=prepare_review(observations,patches,rubric)
    progress=dict(observations=len(observations),patches=len(patches),review_cases=len(cases),labels=len(set(labels)&set(cases)),pending_labels=len(set(cases)-set(labels)),updated_utc=datetime.now(timezone.utc).isoformat())
    if args.review_only:
        save('progress/review_status.json',progress);print(json.dumps(progress));return
    validation=validate(observations,patches,design)
    path='validation.json' if validation['complete'] else 'progress/validation.json'
    save(path,validation)
    if validation['errors']:raise RuntimeError(validation['errors'][:10])
    if not validation['complete']:
        print(json.dumps(dict(progress,complete=False,technical_errors=0)));return
    if not validation['passed']:raise RuntimeError('Final validation not passed')
    if set(cases)-set(labels):
        print(json.dumps(dict(progress,complete=True,technical_passed=True,semantic_complete=False)));return
    assert set(labels)==set(cases), 'Label keys differ from actual case packet'
    assert all(v['verdict'] in VERDICTS and v['reason'] and v['review_status']=='provisional_not_independent_not_blind' for v in labels.values())
    findings=summarize(observations,patches,labels,rubric)
    save('findings.json',findings)
    save('analysis_provenance.json',dict(updated_utc=datetime.now(timezone.utc).isoformat(),analyzer_sha256=sha(Path(__file__)),input_sha256={str(p.relative_to(OUT)):sha(p) for p in [RUN/'observations.jsonl',RUN/'patches.jsonl',OUT/'review/labels.json',OUT/'frozen/design.json']},counts=progress,independent_human_review=False))
    print(json.dumps(dict(progress,complete=True,technical_passed=True,semantic_complete=True)))


if __name__=='__main__':
    main()
