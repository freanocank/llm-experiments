# DeepSeek Flash 10 轮复测曲线

`ten-rounds.png`展示同一 200 条开发集的 10 次完整 API 翻译在 COMET 与 corpus BLEU 上的波动，并画出原始一轮和当前最佳已完成的本地 rank8／全32层模型。它不代表 10 个独立数据集，也不作逐句择优。

`chart-receipt.json`记录来源 `summary.json`、绘图脚本及图像的 SHA256；源分数和逐轮译文见[正式评分报告](../deepseek-repeat-scores-20260923/README_ZH.md)。图中的纵轴为局部缩放，精确差值以报告中的数字为准。
