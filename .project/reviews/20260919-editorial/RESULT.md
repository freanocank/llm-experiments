# 公众号整理、实验合并与去重记录

2026-09-19 完成。按用户最新要求由 Codex 直接整理，并把旧行为项目的文件实际并入 `repetition-mechanism`，删除旧目录。

## 最终位置

**现在只需打开 `repetition-mechanism` 一个研究文件夹。** 旧项目剩余的 514 个内容文件全部迁入；这次是实际合并，不是保留旧目录的快捷方式。

| 原材料 | 合并后位置，均相对 repetition-mechanism |
|---|---|
| 0／1／8 示例原始实验 | `experiment/` |
| 早期来源、制作脚本、稿件、证据包 | `source/`、`scripts/`、`article/`、`evidence_package_20260919/` |
| 行为分析与图表 | 并入 `analysis/`、`figures/`；没有内容冲突或覆盖 |
| 旧的中英文 README | `docs/behavioral_baseline/README.md`、`README_ZH.md` |
| 旧 DELIVERY_MANIFEST.json | `support/behavioral_baseline_DELIVERY_MANIFEST.json`，避免与机制的 `delivery_manifest.json` 大小写冲突 |

逐文件去向与迁移前指纹见 [merge.json](merge.json)。总入口是[统一研究项目](../../../repetition-mechanism/README_ZH.md)，阅读顺序见[研究材料索引](../../docs/重复生成研究索引.md)。

合并前只有部分原始来源重合，旧项目的完整报告、稿件、脚本与证据包并未全部包含；现在独有材料也已迁入。目录可以合并，各次实测仍是不同批次，不把副本计成新样本。

## 去重与文稿整理

旧解压包中的 465 个内容文件与现用证据包对应文件逐字节一致。验证恢复 ZIP 后清理旧副本；其不同的 `.DS_Store` 仅为系统视图元数据，也保留在备份。清理记录见 [deduplication.json](deduplication.json)。机制的六个相同来源副本仍作为冻结输入保留。

公众号目录增加一个总 README，分为选题规划、Base／Instruct 当前稿、重复生成专题和历史稿；原附件保留原位。八个顶层条目的去向见 [execution.json](execution.json)。专题入口引用已有材料，尚未新增完整文章。

44 个原有文稿/资料文件中，40 个保持原字节；4 个只更新了 11 处记录在案的链接。当前发布包六个文件及 ZIP 保持原字节，目录内容仍与原 ZIP 一致。文稿中的代码框、数据、科学叙述没有改写。

历史选编稿仍有两处引用指向整理前就缺失的同一个 `Base与Instruct_第一篇实验补充.md`，已在历史目录说明；没有伪造替代材料。没有新增失效链接。

## 核查范围

- 812 个原有实验内容文件在迁移后保持原字节，另有四份目录 README 随结构更新。
- 另外两处实验文件只修正路径：当前 `code/common.py` 的行为来源位置，以及旧文章两处图片链接；均逐字核对只有这些变化。
- 719 个受保护文件和 66 个第二轮封存文件哈希不变。保护索引只迁移 484 个位置，保留原大小和 SHA-256；修改前索引另有备份，没有重新计算指纹来接受内容变化。
- 历史执行代码、运行清单、原始输入输出和证据包保持原字节；其中的旧绝对路径是当时来源，需通过迁移记录定位，不能把它们当成更新过的运行配置。

见 [validation.json](validation.json)、[仓库与本地附件检查](repo_check.json)、[维护工具测试](maintenance_tests.txt)。检查只验证文件、路径及维护工具，不新增推理或重新认证科学结论。

## 恢复

本机恢复材料在 `.organization/editorial-20260919/`，不随普通 Git 克隆分发：

| 备份 | 用途 |
|---|---|
| `articles-before.zip` | 整理前 47 个文稿文件条目 |
| `duplicate-package-before.zip` | 已清理旧解压包的 466 个条目，含系统元数据 |
| `behavior-before-merge.zip` | 实际合并前的完整旧行为项目 |
| `maintenance-before.zip` | 首次整理前的目录说明与清单 |
| `merge-maintenance-before.zip` | 合并前的代码、保护索引、附件索引和维护文件 |

先解压到新的临时目录，再按迁移记录选择恢复，避免覆盖后续编辑。
