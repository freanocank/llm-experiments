"""On-policy group sampling and completion-only clipped GRPO objective."""
import time
import mlx.core as mx
import numpy as np

EOS = (248044,248046)


def clipped_loss(logp, old_logp, advantage, epsilon=.2):
    ratio = mx.exp(logp-old_logp)
    return -mx.minimum(ratio*advantage,mx.clip(ratio,1-epsilon,1+epsilon)*advantage).mean()


def token_logp(model, tokens, prefix, temperature):
    logits = model.language_model(tokens[:,:-1]).logits[:,prefix-1:,:].astype(mx.float32)/temperature
    targets = tokens[:,prefix:,None]
    return (mx.take_along_axis(logits,targets,axis=-1).squeeze(-1)-mx.logsumexp(logits,axis=-1)).reshape(-1)


def policy_loss(model, tokens, prefix, old_logp, advantage, temperature):
    current = token_logp(model,tokens,prefix,temperature)
    ratio = mx.exp(current-old_logp)
    loss = clipped_loss(current,old_logp,advantage)
    # MLX differentiates the first return element only; auxiliaries are logged.
    return loss, (mx.max(mx.abs(current-old_logp)), mx.mean((ratio<.8)|(ratio>1.2)),
                  mx.mean(mx.abs(current-old_logp)))


def sample_group(model, tokenizer, prefix, group_size, temperature, max_tokens, seed):
    """Batch same-source rollouts. Finished rows are masked from saved sequences."""
    model.eval()
    mx.random.seed(seed)
    cache = model.language_model.make_cache()
    x = mx.array([prefix]*group_size,dtype=mx.int32)
    ids, logps = [[] for _ in range(group_size)], [[] for _ in range(group_size)]
    done = [False]*group_size
    start = time.monotonic()
    for _ in range(max_tokens):
        logits = model.language_model(x,cache=cache).logits[:,-1,:].astype(mx.float32)/temperature
        selected = mx.random.categorical(logits,axis=-1)
        selected_logp = mx.take_along_axis(logits,selected[:,None],axis=-1).squeeze(-1)-mx.logsumexp(logits,axis=-1)
        mx.eval(selected,selected_logp)
        values, probabilities = selected.tolist(), selected_logp.tolist()
        for i,(token,probability) in enumerate(zip(values,probabilities)):
            if done[i]:
                continue
            ids[i].append(int(token))
            logps[i].append(float(probability))
            done[i] = token in EOS
        if all(done):
            break
        x = selected[:,None]
    elapsed = time.monotonic()-start
    del cache,x
    return [{'completion_ids':tokens,'old_logp':probs,
        'raw_text':tokenizer.decode(tokens[:-1] if stop else tokens,skip_special_tokens=False),
        'stop_reason':'eos' if stop else 'max_tokens',
        'stop_token_id':tokens[-1] if stop else None,
        'completion_tokens_including_eos':len(tokens),'group_sampling_seconds':elapsed}
        for tokens,probs,stop in zip(ids,logps,done)]


def check_math():
    # Correct clipping behavior for positive and negative advantages.
    cases = [(1.4,1.,-1.2),(.6,-1.,.8),(1.0,1.,-1.0),(1.0,-1.,1.0)]
    for ratio,advantage,expected in cases:
        value = clipped_loss(mx.array([np.log(ratio)]),mx.array([0.]),advantage)
        if abs(value.item()-expected)>1e-6:
            raise AssertionError('Clipped policy objective is incorrect')
    gradient = mx.grad(lambda x:clipped_loss(x,mx.array([0.]),1.))(mx.array([0.]))
    if not gradient.item()<0:
        raise AssertionError('Gradient should increase probability for positive advantage')
    zero = mx.grad(lambda x:clipped_loss(x,mx.array([0.]),0.))(mx.array([0.]))
    if zero.item()!=0:
        raise AssertionError('Equal group rewards must create no policy gradient')
    return {'clipping_cases':len(cases),'gradient_direction':True,'zero_advantage_gradient':True}
