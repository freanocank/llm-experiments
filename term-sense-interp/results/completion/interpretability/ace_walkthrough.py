"""读现有7B干预结果，演示恢复比例为什么不等于答对；无需加载模型。"""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[3]
p=ROOT/'results/patching/completion-7b-patch-v2.jsonl'
rows=[json.loads(line) for line in p.open()]
r=next(r for r in rows if r['term']=='ace' and r['layer']==24 and r['mode']=='term_src')
print('真实记录：ace，7B，第25个block输出后的同词游戏状态移植')
print(f"原始日常语境分数差：{r['base_margin']:.5f}")
print(f"原始游戏语境分数差：{r['clean_margin']:.5f}")
print(f"干预后分数差：      {r['margin']:.5f}")
print(f"分数变化：{r['margin']:.5f} - ({r['base_margin']:.5f}) = {r['shift']:.5f}")
print(f"恢复比例：{r['shift']:.5f} / ({r['clean_margin']:.5f} - ({r['base_margin']:.5f})) = {r['recovery']:.0%}")
print('干预后仍为负数：此首token指标仍偏向日常候选。100%恢复不等于翻译正确。')
