"""CPU-only scalar analysis of observed gradients, not another model training."""
import math
import numpy as np
from coverage_dpo_support_v2_20261003 import *


def main():
    assert read(QUEUE/'training-audit.json')['status'] == 'PASS'
    cfg = read(PROTOCOL)
    logs = ROOT/cfg['arms']['dpo']['run']/'logs/train_steps.jsonl'
    rows = read_jsonl(logs)
    assert len(rows) == 88 and cfg['gradient_clip'] == 1 and cfg['DPO_beta'] == .1
    assert all(r['gradient_norm_before_clip'] > 1 for r in rows)
    hypothetical = []
    for beta in [.05,.1,.2]:
        norms, direction_scales = [], []
        for row in rows:
            delta = row['preference_margin']/.1
            original_coefficient = .1/(1+math.exp(.1*delta))
            coefficient = beta/(1+math.exp(beta*delta))
            ratio = coefficient/original_coefficient
            norm = row['gradient_norm_before_clip']*ratio
            norms.append(norm)
            # For an identical policy vector, this is only a scalar multiple.
            # MLX includes 1e-6 in the norm denominator; it is not bit-exact.
            clip = min(1/(norm+1e-6),1.)
            original_clip = min(1/(row['gradient_norm_before_clip']+1e-6),1.)
            direction_scales.append(ratio*clip/original_clip)
        hypothetical.append({'beta':beta,'same_observed_policy_points_only':True,
            'predicted_norm_min':min(norms),'predicted_norm_max':max(norms),
            'predicted_clip_active_steps':sum(n>1 for n in norms),
            'maximum_relative_clipped_gradient_scale_change':max(abs(s-1) for s in direction_scales),
            'alternative_beta_actual_GPU_forward_or_training':'NOT_RUN'})
    # A two-dimensional illustration, not gradients from a second model.
    features = np.array([[100.,0.],[0.,100.]])
    deltas = np.array([-5.,5.])
    beta, theta, eps = .1, np.zeros(2), 1e-6
    def loss(x):return float(np.logaddexp(0,-beta*(deltas+features@x)).mean())
    analytic = -(beta/(1+np.exp(beta*deltas))[:,None]*features).mean(axis=0)
    numerical = np.array([(loss(theta+np.eye(2)[i]*eps)-loss(theta-np.eye(2)[i]*eps))/(2*eps) for i in range(2)])
    difference = float(np.max(np.abs(analytic-numerical)));assert difference<1e-8
    toy = []
    for beta in [.05,.1,.2]:
        gradients = -beta/(1+np.exp(beta*deltas))[:,None]*features
        individually_clipped = gradients/np.maximum(np.linalg.norm(gradients,axis=1,keepdims=True)+1e-6,1.)
        batch_gradient = gradients.mean(axis=0)
        after_accumulation = batch_gradient/max(np.linalg.norm(batch_gradient)+1e-6,1.)
        toy.append({'beta':beta,'average_individually_clipped':individually_clipped.mean(axis=0).tolist(),
            'clip_after_raw_gradient_average':after_accumulation.tolist()})
    save(REPORT/'clipping-mechanism.json',{'status':'CPU_SCALAR_AND_TOY_CHECK_PASS',
        'scope':'OBSERVED_CURRENT_LOGS_PLUS_DERIVED_SCALAR_ANALYSIS_NOT_A_NEW_TRAINING_RESULT',
        'utc':utc(),'source':item(logs),'script':item(Path(__file__)),
        'observed_steps':88,'observed_clip_active_steps':88,
        'observed_norm_range':[min(r['gradient_norm_before_clip'] for r in rows),max(r['gradient_norm_before_clip'] for r in rows)],
        'installed_MLX_clip_formula':'g * min(max_norm / (total_norm + 1e-6), 1)',
        'DPO_single_pair_gradient':'-beta * sigmoid(-beta*delta) * gradient(logp_chosen - logp_rejected)',
        'hypothetical_same_policy_rescalings':hypothetical,'toy_not_model_gradients':toy,
        'toy_finite_difference_max_error':difference,
        'interpretation':'At batch1 and active global clipping, a positive whole-gradient scalar is nearly normalized away. This is not evidence that clipping caused the quality gap, nor that accumulation will improve translation.',
        'next_GPU_accumulation_probe':'NOT_RUN','new_formal_training_updates':0,
        'sources':['https://arxiv.org/abs/2305.18290',
            'https://ml-explore.github.io/mlx/build/html/python/_autosummary/mlx.optimizers.clip_grad_norm.html']},exclusive=True)
    print('CPU_CLIPPING_SCALAR_AND_TOY_PASS_NOT_NEW_TRAINING')


if __name__=='__main__':main()
