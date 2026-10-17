from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0,str(ROOT/'scripts'))
from _evaluation import classify_literal
print('教学输入（人为构造），调用真实评分代码；不是模型生成结果')
for output in ['药水','水壶','不是药水','恢复药剂','药水\n这是解释','']:
    result=classify_literal(output,'水壶','药水')
    print(repr(output), '=>', result['literal_label'], '多余行='+str(result['has_extra_lines']))
