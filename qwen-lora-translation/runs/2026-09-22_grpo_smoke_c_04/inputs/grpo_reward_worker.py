#!/usr/bin/env python3
"""Private stdin/stdout COMET service in the isolated evaluation environment."""
import argparse
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import sys
import time
import traceback

os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
os.environ['TOKENIZERS_PARALLELISM']='false'

from grpo_rewards import combine
from sft_support import sha


class Scorer:
    def __init__(self, device):
        import torch
        from comet.models.regression.regression_metric import RegressionMetric
        self.torch = torch
        torch.manual_seed(42)
        torch.set_num_threads(6)
        checkpoint = Path.home()/'Models/metrics/wmt22-comet-da/checkpoints/model.ckpt'
        if sha(checkpoint) != 'e213091cde220f97b89f8bdfa750c458cfea741ad62affb455b59900210ff2af':
            raise ValueError('COMET checkpoint hash changed')
        payload = torch.load(checkpoint,map_location='cpu',weights_only=True,mmap=True)
        hparams = {**payload['hyper_parameters'],
            'pretrained_model':str(Path.home()/'Models/metrics/xlm-roberta-large-tokenizer'),
            'load_pretrained_weights':False, 'local_files_only':True}
        if hparams.pop('class_identifier') != 'regression_metric':
            raise ValueError('Unexpected checkpoint type')
        model = RegressionMetric(**hparams)
        state = dict(payload['state_dict'])
        expected, buffers = model.state_dict(), dict(model.named_buffers())
        for name in set(state)-set(expected):
            if not name.endswith('.position_ids') or name not in buffers or not torch.equal(state[name],buffers[name]):
                raise ValueError('Unexpected checkpoint tensor: '+name)
            del state[name]
        model.load_state_dict(state,strict=True)
        model.eval()
        model.mc_dropout = 0
        model.caching = False
        model.to(device)
        self.model, self.device = model, device

    def lengths(self, sample):
        return {k:len(self.model.encoder.tokenizer.encode(sample[k],add_special_tokens=True))
                for k in ('src','mt','ref')}

    def scores(self, samples):
        for sample in samples:
            if any(n > 512 for n in self.lengths(sample).values()):
                raise ValueError('COMET input would be truncated; stop instead of silently scoring a prefix')
        result = []
        for offset in range(0,len(samples),4):
            batch = self.model.prepare_sample(samples[offset:offset+4],stage='predict')
            batch = {k:v.to(self.device) for k,v in batch.items()}
            with self.torch.inference_mode():
                values = self.model.predict_step(batch,0).scores.detach().cpu()
            if not bool(self.torch.isfinite(values).all()):
                raise ValueError('Nonfinite COMET output')
            result.extend(values.tolist())
        return result


def send(value):
    print(json.dumps(value,ensure_ascii=False,allow_nan=False),flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--device',choices=('cpu','mps'),default='mps')
    args = parser.parse_args()
    start = time.monotonic()
    with redirect_stdout(sys.stderr):
        scorer = Scorer(args.device)
    send({'status':'ready','device':args.device,'load_seconds':time.monotonic()-start})
    for line in sys.stdin:
        try:
            request = json.loads(line)
            if request['op'] == 'close':
                send({'status':'closed'})
                break
            start = time.monotonic()
            with redirect_stdout(sys.stderr):
                if request['op'] == 'reward':
                    samples = [{'src':request['source'],'mt':t.strip(),'ref':request['reference']} for t in request['candidates']]
                    lengths = [scorer.lengths(sample) for sample in samples]
                    if any(row['src'] > 512 or row['ref'] > 512 for row in lengths):
                        raise ValueError('Training source/reference exceeds COMET limit')
                    overflow = [row['mt'] > 512 for row in lengths]
                    if any(overflow) and request.get('output_overflow_policy') != 'reward_negative_one':
                        raise ValueError('Unscorable candidate requires a declared overflow policy')
                    eligible = [i for i, flag in enumerate(overflow) if not flag]
                    values = [None]*len(samples)
                    for index, value in zip(eligible, scorer.scores([samples[i] for i in eligible])):
                        values[index] = value
                    result = combine(request['source'],request['reference'],request['candidates'],values,request['diversity_weight'],overflow)
                    for candidate, length in zip(result['candidates'], lengths):
                        candidate['comet_token_lengths'] = length
                elif request['op'] == 'score':
                    result = {'scores':scorer.scores(request['samples'])}
                    if request.get('lexical_metrics'):
                        import sacrebleu
                        hypotheses = [r['mt'] for r in request['samples']]
                        references = [r['ref'] for r in request['samples']]
                        result['BLEU'] = sacrebleu.corpus_bleu(hypotheses,[references],tokenize='zh',smooth_method='exp').score
                        result['chrF'] = sacrebleu.corpus_chrf(hypotheses,[references],char_order=6,word_order=0,beta=2).score
                else:
                    raise ValueError('Unknown request')
            send({'status':'ok',**result,'seconds':time.monotonic()-start})
        except Exception as error:
            traceback.print_exc(file=sys.stderr)
            send({'status':'error','error':type(error).__name__,'message':str(error)})
            break


if __name__ == '__main__':
    main()
