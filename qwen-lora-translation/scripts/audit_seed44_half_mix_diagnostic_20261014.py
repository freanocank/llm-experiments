"""Independent CPU token/readback audit of the twelve new diagnostic outputs."""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports/seed44-half-mix-20261014"
QUEUE = ROOT / "reports/seed44-half-mix-queue-20261014"


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    protocol = read(ROOT / "configs/seed44_half_mix_20261014.json")
    tok = AutoTokenizer.from_pretrained(protocol["base_model"], local_files_only=True, trust_remote_code=False)
    original = ROOT / "reports/seed44-semantic-20261014/training-side-diagnostic.inputs.json"
    inputs = read(original)
    generated = REPORT / "training-side.jsonl"
    outputs = [json.loads(line) for line in generated.read_text().splitlines()]
    archived = read(REPORT / "training-side-comparison.json")
    assert len(inputs) == len(outputs) == len(archived) == 12
    assert len({r["segment_id"] for r in outputs}) == 12
    checked = []
    for source, out, saved in zip(inputs, outputs, archived):
        assert source["segment_id"] == out["segment_id"] == saved["segment_id"]
        assert source["source"] == out["source"] == saved["source"]
        assert source["project_target"] == out["reference"] == saved["reference"]
        ids = out["generated_token_ids"]
        assert all(isinstance(t, int) for t in ids)
        assert tok.decode(ids, skip_special_tokens=False) == out["raw_text"] == saved["half"]
        assert out["output_tokens"] == len(ids) > 0
        assert out["stop_reason"] == saved["half_stop"] == "eos"
        assert out["stop_token_id"] == tok.eos_token_id
        assert out["failure_traceback"] is None
        checked.append({"segment_id": out["segment_id"], "tokens": len(ids), "stop": "eos", "full_text_exact": True})
    complete = read(generated.with_suffix(".complete.json"))
    for record in complete["files"]:
        p = Path(record["path"])
        assert hashlib.sha256(p.read_bytes()).hexdigest() == record["sha256"]
    result = {
        "status": "PASS", "utc": datetime.now(timezone.utc).isoformat(),
        "rows": 12, "all_original_source_reference_and_raw_token_decodes_exact": True,
        "all_EOS": True, "model_loads": 0, "GPU_operations": 0, "new_generations": 0,
        "scope": "Training-side mechanism diagnostic, not independent translation accuracy",
        "checked": checked,
        "sources": [digest(p) for p in (original, generated, REPORT / "training-side-comparison.json")],
    }
    path = QUEUE / "training-side-independent-token-readback.json"
    with path.open("x") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("TWELVE_DIAGNOSTIC_FULL_TOKEN_READBACK_PASS")


if __name__ == "__main__":
    main()
