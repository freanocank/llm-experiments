# 离线核验

[English](README.md) | [中文](README_ZH.md) · [NetHack](../README_ZH.md) / `scripts/`

<!-- directory-readme: v1 -->

从子项目根目录执行 `python3 -B scripts/verify.py`。[verify.py](verify.py) 核对存档、事件、交接、历史批次和镜像题。它用 [audit_run.py](audit_run.py) 检查 12 月轨迹，用 [replay.py](replay.py) 在旧画面上比较不同版本的技能逻辑。不会运行游戏或模型。

[check_mirror.py](check_mirror.py) 从题面和原始调用重新评分，核对词元位置、分数排序和提前停止。
