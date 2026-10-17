"""Independent PyTorch CPU reconstruction of every exported tensor."""
import gc
import hashlib
import json
import os
import time
from pathlib import Path

os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
import torch
from safetensors import safe_open
from transformers import Qwen3_5ForCausalLM, Qwen3_5TextConfig

ROOT = Path('/workspace/Qwen35-4B-EK2-Research-20261010')
REPORT = Path(__file__).parent
BASE = Path('/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit/model.safetensors')
ADAPTER = Path('/workspace/llm-translation-lab/qwen-lora-translation/adapters/2026-09-27_metricx_half_lr_seed44_train_01/step-0500/adapters.safetensors')


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(8*1024**2), b''):
            h.update(b)
    return h.hexdigest()


def main():
    start = time.monotonic()
    torch.set_num_threads(6)
    info = json.loads((REPORT/'export.json').read_text())
    config = Qwen3_5TextConfig.from_pretrained(ROOT/'model', local_files_only=True)
    with torch.device('meta'):
        model = Qwen3_5ForCausalLM(config)
    expected = {k:list(v.shape) for k,v in model.state_dict().items()}
    actual = {x['target_key']:x['shape'] for x in info['tensors']}
    assert set(expected)-set(actual) == {'lm_head.weight'}
    assert not set(actual)-set(expected)
    assert all(expected[k] == v for k,v in actual.items())
    assert expected['lm_head.weight'] == actual['model.embed_tokens.weight']
    assert config.tie_word_embeddings
    del model
    index = json.loads((ROOT/'model/model.safetensors.index.json').read_text())['weight_map']
    assert set(index) == set(actual)
    shards = {name:safe_open(ROOT/'model'/name, framework='pt', device='cpu') for name in set(index.values())}
    used = set()
    rows = []
    elements = exact = 0
    # Fixed before comparison: one destination FP16 ULP plus 2e-6 for
    # independent Metal vs CPU FP32 matrix accumulation. FP32-only values
    # require exact equality. This is conversion consistency, not output parity.
    with safe_open(BASE, framework='pt', device='cpu') as base, safe_open(ADAPTER, framework='pt', device='cpu') as adapter:
        base_keys, adapter_keys = set(base.keys()), set(adapter.keys())
        for item in info['tensors']:
            source, target = item['source_key'], item['target_key']
            module = source.removesuffix('.weight')
            source_slice = base.get_slice(source)
            target_slice = shards[index[target]].get_slice(target)
            shape = source_slice.get_shape()
            quantized = module+'.scales' in base_keys
            a = b = None
            if module+'.lora_a' in adapter_keys:
                a = adapter.get_tensor(module+'.lora_a').float()
                b = adapter.get_tensor(module+'.lora_b').float()
                used.update([module+'.lora_a', module+'.lora_b'])
            local_count = local_exact = 0
            max_abs = max_bound_ratio = 0.0
            for lo in range(0, shape[0], 256):
                hi = min(shape[0], lo+256)
                raw = source_slice[lo:hi]
                if quantized:
                    # MLX affine4 packs eight low-to-high 4-bit values per uint32.
                    codes = ((raw.to(torch.int64).unsqueeze(-1) >> (4*torch.arange(8))) & 15).reshape(raw.shape[0], -1).float()
                    scales = base.get_slice(module+'.scales')[lo:hi]
                    biases = base.get_slice(module+'.biases')[lo:hi]
                    reconstructed = (codes * scales.float().repeat_interleave(64, -1) + biases.float().repeat_interleave(64, -1)).to(scales.dtype).float()
                else:
                    reconstructed = raw.float()
                if a is not None:
                    reconstructed += (20*b[:,lo:hi].T) @ a.T
                if source.endswith('conv1d.weight'):
                    reconstructed = reconstructed.transpose(1,2)
                if 'reverse_MLX_RMSNorm_plus_one_convention' in item['steps']:
                    reconstructed -= 1
                observed = target_slice[lo:hi]
                wanted = reconstructed.to(observed.dtype)
                assert torch.isfinite(observed).all()
                delta = (observed.float()-wanted.float()).abs()
                if observed.dtype == torch.float16:
                    magnitude = wanted.abs()
                    ulp = (torch.nextafter(magnitude, torch.full_like(magnitude, float('inf')))-magnitude).float()
                    bound = ulp+2e-6
                    assert (delta <= bound).all(), (source, float(delta.max()), int((delta > bound).sum()))
                    max_bound_ratio = max(max_bound_ratio, float((delta/bound).max()))
                else:
                    assert torch.equal(observed,wanted), source
                max_abs = max(max_abs,float(delta.max()))
                local_exact += int((delta==0).sum())
                local_count += observed.numel()
                del raw, reconstructed, observed, wanted, delta
            elements += local_count
            exact += local_exact
            rows.append({'target_key':target,'elements':local_count,'exact_elements':local_exact,'max_abs_difference':max_abs,'max_tolerance_fraction':max_bound_ratio})
            del a,b
            gc.collect()
            print(json.dumps({'tensors':len(rows),'key':target,'max_abs':max_abs}),flush=True)
        assert used == adapter_keys and len(used)==496
    assert sha(BASE)==info['source_base_sha256']
    assert sha(ADAPTER)==info['source_adapter_sha256']
    for s in info['shards']:
        assert sha(ROOT/'model'/s['name'])==s['sha256']
    result={'status':'PASS','scope':'All text tensors independently reconstructed on PyTorch CPU; HF architecture shapes checked. Not translation equality or CUDA validation.',
        'tensors':len(rows),'LoRA_tensors':len(used),'elements':elements,'exact_elements':exact,'exact_fraction':exact/elements,
        'fixed_tolerance':'FP16: one destination ULP + 2e-6; FP32: exact',
        'tied_lm_head':'Intentionally omitted storage; shares model.embed_tokens.weight',
        'source_hashes_unchanged':True,'all_shard_hashes':True,'seconds':time.monotonic()-start,'details':rows}
    (REPORT/'tensor-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='details'}))


if __name__=='__main__':
    main()
