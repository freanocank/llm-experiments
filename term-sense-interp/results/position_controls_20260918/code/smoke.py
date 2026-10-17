from __future__ import annotations

import gc
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from run import Decoder, ROOT, _save, load_jsonl, torch, AutoTokenizer, AutoModelForCausalLM

OUT = Path(__file__).resolve().parents[1]


def main():
    target_dir = OUT / 'technical_v1'
    target_dir.mkdir(exist_ok=False)
    design = json.loads((OUT/'frozen/design.json').read_text())
    source = {r['record_id']:r for r in load_jsonl(OUT/'frozen/observations.jsonl')}
    identity = dict(started_utc=datetime.now(timezone.utc).isoformat(), pid=os.getpid(), model_path=design['model']['model_path'], precision='bfloat16', device='mps', technical_only=True,
                    code_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((OUT/'code').glob('*.py'))}, frozen_integrity=json.loads((OUT/'frozen/integrity.json').read_text()))
    _save(target_dir/'identity.json', identity)
    started = time.time()
    result = dict(status='running', checks=[])
    _save(target_dir/'checks.json', result)
    try:
        torch.set_num_threads(4)
        tok = AutoTokenizer.from_pretrained(design['model']['model_path'], local_files_only=True)
        model = AutoModelForCausalLM.from_pretrained(design['model']['model_path'], dtype=torch.bfloat16, local_files_only=True, low_cpu_mem_usage=True).to('mps').eval()
        decoder = Decoder(model,tok,'mps',25,32,True)
        baseline, capture = decoder.generate(source['support__game_s0_everyday'])
        old = next(r for r in load_jsonl(ROOT/'results/replication_20260918/runs/qwen7b_base_plain/observations.jsonl') if r['record_id']=='support__game_s0_everyday')
        assert baseline['generated_token_ids'] == old['generated_token_ids'] and baseline['first']['margin'] == old['first']['margin']
        assert len(capture['vectors']) == 4 and len(baseline['layer_readouts']) == 28
        assert baseline['block'] == 25
        result['checks'].append(dict(kind='baseline_and_capture', original_output=baseline['gen_first_line'], D=baseline['first']['margin'], prior_tokens_and_D_exact=True, captured_vectors=4, profiled_blocks=28))
        with torch.inference_mode():
            ids = torch.tensor([baseline['prompt_token_ids']],device='mps')
            reference = model(ids,logits_to_keep=1).logits[0,-1].float().cpu()
        e,g = baseline['first']['everyday_token_id'],baseline['first']['gaming_token_id']
        assert int(reference.argmax()) == baseline['first']['selected_token_id']
        error = abs(float(reference[g]-reference[e])-baseline['first']['margin'])
        assert error <= .125
        result['reference_margin_error'] = error
        decoder.profile_layers = False
        for block in [14,25]:
            for position in ['term','answer']:
                record = dict(source['support__game_s0_everyday'], block=block, position_name=position)
                vector = capture['vectors'][f'support__game_s0_everyday__b{block}__{position}']
                row,_ = decoder.generate(record, vector)
                assert row['generated_token_ids'] == baseline['generated_token_ids']
                assert row['first']['margin'] == baseline['first']['margin']
                assert row['changed_positions'] == [] and row['hook_calls'] == 1
                result['checks'].append(dict(kind='self', block=block, position=position, tokens_exact=True, D_exact=True, changed_positions=[]))
        donor_record = dict(source['support__game_s1_everyday'], block=28, position_name='term')
        _, donor_capture = decoder.generate(donor_record)
        target_record = dict(source['support__game_s0_everyday'], block=28, position_name='term')
        negative,_ = decoder.generate(target_record, donor_capture['original'])
        assert negative['intervention_distance'] > 0
        assert negative['changed_positions'] == [[0,target_record['positions']['term']['token_index']]]
        assert negative['generated_token_ids'] == baseline['generated_token_ids'] and negative['first']['margin'] == baseline['first']['margin']
        result['checks'].append(dict(kind='final_block_term_negative_control', block=28, position='term', nonzero_distance=negative['intervention_distance'], tokens_exact=True, D_exact=True, changed_positions=negative['changed_positions']))
        result.update(status='passed', elapsed_seconds=round(time.time()-started,2), finished_utc=datetime.now(timezone.utc).isoformat())
        _save(target_dir/'checks.json', result)
        print(json.dumps(result, ensure_ascii=False), flush=True)
        del model, decoder, capture, donor_capture, reference
        gc.collect()
        torch.mps.empty_cache()
    except Exception as exc:
        result.update(status='failed',error=f'{type(exc).__name__}: {exc}',elapsed_seconds=round(time.time()-started,2))
        _save(target_dir/'checks.json', result)
        raise


if __name__ == '__main__':
    main()
