#!/usr/bin/env python3
"""Training-reserve-only MetricX QE screening; original translations stay intact."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import time
from metricx_reward_worker import Scorer
from sft_support import sha, write_json, read_jsonl


class QEScorer(Scorer):
    def encode(self, sample):
        # Official MetricX-24 reference-free format; no fabricated reference.
        text = f"source: {sample['src']} candidate: {sample['mt']}"
        ids = self.tokenizer.encode(text, add_special_tokens=True, truncation=False)
        if len(ids) > 1536 or ids[-1] != self.tokenizer.eos_token_id:
            raise ValueError('Cannot score the entire QE input')
        return ids


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--limit', type=int, default=0)
    parser.add_argument('--device', choices=('cpu','mps'), default='cpu')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    package = root/'data/prepared/ek2-real-v0.1'
    output = args.output.resolve()
    output.mkdir(exist_ok=False)
    manifest = json.loads((package/'manifest.json').read_text())
    expected = next(r['sha256'] for r in manifest['files'] if r['path']=='annotations.jsonl')
    if sha(package/'annotations.jsonl') != expected:
        raise ValueError('Frozen annotations changed')
    excluded = set()
    for split in ('train_sft','train_grpo','valid','test','challenge'):
        excluded.update(r['leakage_group_id'] for r in read_jsonl(package/f'ids/{split}.jsonl'))
    rows = []
    for line in (package/'annotations.jsonl').open():
        row = json.loads(line)
        # Gate by frozen partition before using any corpus text.
        if row['split'] != 'reserve':
            continue
        if row['leakage_group_id'] in excluded or row['selection_status'] != 'eligible_auto_screened' or row['synthetic']:
            raise ValueError('Reserve boundaries or curation status changed')
        rows.append(row)
    rows.sort(key=lambda r:sha_string('reserve-qe-42:'+r['segment_id']))
    if args.limit:
        rows = rows[:args.limit]
    write_json(output/'plan.json',{'created_utc':datetime.now(timezone.utc).isoformat(),
        'rows':len(rows),'source_annotation_sha256':expected,'device':args.device,
        'input_format':'source: {source} candidate: {original_project_translation}',
        'model':'MetricX-24-Hybrid-Large','purpose':'rank suspected reference problems; not certified human quality',
        'no_reference_given_to_metric':True,'test_or_challenge_text_used':False,
        'selection_rule_proposed':'retain reserve candidates at or below min(8, reserve QE 75th percentile); report the discarded tail and strata',
        'original_translations_modified':False})
    for name in ('score_reserve_qe.py','metricx_reward_worker.py','metricx_rewards.py','grpo_rewards.py','sft_support.py'):
        shutil.copyfile(root/'scripts'/name,output/name)
    scorer = QEScorer(args.device)
    diagnostics = read_jsonl(root/'reports/metricx-preflight-20260922/diagnostic-scores.local.jsonl')
    diagnostic_values, _ = scorer.scores([{'src':r['source'],'mt':r['hypothesis']} for r in diagnostics[:32]])
    write_json(output/'qe-diagnostics.json',{'scores':diagnostic_values,
        'pairs':8,'degradation_scores_higher':{v:sum(diagnostic_values[4*i+j]>diagnostic_values[4*i] for i in range(8))
         for j,v in [(1,'remove_half'),(2,'repeat_three'),(3,'unrelated_reference')]},
        'scope':'diagnostics only; excludes validation/test/challenge; not translation accuracy'})
    start=time.monotonic()
    values=[]
    for i,row in enumerate(rows,1):
        t0=time.monotonic()
        scores,lengths=scorer.scores([{'src':row['source'],'mt':row['target']}])
        item={'segment_id':row['segment_id'],'group_id':row['leakage_group_id'],
              'stratum':row['annotation']['stratum'],'MetricX_QE':scores[0],
              'input_tokens_including_eos':lengths[0],'seconds':time.monotonic()-t0}
        with (output/'scores.jsonl').open('a') as stream:
            stream.write(json.dumps(item,ensure_ascii=False)+'\n')
        values.append(scores[0])
        if i==1 or i%100==0 or i==len(rows):
            print(json.dumps({'done':i,'total':len(rows),'elapsed_seconds':time.monotonic()-start}),flush=True)
    import numpy as np
    result={'status':'COMPLETE','rows':len(rows),'mean':float(np.mean(values)),
            'quantiles':{str(q):float(np.quantile(values,q)) for q in (0,.25,.5,.75,.9,.95,1)},
            'groups':len(set(r['leakage_group_id'] for r in rows)),
            'strata':dict(Counter(r['annotation']['stratum'] for r in rows)),
            'seconds':time.monotonic()-start,'device':args.device,'heldout_group_overlap':0,
            'original_reference_semantic_certification':False}
    write_json(output/'result.json',result)
    write_json(output/'manifest.json',{'files':[{'path':p.name,'sha256':sha(p)} for p in sorted(output.iterdir()) if p.is_file()]})
    print(json.dumps(result,ensure_ascii=False),flush=True)


def sha_string(text):
    import hashlib
    return hashlib.sha256(text.encode()).hexdigest()


if __name__=='__main__':
    main()
