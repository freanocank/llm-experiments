# runs — Raw first-round Base/Instruct execution records

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Raw first-round Base/Instruct execution records.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- [base/](base/README.md) — Raw Base-model generations, probes and patching results.

- [instruct/](instruct/README.md) — Raw Instruct-model generations, probes and patching results.

## Files in this directory

- [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json) — Record that inference resources were released. Fields include: `released`, `completed_utc`, `families`, `reason`.

- [run.log](run.log) — Terminal output containing progress or failure evidence.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

These files retain data or process records from their own runs. Check filenames together with model, condition and batch identity. Preserve raw inputs/outputs and create a separate directory for a new run.

[Return to the parent guide](../README.md)
