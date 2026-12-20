# Selection controls

English · [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Method notes](METHODS.md) · [Detailed report in Chinese](README_ZH.md) · [First audit](../README.md)

`historical.json` and `legacy_style.json` summarize historical votes and features. `local.json` holds 22 conditions. `sensitivity.json` and `semantic.json` cover label-order and answer-format controls. Run `python3 -B verify_results.py` to recompute the contrasts in `contrasts.json` with `contrasts.py` and cross-check shared conditions.

Follow the [reasoning budget comparison](full_thinking/README.md), [author selection review](blind96/README.md) and [writing experiment](downstream/README.md). Each folder contains aggregate results. The original private inference and review applications are excluded.
