# Six examples in two prompt languages

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We gave the same six examples to the model twice. Instructions in English produced three Chinese answers. Instructions in Chinese produced six, but only four matched the reference list.

The other two were 堤岸 (*riverbank*) and 棒 (*bat*). Neither appeared on the list. This was enough to rule out both prompts under the original selection rule, recorded as `NO_QUALIFIED_PROFILE`.

For the next round we used the Chinese instructions and checked the answer format separately from the meaning of the word.

[Records](results.jsonl) · [Summary](summary.json) · [Plan](frozen-plan.json) · [Original script](frozen-code.py)

[Alignment code](frozen-alignment.py) · [Examples](frozen-cases.jsonl) · [Decision](profile-decision.json)

[All diagnostics](../README.md)
