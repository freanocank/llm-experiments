"""Single-position observations and one-time residual interventions, no training."""
from __future__ import annotations

import gc
import math
import os

os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('HF_HUB_DISABLE_PROGRESS_BARS', '1')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
os.environ.setdefault('PYTORCH_MPS_HIGH_WATERMARK_RATIO', '0.95')
os.environ.setdefault('PYTORCH_MPS_LOW_WATERMARK_RATIO', '0.75')

import torch
from common import EOS, object_hash


def metrics(logits, tok):
    x = logits.detach().float().cpu()
    if x.ndim != 1 or not torch.isfinite(x).all():
        raise RuntimeError('Invalid vocabulary logits')
    lp = x.log_softmax(-1)
    best = int(x.argmax())
    eos = sorted(EOS)
    non = x.clone()
    non[eos] = -torch.inf
    winner_eos = max(eos, key=lambda i: float(x[i]))
    _, ix = x.topk(5)

    def detail(i):
        return {'id': int(i), 'token': tok.decode([int(i)]), 'logit':float(x[i]),
                'probability':float(lp[i].exp()), 'rank':int((x>x[i]).sum())+1}

    return {'top_id':best, 'top_token':tok.decode([best]), 'top_is_eos':best in EOS,
        'eos_probability':float(lp[eos].exp().sum()),
        'eos_vs_best_non_eos':float(x[winner_eos]-non.max()),
        'eos_vs_newline':float(x[winner_eos]-x[198]),
        'top5':[detail(i) for i in ix], 'watched':[detail(i) for i in [198,271]+eos]}


def matched_random(original, donor, seed):
    radius = (donor.float()-original.float()).norm()
    gen = torch.Generator(device='cpu').manual_seed(seed)
    direction = torch.randn(original.shape, generator=gen)
    if not float(direction.norm()):
        raise RuntimeError('Zero random direction')
    used = (original.float()+radius*direction/direction.norm()).to(original.dtype)
    distance = float((used.float()-original.float()).norm())
    relative_error = abs(distance-float(radius))/max(float(radius),1e-12)
    if relative_error > .02:
        raise RuntimeError('Distance match failed after BF16 quantization')
    return used, {'seed':seed, 'source_distance':float(radius),
                  'actual_distance':distance, 'relative_distance_error':relative_error}


class Engine:
    def __init__(self, model, tokenizer):
        self.model, self.tok = model, tokenizer
        self.device = 'mps'
        self.n_layers = len(model.model.layers)

    @torch.inference_mode()
    def state(self, prompt_ids, suffix_ids=(), *, capture=False, patch=None, method='cached_suffix'):
        """Hook only the final functional position, not earlier prefix tokens.

        patch=(one-based block, replacement CPU tensor).
        cached_suffix matches the natural decoder's prompt + incremental suffix.
        prefill_all is only for constructed loop histories and is labeled as such.
        """
        prompt_ids, suffix_ids = list(prompt_ids), list(suffix_ids)
        captured, handles, calls = {}, [], [0]

        def register():
            for block, layer in enumerate(self.model.model.layers, 1):
                if not capture and (patch is None or block != patch[0]):
                    continue

                def hook(module, inputs, output, block=block):
                    hidden = output[0] if isinstance(output, tuple) else output
                    if capture:
                        captured[block] = hidden[0,-1].detach().cpu().clone()
                    if patch is not None and block == patch[0]:
                        calls[0] += 1
                        hidden = hidden.clone()
                        hidden[0,-1] = patch[1].to(device=hidden.device, dtype=hidden.dtype)
                        return (hidden,)+output[1:] if isinstance(output,tuple) else hidden
                    return output
                handles.append(layer.register_forward_hook(hook))

        try:
            if method == 'prefill_all' or not suffix_ids:
                register()
                ids = prompt_ids+suffix_ids
                state = self.model.model(input_ids=torch.tensor([ids],device=self.device),
                    use_cache=True, return_dict=True)
            else:
                assert method == 'cached_suffix'
                state = self.model.model(input_ids=torch.tensor([prompt_ids],device=self.device),
                    use_cache=True, return_dict=True)
                for index, token in enumerate(suffix_ids):
                    if index == len(suffix_ids)-1:
                        register()
                    cache = state.past_key_values
                    del state
                    state = self.model.model(input_ids=torch.tensor([[token]],device=self.device),
                        past_key_values=cache, use_cache=True, return_dict=True)
                    del cache
        finally:
            for handle in handles:
                handle.remove()
        if patch is not None and calls[0] != 1:
            raise RuntimeError(f'Expected one patch, observed {calls[0]}')
        logits = self.model.lm_head(state.last_hidden_state[:,-1,:])[0].float().cpu()
        info = {'method':method, 'functional_position':len(prompt_ids)+len(suffix_ids)-1,
            'prompt_tokens':len(prompt_ids), 'suffix_tokens':len(suffix_ids),
            'input_token_sha256':object_hash(prompt_ids+suffix_ids),
            'patch_calls':calls[0], 'next':metrics(logits,self.tok)}
        if capture:
            assert len(captured) == self.n_layers
            raw = torch.stack([captured[i] for i in range(1,self.n_layers+1)])
            projected = self.model.lm_head(self.model.model.norm(raw.to(self.device))).float().cpu()
            error = float((projected[-1]-logits).abs().max())
            if not torch.allclose(projected[-1],logits,atol=.3,rtol=.01):
                raise RuntimeError(f'Final readout self-check failed: {error}')
            info['final_lens_max_abs_error'] = error
            info['layer_readouts'] = [dict(block=i+1,**metrics(x,self.tok)) for i,x in enumerate(projected)]
            info['raw_vectors'] = raw
            info['final_normalized_vector'] = state.last_hidden_state[0,-1].detach().cpu().clone()
            del projected, raw
        return state, logits, info

    @torch.inference_mode()
    def generate(self, state, max_new, expected_cycle=None):
        output, trace = [], []
        stop = 'max_new_tokens'
        for step in range(max_new):
            logits = self.model.lm_head(state.last_hidden_state[:,-1,:])[0].float().cpu()
            token = int(logits.argmax())
            output.append(token)
            trace.append({'step':step, 'id':token, 'token':self.tok.decode([token]),
                'logit':float(logits[token]),
                'logprob':float(logits[token]-torch.logsumexp(logits,0))})
            if token in EOS:
                stop = 'eos'
                break
            if step+1 == max_new:
                break
            cache = state.past_key_values
            del state
            state = self.model.model(input_ids=torch.tensor([[token]],device=self.device),
                past_key_values=cache,use_cache=True,return_dict=True)
            del cache
        result = {'generated_token_ids':output, 'gen':self.tok.decode(output,skip_special_tokens=True),
            'trace':trace, 'stop_reason':stop, 'max_new_tokens':max_new}
        if expected_cycle:
            matched = 0
            for i,t in enumerate(output):
                if t != expected_cycle[i%len(expected_cycle)]:
                    break
                matched += 1
            result['same_cycle_prefix_tokens'] = matched
            result['same_cycle_full_copies'] = matched//len(expected_cycle)
            result['diverged_within_window'] = matched<len(output)
        return result

    @torch.inference_mode()
    def score_cycle(self, state, unit):
        scores = []
        for index, expected in enumerate(unit):
            logits = self.model.lm_head(state.last_hidden_state[:,-1,:])[0].float().cpu()
            lp = logits.log_softmax(-1)
            chosen = int(logits.argmax())
            scores.append({'offset':index,'id':expected,'token':self.tok.decode([expected]),
                'logprob':float(lp[expected]), 'greedy_id':chosen, 'greedy_matches':chosen==expected,
                'eos_probability':float(lp[sorted(EOS)].exp().sum())})
            if index+1 == len(unit):
                break
            cache = state.past_key_values
            del state
            state = self.model.model(input_ids=torch.tensor([[expected]],device=self.device),
                past_key_values=cache,use_cache=True,return_dict=True)
            del cache
        total = sum(s['logprob'] for s in scores)
        return {'token_scores':scores,'total_logprob':total,'mean_logprob':total/len(unit),
                'mean_token_probability':sum(math.exp(s['logprob']) for s in scores)/len(unit),
                'token_winner_rate':sum(s['greedy_matches'] for s in scores)/len(unit),
                'all_greedy_matches':all(s['greedy_matches'] for s in scores)}


def cleanup():
    gc.collect()
    torch.mps.empty_cache()
