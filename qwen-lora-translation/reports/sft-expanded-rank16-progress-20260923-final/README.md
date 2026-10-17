# Expanded real-data SFT: complete rank16 optimization curve

This snapshot covers all 6,463 optimization updates and the predeclared 0/1,000/2,000/3,000/4,000/5,000/6,000/6,463 validation losses on the same 200 rows. The last loss is **1.2654120167**, the lowest among seven trained checkpoints. Translation generation and independent COMET/BLEU scoring were still pending when this chart was saved; loss does not establish translation quality.

[Training chart](training-progress.png), `plot_data.json`, `train_steps_snapshot.jsonl`, and `valid_step_*.json` preserve the underlying observations. `manifest.json` hashes the 15 original snapshot files, excluding these READMEs. The process memory plot excludes the other concurrent training process. Final test/challenge data were not used.
