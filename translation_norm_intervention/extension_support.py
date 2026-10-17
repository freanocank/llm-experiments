"""Frozen input inventories and incremental evidence for the extension batches."""
from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import psutil
import torch
import transformers

ROOT = Path(__file__).resolve().parents[1]


def utc(): return datetime.now(timezone.utc).isoformat()


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(4*1024*1024), b''): digest.update(chunk)
    return digest.hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def load_cases(run):
    return [json.loads(line) for line in (run/'frozen/cases.jsonl').read_text().splitlines()]


def inventory(paths, repository):
    return [{'path':str(p.relative_to(repository)), 'bytes':p.stat().st_size, 'sha256':sha(p)} for p in sorted(paths) if p.is_file()]


def prepare_manifest(run, repository, protocol):
    manifest = {
        'schema_version':1, 'experiment_id':'translation-norm-intervention',
        'run_id':run.name, 'created_utc':utc(), 'status':'planned',
        'validation_status':'NOT_RUN', 'question':protocol['question'],
        'baseline_run_id':protocol['source_run_id'],
        'changes_from_baseline':protocol['changes'],
        'code':{'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=repository,text=True).strip(),
                'dirty':True,'dirty_scope':'New frozen run preparation; execution uses only hashed frozen/code snapshots.'},
        'environment':{'python':platform.python_version(),'platform':platform.platform(),
                       'dependencies_file':None,'torch':torch.__version__,'transformers':transformers.__version__,
                       'threads':4,'VECLIB_MAXIMUM_THREADS':'4'},
        'model':{'id':protocol['model_id'],'revision':protocol.get('upstream_revision'),
                 'tokenizer_id':protocol['model_id'],'tokenizer_revision':protocol.get('upstream_revision'),
                 'dtype':'float32','device':'cpu','storage':protocol.get('storage','FP32')},
        'generation':{'do_sample':False,'temperature':None,'top_p':None,'seed':0,
                      'repetition_penalty':1.,'max_new_tokens':protocol['max_new_tokens'],
                      'eos_token_ids':None,'other_stop_rules':[],'postprocessing':'Tokenizer decoding only; raw IDs retained.'},
        'command':protocol['command'],
        'inputs':inventory((run/'frozen').rglob('*'),repository),'outputs':[],
        'notes':['Existing cases are reused and exposed; this is an extension/replication, not a new independent test set.',
                 'No training, paid API calls or model downloads. Human semantic certification is not run.']}
    write_json(run/'run-manifest.json',manifest)


def verify_inputs(run, repository):
    manifest=json.loads((run/'run-manifest.json').read_text())
    for row in manifest['inputs']:
        p=repository/row['path']
        if not p.is_file() or p.stat().st_size!=row['bytes'] or sha(p)!=row['sha256']:
            raise AssertionError(('Frozen input changed',row['path']))


def seal(run, repository, status='complete', validation='NOT_RUN'):
    verify_inputs(run,repository)
    p=run/'run-manifest.json'; d=json.loads(p.read_text())
    d.update(status=status,validation_status=validation)
    d['outputs']=inventory((p for p in run.rglob('*') if p.is_file() and 'frozen' not in p.relative_to(run).parts
                            and p.name not in {'run-manifest.json','README.md','README_ZH.md'}),repository)
    write_json(p,d)


class Evidence:
    def __init__(self,run):
        self.run=run; self.rows=[]; self.checks=[]
        self.initial_swap=psutil.swap_memory().used

    def status(self,phase,**extra):
        v=psutil.virtual_memory()
        if v.available<2*1024**3 and psutil.swap_memory().used-self.initial_swap>4*1024**3:
            raise MemoryError('Own experiment stopped at resource guard; available<2GiB and swap growth>4GiB')
        value={'status':'running','phase':phase,'records':len(self.rows),'updated_utc':utc(),
               'available_memory_bytes':v.available,'own_rss_bytes':psutil.Process().memory_info().rss,**extra}
        write_json(self.run/'status.json',value)
        print(json.dumps(value),flush=True)

    def check(self,name,passed,**details):
        row={'name':name,'passed':bool(passed),**details}; self.checks.append(row)
        with (self.run/'technical-checks.jsonl').open('a') as f:f.write(json.dumps(row,allow_nan=False)+'\n')
        if not passed: raise AssertionError(row)

    def append(self,row,logits,**vectors):
        path=self.run/'arrays'/f"{row['record_id']}.npz";path.parent.mkdir(exist_ok=True)
        np.savez_compressed(path,logits=logits,**vectors)
        row['array_file']=str(path.relative_to(self.run))
        with (self.run/'results.jsonl').open('a') as f:f.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n')
        self.rows.append(row)

    def finish(self,engine,**extra):
        write_json(self.run/'technical-checks.json',{'status':'PASS','checks':self.checks})
        write_json(self.run/'status.json',{'status':'complete','records':len(self.rows),'forward_calls':engine.forward_calls,
                                         'completed_utc':utc(),**extra})
        write_json(self.run/'runtime.json',{'python':sys.version,'torch':torch.__version__,
                'transformers':transformers.__version__,'platform':platform.platform(),'compute_dtype':'float32',
                'storage':getattr(engine,'storage_conversion','ordinary FP32'),
                'generation_config_archived_not_sampling':engine.model.generation_config.to_dict(),
                'actual_decoding':'manual greedy argmax; original EOS; no processors',
                'training_updates':0,'model_downloads':0,'paid_API_calls':0})


def radial_checks(evidence,record):
    hook=record['hook']
    evidence.check('radial_hook_once',hook['interventions']==1 and hook['hook_calls']==1,record=record['record_id'])
    evidence.check('radial_geometry',abs(hook['norm_ratio']/record['alpha']-1)<=.006 and hook['cosine_before_after']>=.99998,record=record['record_id'])
