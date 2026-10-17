"""Fresh clean-prefill replay binds every restoration donor to its case/node.

No generated tokens. All60cases and allpredeclared donor nodes are replayed.
The companion must run after the parent batch has stopped writing.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

from extension_support import Evidence, load_cases, seal, sha, verify_inputs, write_json
from restoration import RestorableEngine


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--parent-run',type=Path,required=True);parser.add_argument('--primary-run',type=Path,required=True)
    parser.add_argument('--model',type=Path,required=True);args=parser.parse_args()
    run=args.run.resolve();verify_inputs(run,Path.cwd().resolve())
    if (run/'results.jsonl').exists():raise FileExistsError(run)
    parent=args.parent_run;assert json.loads((parent/'status.json').read_text())['status']=='complete'
    parent_hash=sha(parent/'results.jsonl')
    parent_rows=[json.loads(x) for x in (parent/'results.jsonl').read_text().splitlines()]
    parent_base={r['sample_id']:r for r in parent_rows if r['phase']=='baseline'}
    primary_rows=[json.loads(x) for x in (args.primary_run/'results.jsonl').read_text().splitlines()]
    primary_base={r['sample_id']:r for r in primary_rows if r['phase']=='baseline'}
    groups={}
    for row in parent_rows:
        if row['phase']=='baseline':continue
        groups.setdefault(row['sample_id'],[]).append(row)
    protocol=json.loads((run/'frozen/protocol.json').read_text());e=Evidence(run);e.status('loading_model')
    with torch.inference_mode():
        engine=RestorableEngine(args.model,protocol)
        for case in load_cases(run):
            positions=sorted({(7,case['target_position']),(3,case['target_position']),
                              (15,case['readout_position']),(27,case['readout_position'])})
            engine.capture_sites=positions;engine.restore_spec=None
            first,_,_=engine.prefill(case);vectors=engine.last_vectors
            base=parent_base[case['id']];old=primary_base[case['id']]
            with np.load(parent/base['array_file']) as saved:
                e.check('fresh_prefill_matches_parent_first',np.array_equal(first.numpy(),saved['logits']),sample=case['id'])
            with np.load(args.primary_run/old['logits_file']) as saved:
                e.check('fresh_prefill_matches_original_primary_first',np.array_equal(first.numpy(),saved[old['logits_key']]),sample=case['id'])
            before_by_node={}
            for row in groups[case['id']]:
                role=row['restore_role'];node=row['restore_node']
                position=case['target_position'] if role=='source' else case['readout_position']
                expected_node=row['layer'] if role=='source' else 15 if role=='readout' else 27
                e.check('donor_node_binding',node==expected_node and row['restoration']['position']==position,record=row['record_id'])
                with np.load(parent/row['array_file']) as saved:
                    e.check('independent_clean_donor_replay',np.array_equal(vectors[node,position].numpy(),saved['restore_clean']),record=row['record_id'])
                    key=(row['layer'],row['alpha'],node,position)
                    if key in before_by_node:e.check('pre_restoration_state_same_across_modes',np.array_equal(before_by_node[key],saved['restore_before']),record=row['record_id'])
                    else:before_by_node[key]=saved['restore_before'].copy()
                    for field,key_name in [('norm_before','restore_before'),('norm_after','restore_after'),('norm_clean','restore_clean')]:
                        norm=float(np.linalg.norm(saved[key_name].astype(np.float64)))
                        e.check('saved_norm_binding',abs(norm-row['restoration'][field])<1e-8,record=row['record_id'],field=field)
            e.append({'record_id':case['id']+'__clean_prefill','sample_id':case['id'],'generated_tokens':0},first.numpy(),
                     **{f'node{node}_position{at}':vector.numpy() for (node,at),vector in vectors.items()})
            e.status('clean_donor_replay',completed_case=case['id'])
        e.check('parent_raw_unchanged',sha(parent/'results.jsonl')==parent_hash)
        e.finish(engine,generated_tokens=0)
        runtime=json.loads((run/'runtime.json').read_text());runtime['actual_decoding']='None; clean prefill only'
        write_json(run/'runtime.json',runtime)
    summary={'status':'PASS','clean_prefills':len(e.rows),'generated_tokens':0,'checks':len(e.checks),
             'parent_results_sha256':parent_hash,'all_clean_first_logits_match_parent_and_original_primary':True,
             'all_restoration_donors_match_independent_clean_replay':True,
             'scope':'All60cases; allfixed source/readout donor nodes; pre-restoration state equality across modes. Not60new translation samples.'}
    write_json(run/'summary.json',summary)
    seal(run,Path.cwd().resolve(),validation='INDEPENDENT_CLEAN_DONOR_REPLAY_PASS')
    print(json.dumps(summary))


if __name__=='__main__':main()
