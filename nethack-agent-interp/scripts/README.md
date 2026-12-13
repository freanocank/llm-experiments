# How to check the early game records

[English](README.md) | [中文](README_ZH.md) · [NetHack](../README.md) / `scripts/`

<!-- directory-readme: v1 -->

From the `nethack-agent-interp` directory, run the following command with Python. It reads saved files without starting NetHack or loading a model.

```sh
python3 -B scripts/verify.py
```

[verify.py](verify.py) checks the imported files, event rows, September handoff, earlier trials and mirror pairs. To follow a particular check, open the corresponding script.

| Question | Script |
|---|---|
| Do the December requests agree with the recorded observations? | [audit_run.py](audit_run.py) |
| Would another version of the skill choose a different route on the same screen? | [replay.py](replay.py) |
| Did the agent choose the open square often enough to continue? | [check_mirror.py](check_mirror.py) scores the saved calls again and checks token positions, score order and the stopping rule. |
