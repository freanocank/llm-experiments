# Was it the assistant introduction or the chat format?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Instruct stopped after translating *craft* when we used chat. The template also introduced the model as a helpful assistant. We tested whether the model needed those particular words to stop.

The [first experiment](../analysis/README.md) varied the number of examples. For this follow-up we kept all eight, in their original order. We also kept the instruction, target sentence, word to translate and opening of the answer. The files call that whole prompt **P**. **S** is the exact text below.

> You are Qwen, created by Alibaba Cloud. You are a helpful assistant.

## What the model saw

Each link opens the actual input for Instruct on *craft*. The corresponding Base run used the same input text and token IDs. The first line of P asks, “Translate the last word provided into Chinese. Output only the translation, with no explanation.”

| Record label | Prompt |
|---|---|
| [A](../system_prompt_crossover_20260919/records/instruct__craft__A/input.txt) | Plain text, P alone |
| [A_plus_S](../system_prompt_crossover_20260919/records/instruct__craft__A_plus_S/input.txt) | Plain text, S followed by a newline and P |
| [B_empty_system](../system_prompt_crossover_20260919/records/instruct__craft__B_empty_system/input.txt) | An empty system message, P as the user message and a header marking the start of the assistant's turn |
| [B](../system_prompt_crossover_20260919/records/instruct__craft__B/input.txt) | The same chat structure, with S in the system message |

The two models answered two questions under four conditions, giving 16 responses. A and B repeated eight earlier runs. All eight matched both sets of historical records token for token. The other eight runs tested new prompts on the same questions.

## What the model wrote

Each cell opens the complete output, including special tokens. A count of **1,024** means the program cut off generation. Shorter counts include an end marker. In the full chat condition, Base copied the prompt before reaching the answer shown here.

| Model and word | Plain | Plain with S | Chat without S | Chat with S |
|---|---|---|---|---|
| Base · *craft* | [制作, then repeats · 1,024](../system_prompt_crossover_20260919/records/base__craft__A/output.with_special_tokens.txt) | [制作, then repeats · 1,024](../system_prompt_crossover_20260919/records/base__craft__A_plus_S/output.with_special_tokens.txt) | [助手, then repeats · 1,024](../system_prompt_crossover_20260919/records/base__craft__B_empty_system/output.with_special_tokens.txt) | [锧, then repeats S · 1,024](../system_prompt_crossover_20260919/records/base__craft__B/output.with_special_tokens.txt) |
| Base · *support* | [支持, then repeats · 146](../system_prompt_crossover_20260919/records/base__support__A/output.with_special_tokens.txt) | [支持, then repeats · 1,024](../system_prompt_crossover_20260919/records/base__support__A_plus_S/output.with_special_tokens.txt) | [助手, then repeats · 1,024](../system_prompt_crossover_20260919/records/base__support__B_empty_system/output.with_special_tokens.txt) | [++) · 1,024](../system_prompt_crossover_20260919/records/base__support__B/output.with_special_tokens.txt) |
| Instruct · *craft* | [制作, then repeats · 1,024](../system_prompt_crossover_20260919/records/instruct__craft__A/output.with_special_tokens.txt) | [制作, then repeats · 1,024](../system_prompt_crossover_20260919/records/instruct__craft__A_plus_S/output.with_special_tokens.txt) | [制作 · 2](../system_prompt_crossover_20260919/records/instruct__craft__B_empty_system/output.with_special_tokens.txt) | [制作 · 2](../system_prompt_crossover_20260919/records/instruct__craft__B/output.with_special_tokens.txt) |
| Instruct · *support* | [辅助位, then more examples · 1,024](../system_prompt_crossover_20260919/records/instruct__support__A/output.with_special_tokens.txt) | [支持位, then more examples · 1,024](../system_prompt_crossover_20260919/records/instruct__support__A_plus_S/output.with_special_tokens.txt) | [支持 · 2](../system_prompt_crossover_20260919/records/instruct__support__B_empty_system/output.with_special_tokens.txt) | [支持 · 2](../system_prompt_crossover_20260919/records/instruct__support__B/output.with_special_tokens.txt) |

**Instruct gave exactly the same chat answers with or without S.** The model could give both short answers without that introduction. Adding it to plain text didn't make either model stop after one word. The empty chat message still had a system role. Switching to chat also changed the separators, token positions and assistant header. The [paired comparisons](../system_prompt_crossover_20260919/analysis/pairs.jsonl) can’t tell us which of those changes mattered most.

## Eleven responses hit the limit and eleven repeated. Which ones differed?

- **Base, support, A** repeated an exercise but emitted an end marker after 146 tokens.
- **Instruct, support, A_plus_S** kept writing other exercises to the limit without triggering the exact-repeat detector.

This detector looks for three or more consecutive copies of an identical block of 1–256 tokens. The [earlier study](../analysis/README.md) required longer blocks and at least 48 tokens of repetition. A change in wording can also escape either test.

Five responses ended on their own. One was 支持, the ordinary Chinese word for “support.” In the game sentence, 辅助位 (“support role”) conveys the intended sense more clearly, even though the model kept writing after it. The [initial review](../system_prompt_crossover_20260919/semantic_review.json) left 支持位 and 助手 (“assistant”) uncertain. It came from an agent involved in the experiment, without independent blind ratings.

## Checking the records

- In the [main results](../system_prompt_crossover_20260919/main_results.jsonl), look up `record_id`, `generated_token_count`, `stop_reason` and `stop_token_id`. The text already present at the end of the prompt falls outside the generated count.
- Both models used greedy decoding on MPS with BF16 precision and a fresh cache per run. Each step chose the highest logit across the vocabulary. Only a newly emitted `<|endoftext|>` (151643) or `<|im_end|>` (151645) stopped generation before the cap. The decoder kept line breaks and duplicates, with no repetition penalty.
- Four [library comparisons](../system_prompt_crossover_20260919/implementation_checks/results.jsonl) covered up to 32 new tokens each. The maximum absolute logit difference was zero on those prefixes. Longer continuations were outside that check.
- The rerun recorded SHA-256 hashes for its local weights. The original Instruct snapshot's upstream revision remains unknown. See the [input checks](../system_prompt_crossover_20260919/input_validation.json) and [validation record](../system_prompt_crossover_20260919/validation.json).

[Chinese study overview](行为实验总览.md) · [Chinese citation notes](引用与结论边界.md) · [Next experiment on internal states](../../mechanism_study/README.md)

[Behavioral study](../README.md)
