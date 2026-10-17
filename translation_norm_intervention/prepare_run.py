"""Freeze synthetic word-sense cases and a bounded radial-intervention protocol."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from transformers import AutoTokenizer


ROOT = Path(__file__).resolve().parent
INSTRUCTION = "根据语境，把下面英文句子的最后一个英文单词翻译成简体中文。\n只输出这个词在本句中的译文，不要翻译整句，也不要解释。\n英文句子："
GROUPS = [
    ("bank", "finance", "银行", "河岸", ["银行"], ["河岸", "岸边", "河边"], [
        "She deposited her paycheck at the bank.",
        "To open a savings account, Maria visited the bank.",
        "The company kept its cash in the bank."]),
    ("bank", "river", "河岸", "银行", ["河岸", "岸边", "河边"], ["银行"], [
        "The river overflowed and flooded the bank.",
        "After leaving the water, the fisherman rested on the bank.",
        "The boat stopped beside the muddy bank."]),
    ("bat", "sport", "球棒", "蝙蝠", ["球棒", "棒球棒"], ["蝙蝠"], [
        "The baseball player swung the bat.",
        "For the next baseball pitch, he picked up his bat.",
        "She hit the baseball with a wooden bat."]),
    ("bat", "animal", "蝙蝠", "球棒", ["蝙蝠"], ["球棒", "棒球棒"], [
        "Hanging upside down in the cave was a bat.",
        "Flying out of the dark cave at dusk was a bat.",
        "The small animal hanging from the ceiling was a bat."]),
    ("crane", "machine", "起重机", "鹤", ["起重机", "吊车"], ["鹤", "仙鹤"], [
        "To lift the steel beam, the builders used a crane.",
        "The heavy shipping container was lifted by a crane.",
        "At the building site, the concrete slab hung from a crane."]),
    ("crane", "bird", "鹤", "起重机", ["鹤", "仙鹤"], ["起重机", "吊车"], [
        "Standing in the marsh on one long leg was a crane.",
        "The long-necked bird wading in the wetland was a crane.",
        "Beside the pond stood a tall white crane."]),
    ("seal", "stamp", "印章", "海豹", ["印章", "封印", "印鉴", "蜡封", "封蜡"], ["海豹"], [
        "The official marked the document with a wax seal.",
        "The envelope bore the king's royal seal.",
        "To authenticate the certificate, the clerk used a seal."]),
    ("seal", "animal", "海豹", "印章", ["海豹"], ["印章", "封印", "印鉴"], [
        "Swimming beside the iceberg was a seal.",
        "The marine mammal resting on the rock was a seal.",
        "At the aquarium, the fish was eaten by a seal."]),
    ("match", "fire", "火柴", "比赛", ["火柴"], ["比赛", "竞赛"], [
        "To light the candle, she struck a match.",
        "He lit the campfire with a single match.",
        "The tiny wooden stick that started the flame was a match."]),
    ("match", "sport", "比赛", "火柴", ["比赛", "竞赛", "赛事"], ["火柴"], [
        "The football teams prepared for their final match.",
        "The tennis players competed in a championship match.",
        "The referee blew the whistle to start the match."]),
    ("plant", "living", "植物", "工厂", ["植物", "植株"], ["工厂", "厂房"], [
        "She watered the flowers growing on the plant.",
        "The leaves turned yellow on the potted plant.",
        "Roots absorbed water to feed the plant."]),
    ("plant", "factory", "工厂", "植物", ["工厂", "厂房", "电厂", "核电站"], ["植物", "植株"], [
        "The cars were assembled at the industrial plant.",
        "Hundreds of workers manufactured steel at the plant.",
        "Electricity was generated at the nuclear plant."]),
    ("fan", "device", "风扇", "粉丝", ["风扇", "电扇", "电风扇"], ["粉丝", "迷", "爱好者"], [
        "To cool the room, she switched on the fan.",
        "Air circulated through the room because of the fan.",
        "The spinning blades belonged to an electric fan."]),
    ("fan", "supporter", "粉丝", "风扇", ["粉丝", "歌迷", "球迷", "爱好者", "迷"], ["风扇", "电扇"], [
        "The singer signed an autograph for a fan.",
        "The team's most enthusiastic supporter was a fan.",
        "The admirer waiting outside the concert was a fan."]),
    ("coach", "bus", "长途客车", "教练", ["长途客车", "客车", "大巴", "巴士"], ["教练"], [
        "For the long road trip, the tourists boarded a coach.",
        "Passengers stored their suitcases beneath the coach.",
        "The intercity vehicle parked at the station was a coach."]),
    ("coach", "trainer", "教练", "长途客车", ["教练"], ["长途客车", "客车", "大巴", "巴士"], [
        "The athlete received training advice from her coach.",
        "The football team practiced under a new coach.",
        "The person teaching the swimmers was their coach."]),
    ("bark", "tree", "树皮", "吠声", ["树皮"], ["吠声", "犬吠", "狗叫", "吠叫"], [
        "The tree trunk was covered with thick bark.",
        "The woodpecker pecked through the rough bark.",
        "The outer protective layer of the tree was its bark."]),
    ("bark", "dog", "吠声", "树皮", ["吠声", "犬吠", "狗叫", "吠叫", "吠", "叫声"], ["树皮"], [
        "From behind the fence, the dog gave a bark.",
        "Hearing a stranger, the puppy let out a bark.",
        "The sharp sound made by the dog was a bark."]),
    ("spring", "season", "春天", "弹簧", ["春天", "春季", "春"], ["弹簧"], [
        "After the snow melted, the flowers bloomed in spring.",
        "The season between winter and summer is spring.",
        "The birds returned when the weather warmed in spring."]),
    ("spring", "coil", "弹簧", "春天", ["弹簧"], ["春天", "春季", "春"], [
        "Inside the pen, the button pressed against a spring.",
        "The metal coil that returned the lever was a spring.",
        "To absorb shocks, the mechanism used a spring."]),
]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--model-id", default="Qwen/Qwen2.5-7B-Instruct")
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--dtype", choices=["bfloat16", "float16", "float32"], default="bfloat16")
    parser.add_argument("--cpu-vocab", action="store_true")
    parser.add_argument("--device", choices=["mps", "cpu"], default="mps")
    args = parser.parse_args()
    if args.run.exists():
        raise FileExistsError(args.run)
    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True, use_fast=True)
    rows = []
    for lemma, sense, correct, competing, accepted, rejected, sentences in GROUPS:
        for index, source in enumerate(sentences, 1):
            prompt = tokenizer.apply_chat_template([{"role": "user", "content": INSTRUCTION + source}], tokenize=False, add_generation_prompt=True)
            encoded = tokenizer(prompt, add_special_tokens=False, return_offsets_mapping=True)
            source_start = prompt.index(source)
            begin = source_start + source.rfind(lemma)
            end = begin + len(lemma)
            positions = [i for i, (a, b) in enumerate(encoded["offset_mapping"]) if a < end and b > begin]
            if len(positions) != 1:
                raise ValueError((lemma, source, positions))
            position = positions[0]
            a, b = encoded["offset_mapping"][position]
            assert prompt[a:b].strip() == lemma
            candidates = {label: tokenizer.encode(text, add_special_tokens=False) for label, text in [("correct", correct), ("competing", competing)]}
            assert all(tokenizer.encode(prompt + text, add_special_tokens=False)[:len(encoded["input_ids"])] == encoded["input_ids"] for text in [correct, competing])
            function_positions = [i for i, (a, b) in enumerate(encoded["offset_mapping"]) if source_start <= a < begin and prompt[a:b].strip().lower() in {"the", "a", "in", "of", "to"}]
            assert function_positions, (source, "No token-aligned function-word control")
            rows.append({"id": f"{lemma}_{sense}_{index:02d}", "lemma": lemma, "sense": sense,
                         "source": source, "canonical_correct": correct, "canonical_competing": competing,
                         "accepted_sense_examples": accepted, "competing_sense_examples": rejected,
                         "split": "exploration" if lemma in {"bank", "bat", "crane", "seal", "match", "plant"} else "validation",
                         "provenance": "assistant-authored synthetic case; not human-certified gold",
                         "prompt": prompt, "prompt_sha256": digest(prompt.encode()), "input_ids": encoded["input_ids"],
                         "offset_mapping": encoded["offset_mapping"], "target_char_range": [begin, end],
                         "target_position": position, "readout_position": len(encoded["input_ids"]) - 1,
                         "function_position": function_positions[-1],
                         "candidate_ids": candidates,
                         "token_table": [{"position": i, "id": t, "text": tokenizer.decode([t]), "offset": offset, "target": i == position} for i, (t, offset) in enumerate(zip(encoded["input_ids"], encoded["offset_mapping"]))]})
    assert len(rows) == 60 and len({r["id"] for r in rows}) == 60
    assert all(isinstance(r["function_position"], int) and r["function_position"] < r["target_position"] for r in rows)
    protocol = {"schema_version": 1, "experiment_id": "translation-norm-intervention", "run_id": args.run.name,
                "model_id": args.model_id, "model_path_local": str(args.model),
                "dtype": args.dtype, "device": args.device, "cpu_vocab": args.cpu_vocab, "attention": "eager", "quantization": None,
                "seed": 0, "max_new_tokens": 16, "batch_size": 1, "training": False,
                "hook_site": "decoder_block_input_before_input_layernorm", "layer_indexing": "zero_based",
                "smoke_layers": [7, 15, 23], "smoke_scales": [0.5, 1.0, 2.0],
                "exploration_layers": [3, 7, 11, 15, 19, 23, 26], "exploration_scales": [0.5, 0.75, 1.0, 1.25, 1.5, 2.0],
                "exploration_lemmas": ["bank", "bat", "crane", "seal", "match", "plant"],
                "validation_lemmas": ["fan", "coach", "bark", "spring"],
                "selection": "Pick one alpha<1 and one alpha>1 condition by maximum exploration mean absolute change in total candidate margin; ties sort by layer then alpha. Freeze before any validation generation.",
                "primary_candidate_scoring": "Full candidate token log probabilities via independently cloned prefill KV caches; no EOS included. Also report mean log probability for unequal lengths.",
                "labels": "Deterministic accepted-form matching is an auxiliary label, not independent human assessment. Preserve every output and unknown case.",
                "checks": {"identity_max_logit_error": 0.0, "prefix_max_error": 0.0,
                           "norm_ratio_relative_error": 0.006, "minimum_cosine": 0.99998,
                           "cached_uncached_max_logit_error": 0.25, "cached_uncached_max_logprob_error": 0.25},
                "scope": "6 starter cases / 54 smoke cells; 36 exploratory cases / 42 nominal cells each with reusable identity baselines; 24 held-out-lemma cases / 2 selected conditions plus position and terminal controls. No optional full-sentence or restoration experiments."}
    frozen = args.run / "frozen"
    frozen.mkdir(parents=True)
    (frozen / "cases.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    (frozen / "protocol.json").write_text(json.dumps(protocol, ensure_ascii=False, indent=2) + "\n")
    (args.run / "status.json").write_text(json.dumps({"status": "prepared", "cases": 60, "model_runs": 0}, indent=2) + "\n")
    print(json.dumps({"run": str(args.run), "cases": len(rows), "exploration": 36, "validation": 24, "all_targets_single_token": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
