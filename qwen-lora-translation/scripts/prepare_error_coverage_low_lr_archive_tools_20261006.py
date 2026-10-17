"""Prepare one additive Artifact Tool workbook builder and independent XML audit."""
from pathlib import Path
import json
from error_coverage_low_lr_support_20261006 import *


def main():
    check_frozen()
    old=ROOT/'reports/error-coverage-queue-20261004'
    mappings=[('难例覆盖','低率难例'),('ErrorCoverage','LowLrCoverage'),
        ('reports/error-coverage-20261004','reports/error-coverage-low-lr-20261006'),
        ('configs/error_coverage_20261004.json','configs/error_coverage_low_lr_20261006.json'),
        ('.error-coverage-staging.xlsx','.error-coverage-low-lr-staging.xlsx'),
        ('expanded58_dpo','lower_lr58_dpo'),('batch2_dpo','expanded58_dpo'),('batch1_dpo','batch2_dpo')]
    builder=(old/'workbook.mjs').read_text();validator=(old/'verify_workbook.py').read_text()
    for before,after in mappings:builder=builder.replace(before,after);validator=validator.replace(before,after)
    builder=builder.replace("'error-coverage-'+new Date()", "'error-coverage-low-lr-'+new Date()")
    builder=builder.replace("await render('独立回放结果'", "await render('难例覆盖结果'").replace("await render('独立回放回归逐条'", "await render('难例覆盖回归逐条'")
    builder=builder.replace("['冻结GRPO起点','原batch1 DPO','原batch2 SFT','原44对纯DPO','新增14对DPO']", "['冻结GRPO起点','旧44对DPO','旧batch2 SFT','58对LR1e-6','58对LR5e-7']")
    builder=builder.replace("title(ss,'真实难例覆盖的DPO对照','原44对加14对实际难例；同44次更新、88次曝光，token与重复次数不同。')", "title(ss,'真实难例覆盖的DPO低学习率对照','同58对、原G750、顺序与44更新；只把学习率1e-6降到5e-7。')")
    builder=builder.replace('新增难例组通过既定点值门槛','低学习率组通过既定点值门槛').replace('新增难例组未通过全部门槛','低学习率组未通过全部门槛')
    builder=builder.replace('新增−原DPO','低率−LR1e-6').replace('新增−原SFT','低率−旧SFT').replace('新增−G750','低率−G750').replace('新增−DeepSeek','低率−DeepSeek')
    start=builder.index('const notes=[');end=builder.index('notes.forEach',start)
    notes=[
        '同原G750、全32层rank16/scale20、beta0.1、fresh Adam；只把学习率1e-6降到5e-7。',
        '同58对、semantic42顺序、44次更新/88次曝光，7557chosen和7312rejected token，最长638完整token。',
        '每两条未裁剪梯度平均后一次clip1；固定44末步，22仅诊断，不从高学习率终点续训。',
        '旧44可微参考复用，新14同图复算；低率组全部58参考常量与高率组逐项、整份JSON完全相同。',
        '四短/长梯度身份、三平均梯度、保存重载/重置/首更新复算和全200原生验证实际执行。',
        '高率58对的500译文/分数与DeepSeek十轮缓存复用，缓存复用不是新增随机重复。',
        '来源、原译、实际负例不改写；助手判断非人工金标。部分采样错误在greedy已正确，偏好拟合不代表部署改善。',
        '开发200和已暴露回归300多次探索，分组重采样2000次是描述证据；challenge100正文关闭。',
        '保留全文及全部评分；超容量暂缺整组COMET，不截断、删除或部分平均。',
        'COMET可能漏检语义错误，不能把分数上涨当人工正确率；保留全部局部退化与反例。',
        '逐条L/M和数据J/K留人工复核，空格尚未填；全部旧评价、图表和工作簿内容保留。',
        '累计Metal峰值包括技术探针，计时含目标诊断且不含启动/验证，不作算法效率因果结论。']
    builder=builder[:start]+'const notes='+json.dumps(notes,ensure_ascii=False)+';\n'+builder[end:]
    builder=builder.replace("title(tr,'原44对与新增14对训练轨迹','固定44次更新，数据及顺序不同；峰值含技术探针，计时不含启动和验证。')", "title(tr,'同58对高低学习率训练轨迹','同数据/顺序/44更新；峰值含技术探针，计时不含启动和验证。')")
    builder=builder.replace('原44 DPO损失','LR1e-6 DPO损失').replace('新增14 DPO损失','LR5e-7 DPO损失').replace('原44梯度','LR1e-6梯度').replace('新组梯度','LR5e-7梯度').replace('原44更新秒','高率更新秒').replace('原44峰值GB','高率峰值GB').replace('原44 chosen token','高率chosen token').replace('原44 9步均值','高率9步均值').replace('原44累计秒','高率累计秒').replace('原44累计token','高率累计token').replace('原44验证loss','高率验证loss')
    builder=builder.replace("'纯DPO','新增14对DPO'", "'58对LR1e-6','58对LR5e-7'")
    builder=builder.replace("'纯DPO COMET','新DPO COMET','新增减原DPO'", "'LR1e-6 COMET','LR5e-7 COMET','低率减高率'")
    builder=builder.replace("['父模型','原SFT','纯DPO','新增DPO','DeepSeek','并列','均需修改']", "['父模型','原SFT','LR1e-6','LR5e-7','DeepSeek','并列','均需修改']")
    validator=validator.replace('父模型,原SFT,纯DPO,新增DPO,DeepSeek,并列,均需修改','父模型,原SFT,LR1e-6,LR5e-7,DeepSeek,并列,均需修改')
    for file,text in [('workbook.mjs',builder),('verify_workbook.py',validator)]:
        p=QUEUE/file;assert not p.exists();p.write_text(text)
    deps=Path('/home/researcher/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules')
    assert deps.is_dir();(QUEUE/'node_modules').symlink_to(deps,target_is_directory=True)
    code=(ROOT/'scripts/plot_error_coverage_v3_20261004.py').read_text().replace('error_coverage_support_20261004','error_coverage_low_lr_support_20261006').replace('plot_error_coverage_v3_20261004','plot_error_coverage_low_lr_20261006')
    code=code.replace('expanded58_dpo','lower_lr58_dpo').replace('batch2_dpo','expanded58_dpo').replace('原44对纯DPO','58对LR1e-6').replace('新增14对后的DPO','58对LR5e-7').replace('原44对DPO','58对LR1e-6').replace('新增14对DPO','58对LR5e-7').replace('新增减原DPO','低率减高率').replace('新增减G750','低率减G750').replace('新增减DeepSeek','低率减DeepSeek').replace('58对对44对：同44次更新、88次曝光\\ntoken、重复频率与负例来源不同；分数轴放大，面板标尺不同','同58对／顺序／44更新，只降学习率一半\\n分数轴放大，面板标尺不同').replace('数据与顺序不同，loss曲线不作同样本配对；计时不含启动和验证','同数据与顺序；计时含目标诊断，不含启动和验证')
    p=ROOT/'scripts/plot_error_coverage_low_lr_20261006.py';assert not p.exists();p.write_text(code);compile(code,str(p),'exec')
    compile(validator,str(QUEUE/'verify_workbook.py'),'exec')
    save(QUEUE/'archive-method-freeze.json',{'utc':utc(),'status':'METHODS_PREPARED_NOT_RUN','files':[item(QUEUE/'workbook.mjs'),item(QUEUE/'verify_workbook.py'),item(p),item(Path(__file__))]},exclusive=True)
    print('ONE_BUILDER_XML_AUDIT_AND_FIGURE_METHODS_PREPARED_NOT_RUN')


if __name__=='__main__':main()
