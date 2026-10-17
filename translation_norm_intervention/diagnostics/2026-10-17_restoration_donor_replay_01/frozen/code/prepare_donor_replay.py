"""Freeze the preregistered clean-donor replay after parent raw files close."""
import argparse
import json
from pathlib import Path
import shutil

from extension_support import inventory, prepare_manifest, write_json


def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True)
    p.add_argument('--parent-run',type=Path,required=True);p.add_argument('--primary-run',type=Path,required=True)
    args=p.parse_args();run=args.run.resolve();parent=args.parent_run.resolve();primary=args.primary_run.resolve()
    if run.exists():raise FileExistsError(run)
    assert json.loads((parent/'status.json').read_text())['status']=='complete'
    assert json.loads((parent/'independent-audit.json').read_text())['status']=='PASS'
    protocol=json.loads((parent/'frozen/protocol.json').read_text())
    protocol.update(kind='clean_donor_replay',run_id=run.name,source_run_id=primary.name,
                    expected_records=60,max_new_tokens=0,storage='FP32',
                    question='Do all restoration donors match an independent clean-prefill replay of their exact case/node?',
                    changes=['No perturbation; no generation; replay all60clean prefills and donor nodes'],
                    command='VECLIB_MAXIMUM_THREADS=4 python frozen/code/replay_donors.py --run <THIS_RUN> --parent-run <RESTORATION_RUN> --primary-run <ORIGINAL_WORD_RUN> --model <LOCAL_MODEL>')
    frozen=run/'frozen';(frozen/'code').mkdir(parents=True)
    write_json(frozen/'protocol.json',protocol)
    for name in ['cases.jsonl','model-identity.json']:
        shutil.copy2(parent/'frozen'/name,frozen/name)
    folder=Path(__file__).parent
    shutil.copy2(folder/'donor_replay_plan_20261017.json',frozen/'predeclared-plan.json')
    for name in ['model_ops.py','radial_intervention.py','restoration.py','extension_support.py']:
        shutil.copy2(parent/'frozen/code'/name,frozen/'code'/name)
    for name in ['replay_donors.py','prepare_donor_replay.py']:
        shutil.copy2(folder/name,frozen/'code'/name)
    prepare_manifest(run,Path.cwd().resolve(),protocol)
    parent_rows=[json.loads(x) for x in (parent/'results.jsonl').read_text().splitlines()]
    primary_base=[json.loads(x) for x in (primary/'results.jsonl').read_text().splitlines() if json.loads(x)['phase']=='baseline']
    raw={parent/'results.jsonl',primary/'results.jsonl'}|{parent/r['array_file'] for r in parent_rows}|{primary/r['logits_file'] for r in primary_base}
    manifest=json.loads((run/'run-manifest.json').read_text())
    manifest['inputs']+=inventory(raw,Path.cwd().resolve())
    manifest['generation']['postprocessing']='None; no generated tokens; clean-prefill provenance audit only'
    manifest['notes'].append('Parent raw file identities frozen after parent finishes and before replay starts; the all-case/node replay plan was committed before the parent model run.')
    write_json(run/'run-manifest.json',manifest)
    write_json(run/'status.json',{'status':'prepared','clean_prefills':60,'generated_tokens':0})
    (run/'README.md').write_text('English | [中文](README_ZH.md)\n\n# Independent clean-donor replay\n\nAll60cases and predeclared donor nodes, no generated tokens. The [plan](frozen/predeclared-plan.json) was committed before parent restoration execution. Parent raw identities are frozen before replay. See [status](status.json) and [manifest](run-manifest.json).\n')
    (run/'README_ZH.md').write_text('[English](README.md) | 中文\n\n# 独立干净供体重放\n\n全部60条样本与既定供体节点，只做干净前向、生成token为0。父批次运行前已提交[方案](frozen/predeclared-plan.json)；父原始文件停止写入后、重放开始前绑定文件身份。查看[状态](status.json)和[清单](run-manifest.json)。\n')
    print(json.dumps({'prepared':str(run),'input_files':len(manifest['inputs'])}))


if __name__=='__main__':main()
