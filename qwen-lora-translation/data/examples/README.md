# Reading the fields in three examples

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Compare *Restores 50 Health.* with *Restores {amount} Health.* The number changes, but the two lines share a template. If one went into training and the other into a test, the model would have seen almost the entire test sentence already.

The first two [translation examples](demo_pairs.jsonl) therefore share the same `leakage_group_id`. The [term record](demo_terms.jsonl) links *Health* to both lines and gives 生命值 as the approved translation for a character’s health stat.

We wrote these examples by hand to illustrate the file format. They appear in neither the training nor the evaluation sets for Elder Kings 2.

[Back to the data guide](../README.md)
