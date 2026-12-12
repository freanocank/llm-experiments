# 报告里的附件在哪里？

[公开范围和校验方法](../docs/公开范围.md) · [维护指南](../docs/维护指南.md) · [当前附件索引](local-artifacts.json)

克隆仓库后可以直接查报告、代码、图表和公开的文字记录。部分分析还需要原始数组。索引中有文件名，并不表示能够下载。`download_url: null` 表示没有公开下载地址。

1. 在索引里搜索相对路径或文件名。每一项列出字节数与 SHA-256，可用来确认找到的文件与当时的版本一致。
2. 有完整的本地附件时，从根目录运行 `python3 -B .project/scripts/check_repo.py --local-artifacts`。只克隆了公开仓库时，省略最后一个参数。
3. 找不到条目时，先看对应批次的说明。索引不覆盖所有未公开的材料，例如原始私人语料、模型权重、环境、部分评阅表和媒体文件。

## 附件数量怎样变化？

| 日期 | 这次增加了什么 | 累计 |
|---|---|---:|
| 2026-10-17 | [残差流后续实验](local-artifacts-20261017-extensions-v1.json)新增 1,748 份数组。[新旧对照](residual-extensions-index-comparison-20261017.json)核实此前的 7,169 项没有变化。 | 8,917 |
| 2026-12-12 | [NetHack](../../nethack-agent-interp/README_ZH.md)新增 33 份模型激活记录。索引开头的采集时间仍对应 10 月的快照。 | 8,950 |

[最初的公开范围](../evidence/publication-scope-20261017.json)记录哪些材料留在本地。后续增加附件时只登记已停止写入的文件，并保留旧版本供比对。

## Which files are available?

The [register](local-artifacts.json) lists paths, byte counts and SHA-256 hashes for local arrays, archives, adapters and other files. An empty download URL means the file has no public download. Some withheld files have no entry. The October snapshot contained 8,917 entries. The [NetHack study](../../nethack-agent-interp/README.md) added 33 in December, bringing the count to 8,950.

Use `python3 -B .project/scripts/check_repo.py` to check a public checkout. Add `--local-artifacts` only when the registered files are available locally. See [public evidence and verification](../docs/公开范围.md).
