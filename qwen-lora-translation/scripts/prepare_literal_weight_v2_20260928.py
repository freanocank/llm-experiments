"""One source-preserving package for a paired literal-weighted SFT pilot."""
import hashlib
import json
import random
import shutil
import unicodedata
from collections import Counter
from pathlib import Path

from critical_spans_v2_20260928 import matched_target_spans, weights_for_conversation
from replay_pilot_support_20260927 import ROOT, read, read_jsonl, save, sha, item, utc

Q = ROOT / 'reports/literal-weight-queue-20260928-v2'
OLD = ROOT / 'data/prepared/ek2-expanded-sft-v2-lore-ui'
NEW = ROOT / 'data/prepared/ek2-literal-weight-v2-20260928'
PROTOCOL = ROOT / 'configs/literal_weight_v2_20260928.json'
EXCLUDED = {
    'EK2-d77532cceb36c8399349': 'under 46 -> equivalent to 46: omitted upper-bound relation',
    'EK2-0599b613c32574451e57': 'no longer possible -> unlikely: changed impossibility into probability',
    'EK2-65c3aaff0678c8028a18': 'accumulating wisdom and experience -> 演算智慧与试验: lexical meaning changed',
    'EK2-4ac5a4af1d47d561e46d': 'Jester festival reference omits games with humorous rewards',
}


def priority(row):
    return hashlib.sha256(('literal42:' + row['segment_id']).encode()).hexdigest()


def main():
    assert not Q.exists() and not NEW.exists() and not PROTOCOL.exists()
    rows, messages = read_jsonl(OLD/'canonical/train_sft.jsonl'), read_jsonl(OLD/'training/sft/train.jsonl')
    assert len(rows) == len(messages) == 6928
    assert sha(OLD/'canonical/train_sft.jsonl') == '4957f1a525bd2afa6d230f1f63e3b583ba962dfdfc822185c818a095ca0cd3f3'
    by_id = {r['segment_id']: (r, msg) for r, msg in zip(rows, messages)}
    features = {r['segment_id']: matched_target_spans(r['source'], r['target']) for r in rows}
    usable = [r for r in rows if r['segment_id'] not in EXCLUDED]
    rare = [r for r in usable if any(x['kind'] in ['number','icon'] for x in features[r['segment_id']])]
    rare_ids = {r['segment_id'] for r in rare}
    variable = sorted([r for r in usable if r['segment_id'] not in rare_ids and features[r['segment_id']]], key=priority)[:128]
    ordinary = sorted([r for r in usable if not features[r['segment_id']]], key=priority)[:256-len(rare)-len(variable)]
    chosen = rare + variable + ordinary
    assert len(chosen) == len({r['segment_id'] for r in chosen}) == 256
    assert all(r['synthetic'] is False for r in chosen)
    random.Random(42).shuffle(chosen)
    # Audit only after selection: any overlap aborts the entire attempt. No held-out
    # target or score participates in choosing training examples.
    norm = lambda s: ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
    heldout_checks = []
    for split, path in [('valid200', OLD/'canonical/valid.jsonl'),
                        ('exposed_regression300', ROOT/'data/prepared/ek2-real-v0.1/canonical/test.jsonl')]:
        held = read_jsonl(path)
        for label, fun in [('ids',lambda r:r['segment_id']),('groups',lambda r:r['leakage_group_id']),('normalized_sources',lambda r:norm(r['source']))]:
            overlap = {fun(r) for r in chosen} & {fun(r) for r in held}
            assert not overlap, (split,label,overlap)
        heldout_checks.append({'split':split,'rows':len(held),'id_group_normalized_source_overlap':0,'source':item(path)})
    Q.mkdir(); NEW.mkdir()
    for folder in ['canonical','training/sft']:(NEW/folder).mkdir(parents=True)
    for file in ['canonical/valid.jsonl','training/sft/valid.jsonl','prompt.json']:
        shutil.copyfile(OLD/file,NEW/file)
    for name, data in [('canonical/train_sft.jsonl',chosen),('training/sft/train.jsonl',[by_id[r['segment_id']][1] for r in chosen])]:
        with (NEW/name).open('x') as f:
            for row in data:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    from transformers import AutoTokenizer
    from sft_support import serialize_data
    tokenizer = AutoTokenizer.from_pretrained('/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit', local_files_only=True, trust_remote_code=False)
    serialized = serialize_data(NEW,tokenizer,'train_sft')
    kwargs = read(NEW/'prompt.json')['chat_template_kwargs']
    masks = []
    for row, data in zip(chosen,serialized):
        spans = features[row['segment_id']]
        mask = weights_for_conversation(tokenizer,by_id[row['segment_id']][1]['messages'],kwargs,spans,2.0)
        assert mask['tokens'] == data['tokens'] and mask['prefix'] == data['prefix']
        assert len(mask['weights']) == row['tokens']['supervised']
        masks.append({'segment_id':row['segment_id'],'target_spans':spans,**mask})
    save(NEW/'loss-masks.json',masks,exclusive=True)
    save(NEW/'selection.json',{'utc':utc(),'ids':[r['segment_id'] for r in chosen],
         'source':item(OLD/'canonical/train_sft.jsonl'),'rare_number_or_icon_rows':len(rare),
         'other_literal_rows':len(variable),'ordinary_rows':len(ordinary),
         'source_reference_rewrites':0,'semantic_gold_certified':False,
         'selection':'All original exact-match number/icon rows after four model-reviewed exclusions; 128 other exact-literal rows and remaining ordinary rows by SHA priority; shuffle seed42.',
         'exclusions':[{'segment_id':sid,'reason':reason,'source':by_id[sid][0]['source'],'target':by_id[sid][0]['target'],
                        'review':'assistant judgment, not independent human gold'} for sid,reason in EXCLUDED.items()],
         'heldout_checks':heldout_checks,'challenge_text_read':False,
         'challenge_isolation':'Subset of unchanged SFT6928, whose frozen partition isolation was previously audited; challenge is not opened.'},exclusive=True)
    count = Counter(x['kind'] for m in masks for x in m['target_spans'])
    statistics={'rows':256,'supervised_tokens':sum(r['target_tokens'] for r in serialized),
                'complete_sequence_tokens':sum(len(r['tokens']) for r in serialized),
                'upweighted_tokens':sum(m['weighted_token_count'] for m in masks),
                'literal_span_counts':dict(count),'rare_rows':len(rare),'other_literal_rows':len(variable),'ordinary_rows':len(ordinary)}
    cfg = read(ROOT/'configs/replay_lr_20260928.json')
    for key in ['control_learning_rate','frozen_data','arms','dev_selection']:cfg.pop(key,None)
    cfg.update(created_utc=utc(), status='PREREGISTERED_BEFORE_NEW_UPDATES_AND_OUTPUTS',
        hypothesis='On identical real-data replay, twofold loss weight on original exact-match non-pronoun literals improves preservation without COMET/BLEU regression relative to uniform loss.',
        scope='EXPLORATORY_LITERAL_LOSS_ABLATION_ON_EXPOSED_DEVELOPMENT_AND_REGRESSION',
        learning_rate=2.5e-6, generation_run='runs/2026-09-28_literal_weight_generation_01',
        training_data='Same256 original authorized SFT6928 records for both arms, unchanged messages/targets/order; four recorded model-reviewed exclusions. No synthetic data.',
        selection_policy='Training-pool-only coverage selection in selection.json. Same new package requires a fresh uniform control; old replay scores are contextual controls, not an isolated weighting contrast.',
        loss='Uniform: original CE.mean(). Weighted: sum(w*CE)/sum(w) per row; w=2 on target tokens intersecting matched non-pronoun literal spans, else1, including EOS. Token boundary overlaps disclosed.',
        gradient_equivalence_probe='Before updates compare all-one weighted loss and all adapter gradients against legacy CE; verify nontrivial finite factor2 gradient effect; reset/save/reload first update.',
        metric_roles='Unchanged ordinary validation loss; full COMET/BLEU/chrF plus stopping/repetition and inspectable literal review flags. Flags are not semantic accuracy. GRPO reward is not modified.',
        dev_selection={'gates':['full COMET','zero caps','zero empty','zero large dynamic repetition','COMET point >= G_parent','BLEU point >= G_parent','raw syntax review count <= G_parent'],
            'order':'Higher development COMET then BLEU then key; no pass means none. Freeze before exposed regression outputs.','regression_reselection':False},
        weighting_success='Weighted vs same-data uniform: no decline in COMET/BLEU points and fewer literal-review candidates or stopping failures, with qualitative inspection. Descriptive intervals also required. No generalization or stable-superiority claim.',
        prior_exposure='Earlier dev200 and old test300 scores/errors were seen. Test300 is now regression only. Strategy is exploratory. challenge100 stays sealed.',
        confounding_limits=['Data coverage differs from old replay256; only new uniform-vs-weighted isolates objective.',
            'One parent and one order seed; no stability claim.','Literal token preservation cannot establish correct actor, negation or fluency.',
            'Original references are not semantic gold; four exclusions reflect model judgment.','Boundary BPE tokens can include adjacent non-literal characters; all masks saved.'])
    cfg['arms']={a:{'package':str(NEW.relative_to(ROOT)),'run':f'runs/2026-09-28_literal_weight_{a}_01',
                    'weight_factor':factor,'initial_loss_reference_run':'runs/2026-09-27_sft_replay_random_matched_01',**statistics}
                 for a,factor in [('uniform',1.0),('weighted',2.0)]}
    cfg['evaluation']['reference_systems']=['same-data fresh uniform endpoint','same-parent frozen GRPO42','original SFT','cached DeepSeek10','old replay endpoints (context only)']
    cfg['evaluation']['decision']='Primary contrast weighted minus identical-data uniform. Numerical support needs no COMET/BLEU point decline and fewer literal-review candidates or stopping failures, followed by qualitative inspection. Both endpoints reported; regression cannot select endpoints. Dev-only provisional gates separately recorded.'
    cfg['frozen_data']=[item(p) for p in sorted(NEW.rglob('*')) if p.is_file()]
    save(PROTOCOL,cfg,exclusive=True)
    save(Q/'plan.json',{'protocol':item(PROTOCOL),'order':['uniform','weighted'],'GPU_serial':True,'finite_queue_only':True,'automatic_monitoring':False,
         'after_training':'audit, dev200 generation and complete scoring, freeze decision, regression300 generation and complete scoring, independent audit, charts/Excel'},exclusive=True)
    save(Q/'data-preflight.json',{'status':'PASS','utc':utc(),**statistics,'all256_token_offset_masks_verified':True,
         'all_original_messages_and_targets_unchanged':True,'EOS_weight1':True,'prompt_loss_masked':True,'heldout_checks':heldout_checks},exclusive=True)
    save(Q/'state.json',{'stage':'DATA_PREPARED_RUNNER_NOT_YET_VERIFIED','utc':utc()},exclusive=True)
    print(json.dumps(statistics,ensure_ascii=False,indent=2))


if __name__ == '__main__':main()
