# Reading about repetition in language models

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The [original reading notes in Chinese](user_literature_notes.txt) discuss why language models repeat words and sentences. For how those ideas informed our choice of interventions, see the [methods walkthrough](../docs/README.md) and the [annotated bibliography in Chinese](../docs/LITERATURE.md).

The experiments take two different approaches. One asks whether the model uses earlier copies of the text to predict the next token. The other asks whether suppressing particular feed-forward units changes the continuation. Compare [history masking](../attention_history/runs/README.md) with [unit suppression](../neuron_pilot/README.md).

[Mechanism study](../README.md)
