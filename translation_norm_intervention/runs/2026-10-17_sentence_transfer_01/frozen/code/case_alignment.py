"""Align an explicitly marked source word without repeating the target word."""
from __future__ import annotations

import copy
import hashlib


def marked_case(tokenizer, case, instruction, profile):
    row = copy.deepcopy(case)
    source = row.get("source_original", row["source"])
    lemma = row["lemma"]
    index = source.rfind(lemma)
    if index < 0:
        raise ValueError((row["id"], "target absent"))
    marked = source[:index] + "[ " + lemma + " ]" + source[index + len(lemma):]
    prompt = tokenizer.apply_chat_template([{"role": "user", "content": instruction + marked}], tokenize=False, add_generation_prompt=True)
    encoded = tokenizer(prompt, add_special_tokens=False, return_offsets_mapping=True)
    source_start = prompt.index(marked)
    begin = source_start + marked.rfind(lemma)
    end = begin + len(lemma)
    positions = [i for i, (a, b) in enumerate(encoded["offset_mapping"]) if a < end and b > begin]
    if len(positions) != 1:
        raise ValueError((row["id"], positions, "target must be one token"))
    position = positions[0]
    a, b = encoded["offset_mapping"][position]
    if prompt[a:b].strip() != lemma:
        raise ValueError((row["id"], prompt[a:b], "token does not equal target"))
    functions = [i for i, (a, b) in enumerate(encoded["offset_mapping"]) if source_start <= a < begin and prompt[a:b].strip().lower() in {"the", "a", "in", "of", "to"}]
    if not functions:
        raise ValueError((row["id"], "no function-word control"))
    candidates = {label: tokenizer.encode(row[field], add_special_tokens=False)
                  for field, label in [("canonical_correct", "correct"), ("canonical_competing", "competing")]}
    for field in ["canonical_correct", "canonical_competing"]:
        if tokenizer.encode(prompt + row[field], add_special_tokens=False)[:len(encoded["input_ids"])] != encoded["input_ids"]:
            raise ValueError((row["id"], "candidate changes prompt token prefix"))
    row.update(profile=profile, source_original=source, source=marked, prompt=prompt,
               prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(), input_ids=encoded["input_ids"],
               offset_mapping=encoded["offset_mapping"], target_char_range=[begin, end], target_position=position,
               readout_position=len(encoded["input_ids"]) - 1, function_position=functions[-1], candidate_ids=candidates)
    row["token_table"] = [{"position": i, "id": token, "text": tokenizer.decode([token]), "offset": offset, "target": i == position}
                          for i, (token, offset) in enumerate(zip(encoded["input_ids"], encoded["offset_mapping"]))]
    return row
