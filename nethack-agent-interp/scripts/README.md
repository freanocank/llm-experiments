# Offline checks

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Run `python3 -B scripts/verify.py` from the project directory. [verify.py](verify.py) verifies imported files, event rows, the handoff, earlier batches and mirror pairs. It uses [audit_run.py](audit_run.py) to review the December trace and [replay.py](replay.py) to compare skill logic on recorded observations. No game or model is launched.

[check_mirror.py](check_mirror.py) verifies the raw calls, token positions, score order and early stop.
