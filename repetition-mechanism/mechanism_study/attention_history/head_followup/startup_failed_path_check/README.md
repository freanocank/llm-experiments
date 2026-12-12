# Why the first launch stopped before inference

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The path check followed a symbolic link and compared the resulting path to the configured one. The paths differed, so the program stopped before loading the model. File sizes, modification times and configuration hashes matched.

The [next launch](../runs/README.md) compared the configured paths consistently and produced the trial results.

- **Failure note and console output**  [NOTE.md](NOTE.md) · [run.log](run.log)
- **Files and status at launch**  [frozen/](frozen/) · [runs/](runs/README.md)

[Attention head experiment](../README.md)
