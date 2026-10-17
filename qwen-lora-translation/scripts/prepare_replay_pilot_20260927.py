"""Freeze a paired SFT replay experiment after exposed-test diagnosis.

Training selection uses only the old SFT pool and deterministic source features.
Both arms match module, supervised-token count per update and 256 updates.
"""
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
import shutil

from diagnose_replay_data_20260927 import features, findings
from sft_support import read_jsonl, sha, utc

ROOT = Path(__file__).resolve().parents[1]
Q = ROOT / 'reports/replay-pilot-queue-20260927'
PACKAGE = ROOT / 'data/prepared/ek2-expanded-sft-v2-lore-ui'
NEW = ROOT / 'data/prepared/ek2-replay-paired-v1-20260927'
PROTOCOL = ROOT / 'configs/replay_pilot_20260927.json'


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')


def main():
    assert not Q.exists() and not NEW.exists() and not PROTOCOL.exists()
    train = read_jsonl(PACKAGE / 'canonical/train_sft.jsonl')
    exported = read_jsonl(PACKAGE / 'training/sft/train.jsonl')
    assert len(train) == len(exported) == 6928
    by_id = {r['segment_id']: (r, msg) for r, msg in zip(train, exported)}
    buckets = defaultdict(list)
    for r in train:
        assert r['synthetic'] is False and not findings(r['source'],r['target'])['syntax_review_flags']
        buckets[(r['module'], r['tokens']['supervised'])].append(r['segment_id'])
    candidates = [r['segment_id'] for r in train if features(r['source'])['complex']]
    # Stable random priority within the training pool; no test text or scores.
    candidates.sort(key=lambda sid: hashlib.sha256(('target42:'+sid).encode()).hexdigest())
    used_target, used_control, pairs = set(), set(), []
    rng = random.Random(20260927)
    for sid in candidates:
        r, _ = by_id[sid]
        peers = sorted(x for x in buckets[(r['module'],r['tokens']['supervised'])]
                       if x != sid and x not in used_control)
        if not peers:
            continue
        other = rng.choice(peers)
        used_target.add(sid);used_control.add(other)
        pairs.append({'targeted': sid,'random_matched':other,'module':r['module'],
                      'supervised_tokens':r['tokens']['supervised']})
        if len(pairs) == 256:break
    assert len(pairs)==256 and len(used_target)==len(used_control)==256
    random.Random(42).shuffle(pairs)
    Q.mkdir(); NEW.mkdir()
    arms = {}
    for arm in ['random_matched','targeted']:
        package=NEW/arm
        for folder in ['canonical','training/sft']:(package/folder).mkdir(parents=True,exist_ok=True)
        for src,dst in [('canonical/valid.jsonl','canonical/valid.jsonl'),('training/sft/valid.jsonl','training/sft/valid.jsonl'),('prompt.json','prompt.json')]:
            shutil.copyfile(PACKAGE/src,package/dst)
        chosen=[by_id[p[arm]] for p in pairs]
        for name,data in [('canonical/train_sft.jsonl',[r for r,m in chosen]),('training/sft/train.jsonl',[m for r,m in chosen])]:
            with (package/name).open('x') as f:
                for r in data:f.write(json.dumps(r,ensure_ascii=False)+'\n')
        arms[arm]={'package':str(package.relative_to(ROOT)),
                   'run':'runs/2026-09-27_sft_replay_'+arm+'_01',
                   'rows':256,'supervised_tokens':sum(r['tokens']['supervised'] for r,m in chosen),
                   'complete_sequence_tokens':sum(r['tokens']['complete'] for r,m in chosen),
                   'complex_rows':sum(features(r['source'])['complex'] for r,m in chosen),
                   'module_counts':dict(Counter(r['module'] for r,m in chosen))}
    assert arms['targeted']['supervised_tokens']==arms['random_matched']['supervised_tokens']
    assert arms['targeted']['module_counts']==arms['random_matched']['module_counts']
    write(NEW/'paired_order.json',{'pairs':pairs,'cross_arm_shared_unique_ids':len(used_target&used_control),
                                 'pairwise_same_module_and_supervised_tokens':True})
    frozen=[{'path':str(f.relative_to(ROOT)),'sha256':sha(f)} for f in NEW.rglob('*') if f.is_file()]
    initializer=ROOT/'adapters/2026-09-24_metricx_strong_sft_low_lr_01/step-0750'
    config={'created_utc':utc(),'status':'PREREGISTERED_BEFORE_NEW_UPDATES_AND_OUTPUTS',
        'hypothesis':'At fixed pretrained GRPO seed42, targeted complex-variable SFT replay improves variable/stopping reliability more than module/target-token-matched random replay without semantic loss.',
        'scope':'POST_TEST_EXPLORATORY_REPAIR_NOT_INDEPENDENT_CONFIRMATION',
        'initializer':str(initializer.relative_to(ROOT)),
        'initializer_sha256':sha(initializer/'adapters.safetensors'),
        'initializer_selection':'Original first half-LR GRPO branch, fixed seed42 step750; not the best test seed. Same exact initializer for both arms.',
        'base_model':'/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit',
        'base_sha256':'5fb9acd0246866381cf8c5c354c6db1019f6498eec4ccb4f5edcc71ffeacb2db',
        'arms':arms,'steps':256,'rank':16,'layers':32,'scale':20,'dropout':0,
        'learning_rate':2.5e-6,'optimizer':'fresh Adam in BOTH SFT arms; beta=.9,.999 eps=1e-8 bias_correction=True',
        'gradient_clip':1.0,'batch_size':1,'seed':42,'max_training_sequence':1024,
        'truncation':False,'loss':'exact complete assistant suffix including EOS, mean per record',
        'checkpoints':[128,256],'selection':'fixed final256 in both arms; midpoint is diagnostics only, no endpoint reselection',
        'technical_probe':'One reversible update, save/reload/replay equality; discard probe and reset original adapter/fresh Adam before step1.',
        'validation':'all200 original dev at step0/128/256; same prompt and references',
        'inference':'greedy native precision MLX_ENABLE_TF32=1 max512 no penalties unchanged source-only messages',
        'evaluation':{'dev_rows':200,'exposed_regression_rows':300,'new_API_calls':0,
            'primary_repair_checks':['caps','empty','large dynamic repetition','raw syntax review counts with qualitative inspection'],
            'quality':['full COMET','full corpus BLEU zh','chrF'],
            'reference_systems':['frozen SFT','frozen GRPO seed42','cached DeepSeek'],
            'COMET_overflow':'retain complete outputs; withhold entire affected system COMET; no truncation, subset mean, replacement score or fabricated penalty',
            'decision':'Report both endpoints. A repair lead requires fewer objective stopping/repetition failures, no increase in structural review candidates after inspection, and no COMET/BLEU point decline vs the matched random arm. Otherwise inconclusive/negative. All exploratory, not broad superiority.',
            'uncertainty':'paired leakage-group bootstrap2000 seed42, descriptive; dev reuse and post-test strategy explicitly disclosed'},
        'training_data':'original authorized SFT6928 only; no synthetic data, rewrites, test references or API-generated targets',
        'selection_policy':'source has a bracketed function call OR >=4 bracket tokens; random peers sampled within exact module and supervised-token bucket; arms may overlap, recorded; no reference/output-based selection',
        'confounding_limits':['Matched supervised tokens and updates, not equal wall time or prefix-token FLOPs.',
            'Long source structure and wording remain part of the targeted selection treatment.',
            'One common parent and one replay seed; no future-seed stability claim.',
            'Original references lack independent semantic/source-version certification.'],
        'challenge':'NOT_OPENED','no_automatic_monitoring':True,'max_metal_memory_GiB':16,
        'frozen_data':frozen}
    write(PROTOCOL,config)
    write(Q/'plan.json',{'protocol':str(PROTOCOL.relative_to(ROOT)), 'protocol_sha256':sha(PROTOCOL),
        'finite_order':['random_matched','targeted'],'train_and_generate_serial':True,
        'then':'score full outputs, independent CPU audit, plots and archival','no_recurring_automation':True})
    write(Q/'state.json',{'stage':'PREPARED_NOT_TRAINED','utc':utc()})
    print(json.dumps({'arms':arms,'overlap':len(used_target&used_control),'protocol':str(PROTOCOL)},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
