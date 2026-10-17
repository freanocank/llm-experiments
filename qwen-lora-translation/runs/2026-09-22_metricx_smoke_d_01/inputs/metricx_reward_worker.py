#!/usr/bin/env python3
"""Offline full-input MetricX service, using the verified device-only patch."""
import argparse
from contextlib import redirect_stdout
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
import traceback

os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
from metricx_rewards import combine
from sft_support import sha

ROOT = Path(__file__).resolve().parents[1]
PATCH_SHA = '6989150b6a1dc87e24b3e3738cd8f3d6444cc72fe4a45739362ea431325333a0'


class Scorer:
    def __init__(self, device):
        import torch
        from transformers import AutoTokenizer
        self.torch, self.device = torch, device
        torch.set_num_threads(4)
        torch.manual_seed(42)
        for name in ('metricx_weights_20260922.local.json', 'metricx_tokenizer_20260922.local.json'):
            receipt = json.loads((ROOT/'resources'/name).read_text())
            for item in receipt['files']:
                if sha(item['path']) != item['sha256']:
                    raise ValueError('MetricX resource hash changed: '+item['file'])
        patch = ROOT/'reports/metricx-preflight-20260922/metricx_models_device.py'
        if sha(patch) != PATCH_SHA:
            raise ValueError('Verified MetricX implementation changed')
        spec = importlib.util.spec_from_file_location('verified_metricx', patch)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        self.tokenizer = AutoTokenizer.from_pretrained(str(Path.home()/'Models/metrics/mt5-xl-tokenizer'), local_files_only=True)
        model, info = module.MT5ForRegression.from_pretrained(
            str(Path.home()/'Models/metrics/metricx-24-large-bf16'), local_files_only=True,
            torch_dtype=torch.float32, output_loading_info=True)
        if any(info[k] for k in ('missing_keys', 'unexpected_keys', 'mismatched_keys', 'error_msgs')):
            raise ValueError('MetricX loading did not exactly match the checkpoint')
        self.model = model.eval().to(device)

    def encode(self, sample):
        text = f"source: {sample['src']} candidate: {sample['mt']} reference: {sample['ref']}"
        ids = self.tokenizer.encode(text, add_special_tokens=True, truncation=False)
        if len(ids) > 1536:
            raise ValueError(f'MetricX full input has {len(ids)} tokens, exceeds 1536; preserve and stop before update')
        if ids[-1] != self.tokenizer.eos_token_id:
            raise ValueError('MetricX formatted input is missing its terminal EOS')
        return ids

    def scores(self, samples):
        # Validate the entire group before inference; no candidate filtering.
        encoded = [self.encode(sample) for sample in samples]
        values = []
        for ids in encoded:
            tensor = self.torch.tensor([ids[:-1]], dtype=self.torch.long, device=self.device)
            with self.torch.inference_mode():
                value = self.model(input_ids=tensor, attention_mask=self.torch.ones_like(tensor), use_cache=False).predictions
            score = float(value.detach().cpu().item())
            if not 0 <= score <= 25:
                raise ValueError('Nonfinite or invalid MetricX score')
            values.append(score)
        return values, [len(ids) for ids in encoded]


def send(value):
    print(json.dumps(value, ensure_ascii=False, allow_nan=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cpu', 'mps'), default='mps')
    args = parser.parse_args()
    start = time.monotonic()
    with redirect_stdout(sys.stderr):
        scorer = Scorer(args.device)
    send({'status': 'ready', 'metric': 'MetricX-24-Hybrid-Large', 'dtype': 'float32',
          'input_limit_including_eos': 1536, 'device': args.device, 'load_seconds': time.monotonic()-start})
    for line in sys.stdin:
        try:
            request = json.loads(line)
            if request['op'] == 'close':
                send({'status': 'closed'})
                break
            start = time.monotonic()
            with redirect_stdout(sys.stderr):
                if request['op'] == 'reward':
                    if request.get('output_overflow_policy') != 'preserve_and_fail':
                        raise ValueError('Only complete-input rewards are authorized')
                    samples = [{'src': request['source'], 'ref': request['reference'], 'mt': t.strip()} for t in request['candidates']]
                    values, lengths = scorer.scores(samples)
                    result = combine(request['reference'], request['candidates'], values, request['diversity_weight'])
                    for row, length in zip(result['candidates'], lengths):
                        row['metricx_formatted_tokens'] = length
                elif request['op'] == 'score':
                    values, lengths = scorer.scores(request['samples'])
                    result = {'scores': values, 'input_tokens_including_eos': lengths,
                              'quality': [1-v/25 for v in values], 'metric': 'MetricX', 'lower_is_better': True}
                    if request.get('lexical_metrics'):
                        import sacrebleu
                        hypotheses = [r['mt'] for r in request['samples']]
                        references = [r['ref'] for r in request['samples']]
                        result['BLEU'] = sacrebleu.corpus_bleu(hypotheses, [references], tokenize='zh', smooth_method='exp').score
                        result['chrF'] = sacrebleu.corpus_chrf(hypotheses, [references], char_order=6, word_order=0, beta=2).score
                else:
                    raise ValueError('Unknown operation')
            send({'status': 'ok', **result, 'seconds': time.monotonic()-start})
        except Exception as error:
            traceback.print_exc(file=sys.stderr)
            send({'status': 'error', 'error': type(error).__name__, 'message': str(error)})
            break


if __name__ == '__main__':
    main()
