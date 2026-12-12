# 1.5B 在 MPS 上用 FP32 加载

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

换成 1.5B 后，加载模型时仍以代码 139 退出。原因不明，随后改用 CPU。

7B 在这台机器上也遇到过同样的退出代码。两次都在评分前停止。

[方案](protocol.json) · [停止原因](failure.json)

[返回排查记录](../README_ZH.md)
