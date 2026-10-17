"""Conservative literal-span weighting; not a semantic quality classifier."""
import re
from collections import Counter

PROTECTED = re.compile(r"\[[^\[\]]*\]|\$[^$\r\n]+\$|@[^@!\s]+!|#!|#[A-Za-z_][A-Za-z_0-9]*(?::[\w.+-]+)?(?:;[A-Za-z_][A-Za-z_0-9]*(?::[\w.+-]+)?)*")
PRONOUN = re.compile(r"\.(?:GetSheHe|GetHerHis|GetHerHim|GetHerselfHimself|GetHersHis|GetHimHer|GetHeShe|GetHisHer)(?:\||\])")
NUMBER = re.compile(r"(?<![A-Za-z_0-9.])[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?(?![A-Za-z_0-9.])")


def spans(text):
    result = []
    hidden = list(text)
    for m in PROTECTED.finditer(text):
        hidden[m.start():m.end()] = ' ' * (m.end()-m.start())
        raw = m.group()
        kind = ('bracket' if raw.startswith('[') else 'reference' if raw.startswith('$')
                else 'icon' if raw.startswith('@') else 'markup')
        if kind != 'markup' and not PRONOUN.search(raw):
            result.append({'start': m.start(), 'end': m.end(), 'kind': kind, 'text': raw})
    for m in NUMBER.finditer(''.join(hidden)):
        result.append({'start': m.start(), 'end': m.end(), 'kind': 'number', 'text': text[m.start():m.end()]})
    return sorted(result, key=lambda r: r['start'])


def matched_target_spans(source, target):
    src, tgt = spans(source), spans(target)
    sc, tc = [Counter((x['kind'], x['text']) for x in values) for values in [src, tgt]]
    # Weight only literals with identical multiplicity in the original source
    # and original project reference. Other targets stay supervised at weight1.
    return [x for x in tgt if sc[(x['kind'], x['text'])] == tc[(x['kind'], x['text'])] and sc[(x['kind'], x['text'])] > 0]


def review_flags(source, translation):
    src, tgt = [Counter((x['kind'], x['text']) for x in spans(text)) for text in [source, translation]]
    return {'missing_literals': [{'kind': k, 'text': t, 'count': n} for (k,t),n in (src-tgt).items()],
            'added_literals': [{'kind': k, 'text': t, 'count': n} for (k,t),n in (tgt-src).items()],
            'not_semantic_truth': True,
            'number_conversion_or_grammar_can_be_legitimate': True}


def weights_for_conversation(tokenizer, conversation, template_kwargs, target_spans, factor):
    full = tokenizer.apply_chat_template(conversation, tokenize=False, add_generation_prompt=False, **template_kwargs)
    prefix = tokenizer.apply_chat_template(conversation[:-1], tokenize=False, add_generation_prompt=True, **template_kwargs)
    target = conversation[-1]['content']
    rendered_target=target.strip()
    leading_trim=len(target)-len(target.lstrip())
    assert full.startswith(prefix + rendered_target), 'Unexpected target transformation by training template'
    offset_base=len(prefix)-leading_trim
    enc = tokenizer(full, add_special_tokens=False, return_offsets_mapping=True)
    prefix_ids = tokenizer.apply_chat_template(conversation[:-1], tokenize=True, return_dict=False, add_generation_prompt=True, **template_kwargs)
    full_ids = tokenizer.apply_chat_template(conversation, tokenize=True, return_dict=False, add_generation_prompt=False, **template_kwargs)
    assert enc['input_ids'] == full_ids and full_ids[:len(prefix_ids)] == prefix_ids
    absolute = [(offset_base+s['start'], offset_base+s['end']) for s in target_spans]
    weights, marked = [], []
    for i,(start,end) in enumerate(enc['offset_mapping']):
        if i < len(prefix_ids):
            continue
        hit = any(start < hi and end > lo for lo,hi in absolute)
        weights.append(factor if hit else 1.0)
        if hit:
            marked.append({'target_index':i-len(prefix_ids),'start':max(0,start-offset_base),
                           'end':min(len(target),end-offset_base), 'token_id':full_ids[i]})
    assert len(weights) == len(full_ids)-len(prefix_ids)
    assert all(weights[j] == 1 for j,t in enumerate(full_ids[len(prefix_ids):]) if t in tokenizer.all_special_ids)
    for lo,hi in absolute:
        # Every character is covered by at least one supervised token. Offsets
        # may overlap for byte tokens, but no target character is silently lost.
        for c in range(lo,hi):
            assert any(a <= c < b for a,b in enc['offset_mapping'][len(prefix_ids):])
    return {'template_whitespace_trim':{'leading':leading_trim,'trailing':len(target)-len(target.rstrip())},'tokens':full_ids,'prefix':len(prefix_ids),'weights':weights,'marked_tokens':marked,
            'weighted_token_count':sum(w != 1 for w in weights),'weight_sum':sum(weights)}
