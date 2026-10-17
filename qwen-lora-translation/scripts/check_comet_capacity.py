#!/usr/bin/env python3
"""Read-only capacity and historical truncation audit; no policy updates."""
import argparse
import json
from pathlib import Path
import shutil

import torch

from grpo_reward_worker import Scorer
from sft_support import read_jsonl, sha, utc, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    scorer = Scorer('cpu')
    encoder = scorer.model.encoder
    table = encoder.model.embeddings.position_embeddings.weight
    observed_limit = encoder.max_positions-2
    capacity = {'checkpoint_sha256':sha(Path.home()/'Models/metrics/wmt22-comet-da/checkpoints/model.ckpt'),
        'encoder_config_max_position_embeddings':encoder.model.config.max_position_embeddings,
        'actual_position_embedding_shape':list(table.shape),
        'encoder_max_positions':encoder.max_positions,
        'tokenizer_model_max_length':encoder.tokenizer.model_max_length,
        'actual_prepare_sample_max_length':observed_limit}
    embedding_checks = []
    for size in (512,513,1024):
        # XLM-R padding_idx=1 gives non-pad positions2..N+1.
        positions = torch.arange(2,size+2).unsqueeze(0)
        try:
            torch.nn.functional.embedding(positions,table)
            result = 'accepted'
        except IndexError:
            result = 'IndexError'
        embedding_checks.append({'sequence_tokens':size,'highest_position':int(positions.max()),'result':result})
    if [r['result'] for r in embedding_checks] != ['accepted','IndexError','IndexError']:
        raise ValueError('Unexpected physical position capacity')
    fixture = 'This is a tokenizer capacity probe. '*200
    raw_count = len(encoder.tokenizer.encode(fixture,add_special_tokens=True,truncation=False))
    encoded = encoder.prepare_sample([fixture])
    capacity.update(embedding_checks=embedding_checks,fixture_raw_tokens=raw_count,
        fixture_actual_encoded_tokens=int(encoded['attention_mask'].sum()))
    if capacity['fixture_actual_encoded_tokens'] != observed_limit:
        raise ValueError('Prepared capacity differs from code')
    audits = []
    def audit(label,items):
        maximum = {'src':0,'mt':0,'ref':0}
        affected = []
        for identity,sample in items:
            lengths = scorer.lengths(sample)
            maximum = {k:max(maximum[k],v) for k,v in lengths.items()}
            if max(lengths.values()) > observed_limit:
                affected.append({'identity':identity,'tokens':lengths})
        audits.append({'scope':label,'records':len(items),'maximum_tokens':maximum,
                       'over_actual_preprocessing_limit':len(affected),'affected':affected})
    comparison = json.loads((root/'reports/validation-2026-09-22-v2/comparison.local.json').read_text())
    epochs = json.loads((root/'reports/sft-epochs-2026-09-22/comparison.local.json').read_text())
    params = json.loads((root/'reports/sft-ablation-2026-09-22/comparison.local.json').read_text())
    for data,arms in [(comparison,['base','sft','deepseek']),
                      (epochs,['sft_2','sft_3','sft_4']),
                      (params,['rank16','lr5e6'])]:
        for arm in arms:
            audit('completed_validation_'+arm,[(r['segment_id'],
                {'src':r['source'],'mt':r[arm],'ref':r['reference']}) for r in data])
    for path in sorted((root/'runs').glob('2026-09-22_grpo_*/outputs/rollouts.local.jsonl')):
        raw = read_jsonl(path)
        items = [(f"step{r['step']}/candidate{j+1}",
                  {'src':r['source'],'mt':c['raw_text'].strip(),'ref':r['reference']})
                 for r in raw for j,c in enumerate(r['candidates'])]
        audit(path.parent.parent.name,items)
    # Check the repaired guard and unchanged normal score on real historical text.
    sample = comparison[0]
    score = scorer.scores([{'src':sample['source'],'mt':sample['sft'],'ref':sample['reference']}])[0]
    check = {'new_cpu_score':score,'historical_mps_score':sample['sft_COMET'],
             'absolute_difference':abs(score-sample['sft_COMET'])}
    if check['absolute_difference'] > 1e-5:
        raise ValueError('Normal scoring changed beyond prior CPU/MPS precision tolerance')
    result = {'completed_utc':utc(),'capacity':capacity,'historical_audits':audits,
        'normal_score_check':check,'policy_updates':0,'final_test_text_access':False,
        'physical_embedding_probe_not_a_full_encoder_forward':True,
        'failed_step216_candidates_unavailable':True}
    write_json(output/'result.json',result)
    shutil.copyfile(__file__,output/'check_comet_capacity.py')
    print(json.dumps({'capacity':capacity,'audits':[{'scope':a['scope'],'records':a['records'],
        'over_limit':a['over_actual_preprocessing_limit']} for a in audits],
        'normal_score_check':check},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
