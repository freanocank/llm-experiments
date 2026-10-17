"""Write the technical companion from the verified observations and review."""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import json

ROOT=Path(__file__).resolve().parents[1]


def main():
    exp=ROOT/'experiment'
    plan=json.loads((exp/'plan.json').read_text())
    status=json.loads((exp/'status.json').read_text())
    checks=json.loads((exp/'validation.json').read_text())
    results=json.loads((exp/'metrics.json').read_text())
    notes=json.loads((ROOT/'analysis/interpretation.json').read_text())
    assert status['status']=='complete' and checks['status']=='PASS'
    local=lambda s:datetime.fromisoformat(s).astimezone(ZoneInfo('Asia/Shanghai')).strftime('%Y-%m-%d %H:%M:%S %Z')
    metrics=results['metrics']
    table=['|示例组数|条件记录数|首行后额外内容|严格连续循环|结束标记|达到上限|',
        '|---:|---:|---:|---:|---:|---:|']
    for g in results['by_shots']:
        table.append(f"|{g['shots']}|{g['n']}|{g['extra_lines']}|{g['exact_loop']}|{g['eos']}|{g['n']-g['eos']}|")
    text=f'''# 0／1／8 组示例补测：实验报告

状态：**24／24 自然生成完成；8／8 原始八组对照逐词元复现；结构与来源核验通过。**

本轮未做逐层读数、激活替换、候选向量比较或模型训练。机制研究属于独立任务。所有本轮产物位于本报告上一级目录，原项目和旧稿保持只读。

## 研究问题与设计

原始问题：长篇续写和重复是否完全依赖八组已完成示例？把原八组减为一组或零组，输出怎样改变？

两个原案例 craft / support；Qwen2.5-7B Base / Instruct；普通文本 / 同一完整聊天模板；0 / 1 / 8 组日常示例。单组固定为原最后一组 sunset。任务指令、待译句、待译词、翻译引导语、聊天外壳保持原样。合计 24 条，全部重新生成；八组的八条专门与旧长输出作完整 token 比对，不算新增独立样本。

固定 BF16、MPS、每步原始 logits 的贪心 argmax、KV cache、1024 新 token 上限，共用 EOS ID 151643 / 151645。没有采样、重复惩罚、换行截断、生成文本编辑或层内 hook。参数不更新。

开始：{local(status['started_utc'])}；完成：{local(status['updated_utc'])}。运行耗时 {status['elapsed_seconds']:.1f} 秒。PyTorch {status['torch']}，Transformers {status['transformers']}。总生成词元 {sum(m['generated_tokens'] for m in metrics)}（含 EOS）。

计划及指标定义在运行前已冻结。`plan.json` 与 `frozen/inputs.jsonl` 保存完整输入和哈希；`run.py` 仅做自然生成；`observations.jsonl` 保存全部输出 token、每步选中 token 的原始 logit / logprob、输入和停止原因。本文没有使用这些分数作机制解释。

## 指标

- 首行后额外内容：去掉开头空白后，第一条非空行之后仍有非空文字。这个狭窄指标无法识别所有同一行的解释、多个译法或格式违约。
- 严格连续循环：完全相同的 8～256 token 块，连续至少 3 个完整副本，跨度至少 48 token。排除末尾 EOS。它不覆盖两次重复、较短重复、非连续重复或语义近似重复；“未检出”不能写成完全没有重复。
- 停止：实际生成共用 EOS 为自然结束；否则到 1024 token 为观察上限。这两个结果和是否出现循环独立记录。
- 词义：仅作者侧 Agent 对实际语境的非独立、非盲判读，不计算翻译准确率，也不用预设候选词形机械判对错。

循环识别器已用独立的直接枚举法核对 40 条小型合成序列及边界案例。这些是软件检查，不是额外模型实验。原始完整输出另由正文与审读记录对照。

## 全部结果

{(exp/'results_table.md').read_text()}

按组数汇总（每组 8 条是同样两个词的不同模型／格式条件，不是独立样本概率）：

{chr(10).join(table)}

## 关键发现

{notes['main_findings']}

{notes['conclusions']}

## 词义与交付

{notes['semantic_discussion']}

Base＋普通文本的单示例 support 在 112 token 时结束，但仍续写 love / do 例题，并分别出现两次相同片段。它不满足本次“连续至少三次”的严格循环定义；这是一条说明指标边界的反例，不应默默归为完全没有重复或完全合规。

## 核验与来源

- 24 条唯一输入与输出一一对应，无缺行、重复 ID、混入旧批次或静默续跑。
- 12 对同格式、同案例、同组数的跨模型输入 token 完全相同。
- 八条八组对照的完整输出 token 与旧结果逐个相同；不是只比较首行或 32-token 前缀。
- 全部逐步 trace 与 token 序列相同；全文可由 token 解码复得；EOS 只在终止位置出现；未结束记录均恰好达到 1024。
- 模型配置与分词器的原哈希匹配；权重文件的解析路径、大小、修改时间匹配。旧实验没有权重全字节哈希，因此不声称已完成旧权重的全字节密码学核验。
- 新目录的 `source/short_comparison.jsonl` 是旧 480 条短输出快照；正文保留的旧表计数另行复算，不能并入本次删减示例实验的分母。
- 原公众号案例展开稿保存为只读快照；正文修订放在本轮 `article/`，原稿未改。

具体检查见 `experiment/validation.json`、`analysis/manuscript_validation.json` 与 `analysis/metric_algorithm_check.json`。完整 token 证据以 JSONL 为准；Markdown / HTML 是可读呈现。

## 局限

这是一项预先明确条件的两案例删减实验。删除示例同时改变内容、长度和绝对位置；没有分离纯数量、示例身份和位置效应。单示例只保留 sunset，没有穷举八种单示例。固定贪心结果不能外推随机采样的发生概率。1024-token 上限以后的行为未知。Base 套用同一聊天模板是比较条件，不是推荐部署方案。没有在本轮测量模型内部状态，不能据此定位循环原因或知识存储位置。

## 可重跑入口

见根目录 `README.md`。新运行必须用新的目标目录，不能覆盖此批。`experiment/prepare.py` 是按原位置执行的冻结脚本；迁移后使用 `scripts/reproduce.py` 复制已验证冻结输入与同一解码器即可复跑。
'''
    (ROOT/'analysis/实验报告.md').write_text(text)
    print('Wrote analysis/实验报告.md')


if __name__=='__main__':
    main()
