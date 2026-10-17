"""Post-hoc training-side greedy diagnostic; no optimizer or metric calls."""
import os
os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", MLX_ENABLE_TF32="1", TOKENIZERS_PARALLELISM="false")

import fcntl
import gc
import json
import time
import traceback
from pathlib import Path
from ul_context_refresh_support_20261009 import ROOT, read, read_jsonl, save, append, item, verify, utc, check_frozen
from generate_deployment_errors_20261008 import generate_preserving_failure

OUT=ROOT/"reports/ul-context-refresh-greedy-diagnostic-20261009"

def main():
    plan=read(OUT/"plan.json")
    verify(plan["inputs"])
    check_frozen()
    lock=(OUT/"generation.lock").open("a")
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    manifest=OUT/"generation-manifest.json"
    assert not manifest.exists(), "Existing attempt must be preserved, not overwritten."
    prompts=read_jsonl(Path(plan["prompts"]))
    assert len(prompts)==27
    assert len({p["segment_id"] for p in prompts})==27
    assert read(ROOT/"reports/ul-context-refresh-20261009/independent-audit.json")["status"]=="PASS"
    adapter=Path(plan['adapter'])
    runtime_inputs=[item(adapter/f) for f in ['adapters.safetensors','adapter_config.json','optimizer.safetensors']]
    runtime_inputs.append(item(ROOT/'runs/2026-10-09_ul_context_refresh_dpo_01/run-manifest.json'))
    save(OUT/'runtime-inputs.json',{'utc':utc(),'inputs':runtime_inputs},exclusive=True)
    save(manifest,{"utc":utc(),"status":"running","pid":os.getpid(),"done":0,"total":27,"phase":"loading_model","optimizer_updates":0,"posthoc_training_side_diagnostic":True},exclusive=True)
    from transformers import AutoTokenizer
    import mlx.core as mx
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers
    tok=AutoTokenizer.from_pretrained(plan["base"],local_files_only=True,trust_remote_code=False)
    # Match the original mining loop and all500 deployment evaluation outputs.
    mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    model=apply_lora_layers(load_model(Path(plan["base"]),lazy=False,strict=True,trust_remote_code=False),plan["adapter"])
    model.eval()
    output_path=OUT/"generated-candidates.jsonl"
    assert not output_path.exists()
    counts={"rows":0,"eos":0,"caps":0,"empty":0,"exceptions":0}
    for index,p in enumerate(prompts,1):
        assert tok.apply_chat_template(p["messages"],tokenize=True,return_dict=False,add_generation_prompt=True,**plan["chat_template_kwargs"])==p["tokens"]
        result=generate_preserving_failure(mx,model,tok,p["tokens"])
        assert result["output_tokens"]==len(result["generated_token_ids"])<=512
        append(output_path,{"arm":"ul_context_refresh61_dpo","arm_index":index,"review_index":p["review_index"],"segment_id":p["segment_id"],"group_id":p["group_id"],"generator":plan["adapter"],**result})
        counts["rows"]+=1;counts["eos"]+=result["stop_reason"]=="eos";counts["caps"]+=result["stop_reason"]=="max_tokens";counts["empty"]+=not result["raw_text"].strip();counts["exceptions"]+=result["stop_reason"]=="exception"
        ev={"utc":utc(),"done":index,"total":27,"stop_reason":result["stop_reason"],"output_tokens":result["output_tokens"],"peak_metal_gib":mx.get_peak_memory()/1024**3}
        append(OUT/"generation-events.jsonl",ev)
        state=read(manifest);state.update(done=index,phase="generation",counts=counts,last_event_utc=ev["utc"]);save(manifest,state)
        print(json.dumps(ev),flush=True)
        if result["failure_traceback"]:raise RuntimeError("Full partial tokens and failure saved; diagnostic stopped.")
        gc.collect();mx.clear_cache()
    verify(plan["inputs"]);verify(runtime_inputs);check_frozen()
    rows=read_jsonl(output_path)
    assert [r["segment_id"] for r in rows]==[p["segment_id"] for p in prompts]
    assert all(tok.decode(r["generated_token_ids"],skip_special_tokens=False)==r["raw_text"] for r in rows)
    result={"utc":utc(),"status":"ALL27_FULL_OUTPUTS_RETAINED_ACTUAL_SEMANTIC_REVIEW_PENDING","counts":counts,"files":[item(output_path),item(OUT/"plan.json"),item(OUT/"runtime-inputs.json")],"peak_metal_gib":mx.get_peak_memory()/1024**3,"optimizer_updates":0,"COMET_calls":0,"API_calls":0,"heldout_quality_confirmation":False,"human_gold":False}
    save(OUT/"generation-complete.json",result,exclusive=True)
    state=read(manifest);state.update(status="complete",pid=None,phase="semantic_review_pending",counts=counts,completed_utc=utc());save(manifest,state)
    print("COMPLETE27_TRAINING_SIDE_POSTHOC_DIAGNOSTIC_REVIEW_PENDING",flush=True)

if __name__=="__main__":
    try:main()
    except BaseException:
        (OUT/f"failure-{time.time_ns()}.txt").write_text(traceback.format_exc())
        f=OUT/"generation-manifest.json"
        if f.exists():
            m=read(f)
            if m.get("pid")==os.getpid():m.update(status="failed",pid=None,failed_utc=utc());save(f,m)
        raise
