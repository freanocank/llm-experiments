# Do cached and recomputed scores agree?


[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The 54 local arrays let us compare two ways of scoring the same next token. One reuses earlier attention calculations. The other processes the full input again. These checks cover both scaling the vector and restoring it.

[Translation table](../analysis_v1/all-output-review.csv) · [Run manifest](../run-manifest.json) · [File sizes and SHA-256 hashes](../../../../.project/artifacts/local-artifacts.json)
