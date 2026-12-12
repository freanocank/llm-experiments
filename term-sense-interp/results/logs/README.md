# Which step failed or restarted?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Start with `crash1.log` and `crash2.log` for the original errors. Follow the same model or batch through the extraction and rerun logs. Files ending in `DONE` mark the end of a job. The [rerun report](../completion/FINAL_REPORT.md) lists which outputs passed the checks.

### Errors and reruns

[crash1.log](crash1.log) · [crash2.log](crash2.log) · [extract_exp219_fixed.log](extract_exp219_fixed.log) · [pipeline_fixed.log](pipeline_fixed.log) · [rerun_all.log](rerun_all.log)

### Downloading model files

[dl_14b_instruct.log](dl_14b_instruct.log) · [dl_7b_instruct_fix.log](dl_7b_instruct_fix.log) · [dl_7bi_v2.log](dl_7bi_v2.log) · [dl_Qwen2.5-0.5B.log](dl_Qwen2.5-0.5B.log) · [dl_alt_batch1.log](dl_alt_batch1.log) · [download.log](download.log) · [download_05b.log](download_05b.log) · [download_05b_14b.log](download_05b_14b.log) · [downloads.log](downloads.log) · [instruct_downloads.log](instruct_downloads.log) · [ms_downloads.log](ms_downloads.log)

### Extracting scores and neutral prompts

[extract_1.5b.log](extract_1.5b.log) · [extract_1.5b_v2.log](extract_1.5b_v2.log) · [extract_1.5b_v3.log](extract_1.5b_v3.log) · [extract_1.5b_v4.log](extract_1.5b_v4.log) · [extract_7b.log](extract_7b.log) · [extract_exp166.log](extract_exp166.log) · [extract_exp166_7b.log](extract_exp166_7b.log) · [extract_exp219.log](extract_exp219.log) · [extract_exp219_7b.log](extract_exp219_7b.log) · [extract_exp224.log](extract_exp224.log) · [extract_exp224_7b.log](extract_exp224_7b.log) · [extract_exp95.log](extract_exp95.log) · [extract_exp95_7b.log](extract_exp95_7b.log) · [f2_neutral.log](f2_neutral.log) · [neutral_1.5b.log](neutral_1.5b.log) · [neutral_1.5b_v2.log](neutral_1.5b_v2.log) · [neutral_1.5b_v3.log](neutral_1.5b_v3.log) · [neutral_exp166.log](neutral_exp166.log)

### Replacing states

[f4_patch15b.log](f4_patch15b.log) · [f5_patch7b.log](f5_patch7b.log) · [m5_patch15b.log](m5_patch15b.log) · [m5_patch7b.log](m5_patch7b.log) · [p15b_full.log](p15b_full.log) · [p7b_full.log](p7b_full.log) · [patch_1.5b.log](patch_1.5b.log) · [patch_1.5b_v2.log](patch_1.5b_v2.log) · [patch_7b.log](patch_7b.log) · [patch_7b_hf.log](patch_7b_hf.log) · [patch_exp166.log](patch_exp166.log) · [patch_exp166_7b.log](patch_exp166_7b.log) · [patch_smoke.log](patch_smoke.log)

### Generated answers

[fg_05b.log](fg_05b.log) · [fg_05bi.log](fg_05bi.log) · [fg_14_all.log](fg_14_all.log) · [fg_14b.log](fg_14b.log) · [fg_14bi.log](fg_14bi.log) · [fg_14bi2.log](fg_14bi2.log) · [fg_15b.log](fg_15b.log) · [fg_15bi.log](fg_15bi.log) · [fg_15bi2.log](fg_15bi2.log) · [fg_all.log](fg_all.log) · [fg_i_all.log](fg_i_all.log)

### Candidate scoring

[wl_14b.log](wl_14b.log) · [wl_15b.log](wl_15b.log) · [wl_7b.log](wl_7b.log) · [wl_internlm.log](wl_internlm.log) · [wl_llama.log](wl_llama.log) · [wl_yi.log](wl_yi.log) · [wl_yi2.log](wl_yi2.log) · [wl_yi3.log](wl_yi3.log)

### Condition 6 and 7 runs

[c6_05b.log](c6_05b.log) · [c6b_05b.log](c6b_05b.log) · [c6c_05b.log](c6c_05b.log) · [c6d_05b.log](c6d_05b.log) · [c7_14b.log](c7_14b.log) · [c7_15b.log](c7_15b.log) · [c7_15bi.log](c7_15bi.log) · [c7_7b.log](c7_7b.log) · [c7_7bi.log](c7_7bi.log) · [m3_cond6_15b.log](m3_cond6_15b.log) · [m3_cond6_7b.log](m3_cond6_7b.log)

### Job order and completion markers

[MASTER_DONE](MASTER_DONE) · [RERUN_DONE](RERUN_DONE) · [RUN_ALL_DONE](RUN_ALL_DONE) · [SCALES_DONE](SCALES_DONE) · [final_pipeline.log](final_pipeline.log) · [master.log](master.log) · [queue_v2.log](queue_v2.log) · [run_all.log](run_all.log) · [run_scales.log](run_scales.log)

### Earlier job identifiers

[e1_15b.log](e1_15b.log) · [f1_15b.log](f1_15b.log) · [f3_7b.log](f3_7b.log) · [f3b_7b.log](f3b_7b.log) · [i05b_v2.log](i05b_v2.log) · [i14b.log](i14b.log) · [i14b2.log](i14b2.log) · [i14b3.log](i14b3.log) · [i14b4.log](i14b4.log) · [i14b5.log](i14b5.log) · [i15b_v2.log](i15b_v2.log) · [i15b_v3.log](i15b_v3.log) · [i7b.log](i7b.log) · [itemvar_15b.log](itemvar_15b.log) · [m1_7b.log](m1_7b.log) · [m2_14b.log](m2_14b.log) · [m2b_14b.log](m2b_14b.log) · [m2c_14b.log](m2c_14b.log) · [m2d_14b.log](m2d_14b.log) · [m4_exp224-05b-instruct.log](m4_exp224-05b-instruct.log) · [m4_exp224-15b-instruct.log](m4_exp224-15b-instruct.log) · [m4_exp224-7b-instruct.log](m4_exp224-7b-instruct.log) · [m6_health.log](m6_health.log) · [r1_15b.log](r1_15b.log) · [r2_05b.log](r2_05b.log) · [r3_7b.log](r3_7b.log) · [s1_05b.log](s1_05b.log) · [s2_14b.log](s2_14b.log)
