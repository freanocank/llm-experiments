"""Average two raw example gradients before one global clip and Adam update."""
import gc
import math

import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_flatten, tree_unflatten


class AccumulatedObjective:
    def __init__(self, model, arm, config, reference, sequence_logp, sft_loss):
        self.model = model
        self.arm = arm
        self.config = config
        self.reference = reference
        self.sequence_logp = sequence_logp
        self.sft_loss = sft_loss

    @staticmethod
    def tensor(ids):
        return mx.array([ids], dtype=mx.int32)

    def single_loss(self, model, pair):
        chosen = self.tensor(pair['chosen_tokens'])
        rejected = self.tensor(pair['rejected_tokens'])
        prefix = pair['prefix']
        if self.arm == 'sft':
            loss = self.sft_loss(model, chosen, prefix)
            # The arithmetic mean of per-example completion NLL is the declared objective.
            cp = -loss * pair['chosen_target_tokens']
            rp = self.sequence_logp(model, rejected, prefix)
            return loss, cp, rp
        cp = self.sequence_logp(model, chosen, prefix)
        rp = self.sequence_logp(model, rejected, prefix)
        ref = self.reference[pair['segment_id']]
        margin = self.config['DPO_beta'] * ((cp - rp) - (ref['chosen_logp'] - ref['rejected_logp']))
        return mx.logaddexp(mx.array(0., dtype=mx.float32), -margin), cp, rp

    def mean_loss(self, model, group):
        assert len(group) == self.config['gradient_accumulation'] == 2
        a = self.single_loss(model, group[0])[0]
        b = self.single_loss(model, group[1])[0]
        return (a + b) / 2

    def raw_gradients(self, group):
        """No clipping, optimizer operation, or parameter update occurs here."""
        assert len(group) == 2
        accumulator, records = None, []
        for pair in group:
            self.model.train()
            (loss, cp, rp), grads = nn.value_and_grad(self.model, self.single_loss)(self.model, pair)
            mx.eval(loss, cp, rp, grads)
            flat = dict(tree_flatten(grads))
            finite = mx.all(mx.stack([mx.all(mx.isfinite(x)) for x in flat.values()]))
            mx.eval(finite)
            assert bool(finite.item()), 'Nonfinite raw microgradient'
            if accumulator is None:
                accumulator = {k: v.astype(mx.float32) / 2 for k, v in flat.items()}
            else:
                assert accumulator.keys() == flat.keys()
                accumulator = {k: accumulator[k] + flat[k].astype(mx.float32) / 2 for k in accumulator}
            mx.eval(accumulator)
            l, c, r = float(loss.item()), float(cp.item()), float(rp.item())
            ref = self.reference[pair['segment_id']]
            margin = self.config['DPO_beta'] * ((c - r) - (ref['chosen_logp'] - ref['rejected_logp']))
            expected = max(0, -margin) + math.log1p(math.exp(-abs(margin))) if self.arm == 'dpo' else -c / pair['chosen_target_tokens']
            assert all(math.isfinite(x) for x in [l, c, r, margin]) and abs(l - expected) < 1e-4
            records.append({'segment_id': pair['segment_id'], 'loss': l, 'chosen_logp': c, 'rejected_logp': r,
                            'ref_chosen_logp': ref['chosen_logp'], 'ref_rejected_logp': ref['rejected_logp'],
                            'preference_margin': margin, 'chosen_tokens': pair['chosen_target_tokens'],
                            'rejected_tokens': pair['rejected_target_tokens'],
                            'optimized_rejected_tokens': pair['rejected_target_tokens'] if self.arm == 'dpo' else 0})
            del loss, cp, rp, grads, flat, finite
            gc.collect()
            mx.clear_cache()
        return tree_unflatten(list(accumulator.items())), records

    def probe(self, group, output, save, item):
        """Independent two-loss graph compared against sequential raw accumulation."""
        self.model.train()
        sequential, records = self.raw_gradients(group)
        direct_loss, direct = nn.value_and_grad(self.model, self.mean_loss)(self.model, group)
        mx.eval(direct_loss, direct)
        a, b = dict(tree_flatten(sequential)), dict(tree_flatten(direct))
        assert a.keys() == b.keys() and len(a) == 496
        diffs = {k: float(mx.max(mx.abs(a[k] - b[k])).item()) for k in a}
        norm2 = sum(float(mx.sum(a[k] ** 2).item()) for k in a)
        error2 = sum(float(mx.sum((a[k] - b[k]) ** 2).item()) for k in a)
        relative = math.sqrt(error2 / max(norm2, 1e-30))
        loss_difference = abs(float(direct_loss.item()) - sum(x['loss'] for x in records) / 2)
        passed = max(diffs.values()) <= 1e-5 and relative <= 1e-5 and loss_difference <= 1e-4 and math.isfinite(norm2) and norm2 > 0
        result = {'status': 'PASS' if passed else 'FAIL', 'arm': self.arm, 'segment_ids': [x['segment_id'] for x in group],
                  'formal_optimizer_updates': 0, 'micro_batch_size': 1, 'effective_batch_size': 2,
                  'clip_calls_before_accumulation': 0, 'gradient_tensor_count': len(a),
                  'gradient_max_absolute_difference': max(diffs.values()), 'gradient_relative_L2': relative,
                  'loss_difference': loss_difference, 'absolute_tolerance': 1e-5, 'relative_tolerance': 1e-5,
                  'gradient_differences': diffs, 'samples': records, 'full_pair_inputs': group,
                  'complete_sequence_lengths': [[len(x['chosen_tokens']), len(x['rejected_tokens'])] for x in group],
                  'peak_metal_gb': mx.get_peak_memory() / 1e9}
        if not passed:
            for label, tensors in [('sequential', a), ('direct', b)]:
                path = output.with_name(output.stem + '-' + label + '.safetensors')
                mx.save_safetensors(str(path), tensors)
                result[label + '_gradients'] = item(path)
        save(output, result, exclusive=True)
        del sequential, direct, direct_loss, a, b
        gc.collect()
        mx.clear_cache()
        assert passed, 'Raw accumulation differs from mean-loss gradient; complete failure preserved'
        return item(output)
