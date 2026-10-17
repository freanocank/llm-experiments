"""Compare complete word-condition records from ordinary and streamed FP32."""
import argparse
import json
from pathlib import Path
import time

import numpy as np
import torch

from extension_support import load_cases, write_json, verify_inputs
from model_ops import Engine
from streaming_cpu import StreamingCPUEngine


def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True)
    p.add_argument('--model',type=Path);p.add_argument('--mode',choices=['reference','streamed','compare'],required=True)
    a=p.parse_args(); protocol=json.loads((a.run/'frozen/protocol.json').read_text())
    if a.mode=='compare':
        records={mode:[json.loads(x) for x in (a.run/f'{mode}.jsonl').read_text().splitlines()] for mode in ['reference','streamed']}
        lhs=np.load(a.run/'reference.npz')['logits'];rhs=np.load(a.run/'streamed.npz')['logits']
        ok=records['reference']==records['streamed'] and np.array_equal(lhs,rhs)
        report={'status':'PASS' if ok else 'FAIL','records_each':len(records['reference']),
                'full_records_exactly_equal':records['reference']==records['streamed'],
                'first_logits_exactly_equal':bool(np.array_equal(lhs,rhs)),'max_logit_error':float(np.max(np.abs(lhs-rhs))),
                'limit':'A loader implementation control on 1.5B, not a new model-quality experiment.'}
        write_json(a.run/'summary.json',report); print(json.dumps(report));assert ok;return
    if (a.run/f'{a.mode}.jsonl').exists():raise FileExistsError(a.mode)
    started=time.monotonic(); rows=[]; arrays=[]
    with torch.inference_mode():
        engine=(Engine if a.mode=='reference' else StreamingCPUEngine)(a.model,protocol)
        for case in load_cases(a.run):
            for layer,alpha in [(None,1.),(7,.5),(3,2.)]:
                record,vector=engine.condition(case,layer,alpha)
                rows.append(record);arrays.append(vector)
                with (a.run/f'{a.mode}.jsonl').open('a') as f:f.write(json.dumps(record,ensure_ascii=False,allow_nan=False)+'\n')
                print(json.dumps({'mode':a.mode,'case':case['id'],'layer':layer,'alpha':alpha}),flush=True)
        np.savez_compressed(a.run/f'{a.mode}.npz',logits=np.stack(arrays))
        write_json(a.run/f'{a.mode}-runtime.json',{'elapsed_seconds':time.monotonic()-started,'forward_calls':engine.forward_calls,
                   'storage_conversion':getattr(engine,'storage_conversion',None)})


if __name__=='__main__':main()
