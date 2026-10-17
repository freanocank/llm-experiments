# Exploration-only prompt pilot

English | [中文](README_ZH.md)

Twelve clean generations: six existing exploration cases under English and Chinese bracket instructions. English yielded3/6Chinese outputs; Chinese yielded6/6. The original automatic rule returned NO_QUALIFIED_PROFILE: only4/6Chinese-profile outputs matched its prelisted accepted forms. That failed rule and all outputs remain unchanged.

Subsequent assistant review identified two unlisted contextual forms, 堤岸 and 棒. The Chinese profile was chosen for task development by its short Chinese outputs; this is not a claim that the original automatic gate passed, nor independent semantic validation. The revised formal run freezes a form-only gate before interventions and uses fresh held-out lemmas.

See [frozen plan](frozen-plan.json), [raw outputs](results.jsonl), [original rule outcome](summary.json), and [development decision](profile-decision.json). No held-out generation, intervention or training occurred in this pilot.
