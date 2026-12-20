# Working in exps

- Start with README.md, .project/docs/维护指南.md and the relevant experiment README.
- Maintain English and Chinese README versions with language links at the top.
  Root English is README.md; its Chinese counterpart is .project/README_ZH.md
  to keep the visible root uncluttered. Experiment READMEs use README.md and
  README_ZH.md. Root README describes only the immediate research folders;
  each directory README explains its own direct child folders and files. Keep
  detailed navigation inside the owning directory. Update the file catalog
  with python3 .project/scripts/build_file_catalog.py after layout changes.
  Do not rewrite READMEs inside frozen evidence packages just to match style.
- Keep the visible repository root limited to README.md, LICENSE and registered research
  directories (repetition-mechanism, term-sense-interp, qwen-lora-translation,
  translation_norm_intervention, nethack-agent-interp and selector-bias).
  Add independent research folders only when explicitly requested by the user;
  register them in .project/experiments.json. Put shared maintenance files under .project/.
- Group related behavioral and mechanism studies in repetition-mechanism, as
  requested by the user. Preserve distinct batch IDs and provenance when merging
  directories. Use behavioral_baseline/ for the earlier behavior
  run and mechanism_study/ for the first mechanism study plus its follow-ups.
  Do not merge their analysis/ or figures/ folders together. Do not flatten independent raw runs.
- Before changing results, read the actual plan, run manifest, status and logs.
  Missing historical fields remain unknown. Saved completion claims are not a
  substitute for checking the current batch.
- Completed raw inputs/outputs, frozen code and sealed evidence are immutable.
  A rerun gets a new directory and ID. Analysis corrections get a new analysis
  version and a note about affected conclusions. Never silently refresh frozen
  hashes to conceal changes.
- Directory maintenance and report work do not authorize model inference,
  downloads, training or overwriting evidence. Follow the user's current scope.
- Preserve concurrent work. Do not snapshot a running batch as completed, or
  overwrite another task's scripts, reports or status files.
- Shared local models resolve through LOCAL_MODEL_ROOT (default ~/Models).
  Keep local paths/configuration and weights outside Git. Historical recorded
  paths remain provenance; do not rewrite them to match this machine.
- Retain small raw outputs, configs and failure logs in Git. Use
  .project/artifacts/local-artifacts.json for excluded tensors/packages and their hashes.
  Do not blanket-ignore results/, JSONL, logs or dependency lockfiles.
- python3 .project/scripts/check_repo.py is a model-free repository check. Run it after
  maintenance. It is not validation of scientific conclusions or translation
  quality. Existing experiment tests may load models; inspect before running.
- Do not publish to GitHub, create a remote or choose public visibility or a
  license as part of local cleanup unless the user has requested that action.
