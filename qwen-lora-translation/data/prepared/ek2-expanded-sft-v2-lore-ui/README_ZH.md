# EK2 真实语料扩充 v2：lore／普通UI

准备状态，尚未训练。保留v1全部6463条，追加465条原项目译文；新增条目在v1中仅因分组100条上限落选，原MetricX-QE阈值已通过。新增类型分布：{'ui_misc': 193, 'lore_description': 272}。仅对这两类放宽到每组400条；冻结valid／prompt与v1逐字节一致，test/challenge不参与。自动筛选不是人工翻译质量认证，增加数据也会增加训练步数。详细来源、排除和样本统计见summary.json／selection_decisions.jsonl／manifest.json。
