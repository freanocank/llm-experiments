"""Private report package from already audited DPO/SFT artifacts, no inference."""
import csv
import hashlib
import io
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT/'reports/deployment-sft-20261008'
PACKAGE = REPORT/'部署难例与SFT对照资料包-20261008.zip'


def sha(b): return hashlib.sha256(b).hexdigest()


def main():
    assert not PACKAGE.exists()
    summary=json.loads((REPORT/'summary.json').read_text())
    audit=json.loads((REPORT/'independent-audit.json').read_text())
    assert audit['status']=='PASS' and audit['summary']['sha256']==sha((REPORT/'summary.json').read_bytes())
    rec=json.loads((ROOT/'reports/deployment-sft-queue-20261008/workbook-postcommit-check.json').read_text())
    assert rec['status']=='PASS' and rec['sheets']==126 and rec['charts']==208
    oldzip=ROOT/'reports/deployment-error-dpo-20261008/部署难例实验资料包-20261008.zip'
    oldproof=json.loads((oldzip.parent/'package-verification.json').read_text())
    assert oldproof['status']=='PASS_ZIP_CRC_ALL_INCLUDED_SOURCE_HASHES_AND_CSV_ROWS'
    assert sha(oldzip.read_bytes())==oldproof['sha256']
    files={};sources=[]
    with zipfile.ZipFile(oldzip) as old:
        assert old.testzip() is None
        for name in old.namelist():
            if not name.endswith('/'):files['上一轮DPO/'+name]=old.read(name)
    sources.append({'path':str(oldzip),'sha256':sha(oldzip.read_bytes()),'copied_members':len(files)})
    paths=[REPORT/n for n in ['summary.json','independent-audit.json','dev-selection.json','selected-cases.json','case-review.json','repetition-contribution.json','dev200.comparison.json','regression300.comparison.json','dev200__deployment53_sft.scores.json','regression300__deployment53_sft.scores.json','same53-scores.png','same53-intervals.png','same53-training.png','figure-source-manifest.json']]
    paths += [ROOT/'configs/deployment_sft_20261008.json',ROOT/'docs/33-同53原译纯SFT目标对照.md']
    for parent in [ROOT/'reports/deployment-sft-greedy-diagnostic-20261008',ROOT/'reports/deployment-error-greedy-diagnostic-v2-20261008']:
        paths += [parent/n for n in ['generated-candidates.jsonl','semantic-review.json','raw-audit.json']]
    run=ROOT/'runs/2026-10-08_deployment_sft_01'
    paths += [run/n for n in ['run-manifest.json','logs/train_steps.jsonl','outputs/result.json','outputs/technical-probe-audit.json','outputs/reload-check.json','outputs/all-objective-probes.json','outputs/all-accumulation-probes.json','inputs/training_order.json','outputs/valid_step_0000.json','outputs/valid_step_0022.json','outputs/valid_step_0044.json'] if (run/n).exists()]
    paths += list((ROOT/'runs/2026-10-08_deployment_sft_generation_01/outputs').glob('*.jsonl'))
    q=ROOT/'reports/deployment-sft-queue-20261008'
    paths += [q/n for n in ['workbook-update-receipt.json','workbook-preservation-check.json','workbook-visual-check.json','workbook-postcommit-check.json','workbook-saved-render-check.json']]
    for p in paths:
        assert p.is_file()
        b=p.read_bytes();rel=str(p.relative_to(ROOT));files['同53SFT/'+rel]=b;sources.append({'path':str(p),'sha256':sha(b),'bytes':len(b)})
    out=io.StringIO(); w=csv.writer(out);w.writerow(['评测范围','系统','COMET','BLEU','chrF','说明'])
    for split,title in [('dev200','开发200'),('regression300','已暴露回归300')]:
        info=summary['splits'][split]
        for label,key in [('原44DPO','batch2_dpo'),('同53DPO','deployment53_dpo'),('同53SFT','deployment53_sft'),('DeepSeek十轮均值',None)]:
            values=[info['metrics'][m][key] if key else info['comparisons'][m]['DeepSeek10_mean'] for m in ['COMET','BLEU','chrF']]
            w.writerow([title,label,*[format(v,'.6f') for v in values],'探索/回归，非独立确认；SFT回归有一条重复' if key=='deployment53_sft' else '既有冻结缓存'])
    files['先看这里/评测概览.csv']=out.getvalue().encode('utf-8-sig')
    cases=json.loads((REPORT/'selected-cases.json').read_text())['rows'];reviews=json.loads((REPORT/'case-review.json').read_text())['rows'];notes={x['segment_id']:x['observation_zh'] for x in reviews}
    out=io.StringIO();w=csv.writer(out);w.writerow(['范围','ID','英文原文','项目原译','同53DPO','同53SFT','DeepSeek第1轮','助手复核理由（非人工金标）','你的评价','你的备注'])
    for r in cases:w.writerow([r['split'],r['segment_id'],r['source'],r['reference'],r['translations']['deployment53_dpo'],r['translations']['deployment53_sft'],r['translations']['DS_01'],notes[r['segment_id']],'',''])
    files['先看这里/40条代表与反例.csv']=out.getvalue().encode('utf-8-sig')
    files['先看这里/说明.txt']=(
        '截至2026-10-08的本地部署难例DPO与同53原译SFT对照。先看8行评测概览和40条全文案例；包含正负结果、重复译文和空白人工评价栏。案例是固定旧例与极端/结构线索，不是随机总体准确率样本。\n\n'
        '两目标都从原G750起跑，同53真实原文/未改写项目原译/顺序、44更新88曝光、7731原译token。DPO另优化7533负例token；SFT为0，目标归一化和算力不同。只有助手复核，不是人工金标。完整500全文/原始token/分数与独立审计、原53训练数据和9真实负例来源、训练曲线/日志、两组训练侧30条greedy诊断都保留。\n\n'
        '同53SFT开发COMET略高DeepSeek十轮均值、BLEU升，但COMET低G750，未过事前门槛；暴露回归三指标仍低DeepSeek，有正常EOS的四次clone短循环，不能删条。原9已见具体错误DPO修复6、SFT修复3，不代表独立准确率。挑战正文封存，开发和300回归反复探索，不能据此宣布全面或稳定超过DeepSeek。\n\n'
        '主Excel另存于原项目工作簿，留档快照126页208原生图，SHA '+rec['current_sha256']+'。本包不复制大工作簿或模型权重。全部文件仅供本地授权研究、内部汇报和人工复核，未外发或发布；来源及许可沿原项目README。新负例刷新试验尚无质量结果，不混入已完成分数。\n'
    ).encode()
    # Fail closed if a credential-like string accidentally reached any textual file.
    for name,b in files.items():
        if name.endswith(('.json','.jsonl','.csv','.txt','.md')):
            assert not re.search(rb'\bsk-[A-Za-z0-9]{24,}|Bearer\s+[A-Za-z0-9._-]{24,}',b), 'Credential-like content in '+name
    manifest={'utc':datetime.now(timezone.utc).isoformat(),'scope':'COMPLETED53DPO_AND53SFT_ONLY_NO_NEW_REFRESH_SCORES','sources':sources,'members':[{'name':n,'sha256':sha(b),'bytes':len(b)} for n,b in files.items()]}
    files['SOURCE_MANIFEST.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
    with zipfile.ZipFile(PACKAGE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,b in files.items():z.writestr(name,b)
    with zipfile.ZipFile(PACKAGE) as z:
        assert z.testzip() is None and len(z.namelist())==len(files)
        assert all(z.read(n)==b for n,b in files.items())
        assert len(list(csv.reader(io.StringIO(z.read('先看这里/评测概览.csv').decode('utf-8-sig')))))==9
        assert len(list(csv.reader(io.StringIO(z.read('先看这里/40条代表与反例.csv').decode('utf-8-sig')))))==41
    for s in sources:assert sha(Path(s['path']).read_bytes())==s['sha256']
    proof={'status':'PASS','utc':datetime.now(timezone.utc).isoformat(),'path':str(PACKAGE),'sha256':sha(PACKAGE.read_bytes()),'bytes':PACKAGE.stat().st_size,'members':len(files),'source_hashes_readback':True,'ZIP_CRC':'PASS','summary_data_rows':8,'full_cases':40,'new_SFT_outputs':500,'new_API_calls':0,'model_weights_included':False,'challenge_body_included':False,'workbook_snapshot_sha256':rec['current_sha256']}
    (REPORT/'package-verification.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');print(json.dumps(proof,ensure_ascii=False))


if __name__=='__main__':main()
