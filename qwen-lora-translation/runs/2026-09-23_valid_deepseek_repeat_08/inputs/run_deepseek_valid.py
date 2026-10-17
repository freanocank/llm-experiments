#!/usr/bin/env python3
"""Call official DeepSeek Flash on the same 200 frozen validation prompts."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import argparse
import json
import os
from pathlib import Path
import shutil
import time
import traceback
import urllib.error
import urllib.request

from sft_support import Recorder, read_jsonl, sha, write_json


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise urllib.error.HTTPError(req.full_url,code,'API redirect refused',headers,fp)


def run(args,rec):
    root=Path(__file__).resolve().parents[1];source=root/'runs/2026-09-22_valid_ab_01/inputs/prompts.local.jsonl'
    key=os.environ.get('DEEPSEEK_API_KEY')
    if not key:
        for line in (root/'.env.deepseek.local').read_text().splitlines():
            if line.startswith('DEEPSEEK_API_KEY='):key=line.split('=',1)[1].strip()
    if not key:raise ValueError('Missing local API configuration')
    prompts=read_jsonl(source)
    if len(prompts)!=200 or len({r['segment_id'] for r in prompts})!=200:raise ValueError('Unexpected prompt sample')
    config={'endpoint':'https://api.deepseek.com/chat/completions','model':'deepseek-flash',
        'model_id_kind':'moving API alias; retain returned model and fingerprint',
        'temperature':0,'top_p':1,'max_tokens':512,'thinking':{'type':'disabled'},'stream':False,
        'presence_penalty':0,'frequency_penalty':0,'seed':None,
        'seed_note':'Provider seed not supported/assumed; local greedy seed is not an API reproducibility guarantee.',
        'sample':'same 200 validation prompts as local A/B','prompt_file_sha256':sha(source),
        'source_documentation':['https://api-docs.deepseek.com/api/create-chat-completion/','https://api-docs.deepseek.com/guides/thinking_mode/'],
        'max_parallel_requests':2,'max_attempts_per_record':3,'timeout_seconds':60,
        'postprocessing':'strip outer whitespace only; retain complete raw provider response',
        'scope':'VALIDATION DEVELOPMENT PREVIEW; no final test, no project assets',
        'credentials':'read from local private configuration; never copied to run artifacts'}
    write_json(rec.root/'inputs/config.json',config);shutil.copyfile(__file__,rec.root/'inputs/run_deepseek_valid.py');shutil.copyfile(Path(__file__).with_name('sft_support.py'),rec.root/'inputs/sft_support.py')
    # Source-side messages only; no reference or model outputs enter requests.
    payloads=[{'model':config['model'],'messages':p['messages'],'temperature':0,'top_p':1,'max_tokens':512,'thinking':{'type':'disabled'},'presence_penalty':0,'frequency_penalty':0,'stream':False} for p in prompts]
    write_json(rec.root/'inputs/payloads.local.json',payloads)
    rec.manifest['model'].update(id='deepseek-flash',revision=None,device='DeepSeek official API')
    rec.manifest['generation'].update(do_sample=False,temperature=0,top_p=1,seed=None,max_new_tokens=512,postprocessing=config['postprocessing'])
    rec.manifest['command']=f'{os.sys.executable} scripts/run_deepseek_valid.py --run-dir {args.run_dir}';rec.save()

    def call(index):
        attempts=[];p=prompts[index];start=time.monotonic()
        for attempt in range(1,4):
            request=urllib.request.Request(config['endpoint'],data=json.dumps(payloads[index],ensure_ascii=False).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'},method='POST')
            try:
                opener=urllib.request.build_opener(NoRedirect)
                with opener.open(request,timeout=60) as response:
                    raw=json.loads(response.read());status=response.status
                if key in json.dumps(raw):raise ValueError('Credential appeared in provider response; refusing to archive it')
                choice=raw['choices'][0];message=choice['message'];usage=raw.get('usage',{})
                attempts.append({'attempt':attempt,'status':status})
                return {'index':index+1,'arm':'deepseek','segment_id':p['segment_id'],'group_id':p['group_id'],
                    'status':'ok','raw_text':message.get('content') or '',
                    'reasoning_content':message.get('reasoning_content'),'stop_reason':choice.get('finish_reason'),
                    'output_tokens':usage.get('completion_tokens'),'usage':usage,'returned_model':raw.get('model'),
                    'system_fingerprint':raw.get('system_fingerprint'),'seconds':time.monotonic()-start,
                    'received_utc':datetime.now(timezone.utc).isoformat(),'attempts':attempts,'raw_response':raw}
            except urllib.error.HTTPError as e:
                # Response bodies can contain account details; log status only.
                attempts.append({'attempt':attempt,'status':e.code})
                if e.code not in (429,500,502,503,504):break
            except Exception as e:attempts.append({'attempt':attempt,'error':type(e).__name__})
            if attempt<3:time.sleep(2**(attempt-1))
        return {'index':index+1,'arm':'deepseek','segment_id':p['segment_id'],'group_id':p['group_id'],
                'status':'exception','raw_text':'','output_tokens':0,'stop_reason':'request_failed','attempts':attempts,'seconds':time.monotonic()-start}

    results=[]
    with (rec.root/'outputs/provider_responses.local.jsonl').open('x') as raw_file:
        def record(result):
            raw_file.write(json.dumps(result,ensure_ascii=False)+'\n');raw_file.flush();results.append(result)
            if len(results)==1 or len(results)%10==0:rec.event('generation',done=len(results),total=200,ok=sum(r['status']=='ok' for r in results),failures=sum(r['status']!='ok' for r in results))
        first=call(0);record(first)
        if first['status']!='ok':raise RuntimeError('Initial API request failed; inspect status codes in the private response record')
        with ThreadPoolExecutor(max_workers=2) as pool:
            for future in as_completed([pool.submit(call,i) for i in range(1,200)]):record(future.result())
    results.sort(key=lambda r:r['index'])
    with (rec.root/'outputs/deepseek.local.jsonl').open('x') as f:
        for r in results:f.write(json.dumps({k:v for k,v in r.items() if k!='raw_response'},ensure_ascii=False)+'\n')
    usage={k:sum(r.get('usage',{}).get(k,0) or 0 for r in results) for k in ('prompt_tokens','completion_tokens','total_tokens','prompt_cache_hit_tokens','prompt_cache_miss_tokens')}
    summary={'records':200,'ok':sum(r['status']=='ok' for r in results),'failures':sum(r['status']!='ok' for r in results),
        'length_caps':sum(r['stop_reason']=='length' for r in results),'nonempty_reasoning_fields':sum(bool(r.get('reasoning_content')) for r in results),
        'returned_models':sorted({r['returned_model'] for r in results if r['status']=='ok'}),'usage':usage,
        'requests_attempted':sum(len(r['attempts']) for r in results),'scope':config['scope'],
        'billing_note':'Usage from received successful responses; no claim that timed-out attempts were unbilled.'}
    write_json(rec.root/'outputs/summary.json',summary);rec.event('complete',**summary);rec.finish('complete','API_GENERATION_COMPLETE_SCORING_PENDING')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-dir',type=Path,required=True);args=p.parse_args();rec=Recorder(args.run_dir)
    try:run(args,rec)
    except BaseException as e:
        (rec.root/'logs/failure.txt').write_text(traceback.format_exc());rec.event('failed',error=type(e).__name__,message=str(e));rec.finish('failed','NOT_PASSED');raise

if __name__=='__main__':main()
