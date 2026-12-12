# Were the right vectors restored?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

To check what we put back into the model, we processed each of the 60 original prompts again and stopped before generating any text. Every vector matched the value used in the restoration run.

The 5,917 checks also covered first-token scores. Those scores matched both the [restoration run](../../runs/2026-10-17_geometry_restoration_01/README.md) and the [earlier 1.5B study](../../runs/2026-10-17_radial_marked_cpu_fp32_03/README.md). See [how the final log was preserved](../../extension_reports/2026-10-17/donor-manifest-finalization.json).

[Records](results.jsonl) · [Summary](summary.json) · [Protocol](frozen/protocol.json) · [Replay plan](frozen/predeclared-plan.json)

[Checks](technical-checks.json) · [Check details](technical-checks.jsonl) · [Status](status.json) · [Runtime](runtime.json)

[Log](run.log) · [Manifest](run-manifest.json) · [Local arrays](arrays/README.md)

[All diagnostics](../README.md)
