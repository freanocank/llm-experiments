"""Use the same CPU audit, explicitly account for two reused derivative jobs."""
from pathlib import Path
import analyze_ul_gradient_contribution_v2_20261009 as audit
audit.OUT=Path(__file__).resolve().parents[1]/'reports/ul-gradient-contribution-v3-20261009'
def main():
    audit.main()
    out=audit.OUT;plan=audit.read(out/'plan.json');jobs=audit.read(out/'jobs.json')
    pairs={p['segment_id']:p for p in audit.read(out/'inputs.json')['pairs']}
    results=[audit.read(out/f'job-{i:02}/result.json') for i in range(len(jobs))]
    new=list(zip(jobs[2:],results[2:]));reuse=list(zip(jobs[:2],results[:2]))
    for i in [0,1]:
        evidence=audit.read(out/f'job-{i:02}/reuse.json');audit.verify(evidence['source'])
        assert evidence['no_GPU_recompute'] is True
    accounting={'status':'PASS','summary_counts_scope':'26 logical frozen-point gradient sets; source times and model passes in summary include two reused jobs, not just this version.',
        'logical_gradient_sets':26,'new_GPU_jobs':24,'reused_GPU_jobs':2,
        'new_DPO_jobs':sum(j['kind']=='DPO' for j,r in new),'new_UL_jobs':sum(j['kind']=='UL' for j,r in new),
        'new_child_elapsed_seconds':sum(r['elapsed_seconds'] for j,r in new),
        'reused_source_elapsed_seconds':sum(r['elapsed_seconds'] for j,r in reuse),
        'new_DPO_actual_input_tokens':sum(len(pairs[j['segment_id']]['chosen_tokens'])+len(pairs[j['segment_id']]['rejected_tokens'])-2 for j,r in new if j['kind']=='DPO'),
        'new_UL_two_VJP_actual_input_tokens':2*sum(len(pairs[j['segment_id']]['rejected_tokens'])-1 for j,r in new if j['kind']=='UL'),
        'failed_v1_v2_costs_not_erased':'Retained separately in failure inventories; not counted as optimizer updates or quality trials.',
        'stop_boundary_change':'Explicit new protocol24to32GiB after isolated long-item measurement, not a retrospective pass or relaxed numeric tolerance.',
        'max_actual_peak_GiB':max(r['peak_GiB'] for r in results),'optimizer_updates':0,'new_translations':0}
    assert accounting['new_DPO_jobs']==17 and accounting['new_UL_jobs']==7
    audit.save(out/'execution-accounting.json',accounting)
    print(accounting)
if __name__=='__main__':main()
