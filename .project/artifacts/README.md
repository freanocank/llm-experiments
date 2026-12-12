# 仓库外附件

[公开范围和校验方法](../docs/公开范围.md) · [Public evidence and verification](../docs/公开范围.md)

The initial inventory predates the public privacy review. Later entries cover the NetHack study. Some withheld exports have no inventory entry. Review workbooks, private corpus derivatives, media exports and device snapshots are unavailable in this clone.

[local-artifacts.json](local-artifacts.json)记录 Git 排除的 `.pt`／`.npz`／`.npy` 向量、ZIP、LoRA 适配器、私人评价工作簿及旧运行清单引用的本地私有文件的相对路径、字节数与 SHA-256。原文件仍保留在本地。`download_url: null` 表示没有发布下载地址。

索引不包含基座模型、虚拟环境、重复解压包、检查缓存或原始私人语料。正常克隆可阅读代码、配置、文本证据、报告和图表；依赖完整向量的重分析需要另行取得匹配附件。取得后用 `python3 .project/scripts/check_repo.py --local-artifacts` 核对。

每份新清单只对停止写入的批次做快照。旧清单和新旧差异记录保留，不能刷新指纹来掩盖原数据变化。创建与核对方法见[维护指南](../docs/维护指南.md)。仓库公开不表示这些附件已经可以从 GitHub 下载。

公开分支采用当前文件快照；包含已排除数组的旧 Git 历史只留在本地审计分支。运行清单中的准备提交可能仅在本地历史中可解析，公开副本使用随批次保存的冻结代码和 SHA-256。见[公开范围记录](../evidence/publication-scope-20261017.json)。

2026 年 10 月 17 日的残差扩展将索引增至 8,917 项，新增1,748个本地数值附件；原7,169项身份全部匹配。见[新快照](local-artifacts-20261017-extensions-v1.json)及[比较回执](residual-extensions-index-comparison-20261017.json)。新增数组仍无下载地址。

On 12 December 2026, the [NetHack studies](../../nethack-agent-interp/README.md) added 33 local activation files to the inventory. The public repository contains their paths, sizes and SHA-256 digests. The original capture timestamp applies to the October snapshot.

2026 年 12 月 12 日，[NetHack 研究](../../nethack-agent-interp/README_ZH.md)新增 33 份本地张量记录，索引合计 8,950 项。文件本身留在本地。索引中的原始采集时间对应 10 月的快照。
