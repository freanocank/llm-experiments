# Initial groups and item IDs

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

To find out where a passage went, search the five `*.ids.jsonl` files in [the original split](ek2-real-v0.1/README.md) for its ID. The files cover 2,609 items. Related passages stayed together, so the 300 regular test items came from just 23 groups. The full texts remain local.

The [manifest](ek2-real-v0.1/manifest.json) lists counts and hashes for this split. Later additions have their own [training records](../prepared/README.md).

We used the validation set to choose checkpoints and have since examined both test sets. Future runs on these items can show how a change affects familiar passages. Measuring performance on unseen text requires fresh examples.

[Back to the data guide](../README.md)
