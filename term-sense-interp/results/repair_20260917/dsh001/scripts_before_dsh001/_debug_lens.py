import json, sys, warnings
warnings.filterwarnings("ignore")
from pathlib import Path
import torch
from transformer_lens import HookedTransformer

ROOT = Path("/workspace/term-sense-interp")
m = HookedTransformer.from_pretrained("Qwen/Qwen2.5-1.5B", device="mps", dtype=torch.float32,
                                      fold_ln=True, center_unembed=False,
                                      center_writing_weights=False, default_prepend_bos=False)
m.eval()
tok = m.tokenizer
recs = [json.loads(l) for l in open(ROOT / "data/processed/dataset.jsonl", encoding="utf-8")]
layers_wanted = [0, 14, 27]
want = {f"blocks.{l}.hook_resid_post" for l in layers_wanted}

for rec in recs[:3]:
    p_ids = m.to_tokens(rec["prompt"])[0]
    cands = {"everyday": rec["cand_everyday"], "gaming": rec["cand_gaming"]}
    for role, cand in cands.items():
        with torch.no_grad():
            _ = m(rec["prompt"] + " " + cand, return_type="logits")
    m.reset_hooks()
    with torch.no_grad():
        _, cache = m.run_with_cache(p_ids, names_filter=lambda n: n in want, return_type="logits")
    m.reset_hooks()
    print(rec["term"], rec["condition"], "prompt_len", len(p_ids), "cache shapes",
          {k.split(".")[1]: tuple(v.shape) for k, v in cache.items()})
    for l in layers_wanted:
        h = cache[f"blocks.{l}.hook_resid_post"][0, -1:]
        ll = m.unembed(m.ln_final(h))
        print(f"   L{l}: h={tuple(h.shape)} unembed={tuple(ll.shape)} [0,0]={tuple(ll[0,0].shape)}")
        break
    break
