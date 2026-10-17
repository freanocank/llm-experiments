"""Ten fixed source-only DeepSeek repetitions, two workers and a hard budget."""
import fcntl
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from independent_test_support_20260927 import *
from run_deepseek_valid import NoRedirect

def main():
    check_frozen()
    lock_file=(RUN/'logs/api.lock').open('a');fcntl.flock(lock_file,fcntl.LOCK_EX|fcntl.LOCK_NB)
    p=protocol();prompts=rows(RUN/'inputs/prompts.jsonl')
    key=os.environ.get('DEEPSEEK_API_KEY')
    if not key:
        for line in (ROOT/'.env.deepseek.local').read_text().splitlines():
            if line.startswith('DEEPSEEK_API_KEY='):key=line.split('=',1)[1].strip()
    if not key:raise ValueError('Missing local API credential')
    ledger_path=RUN/'logs/api-reservations.jsonl'
    ledger=rows(ledger_path) if ledger_path.exists() else []
    spent=sum(r['reservation_usd'] for r in ledger)
    mutex=threading.Lock();abort=threading.Event()
    nominal=sum(reserve_usd(api_payload(r['messages'])) for r in prompts)*10
    assert nominal<=p['api']['hard_cap_usd']
    usage_totals={'prompt_tokens':0,'completion_tokens':0}
    event('api_started',nominal_requests=3000,hard_cap_usd=p['api']['hard_cap_usd'],reserved_so_far=spent)

    def one(cell,prompt,journal):
        nonlocal spent
        payload=api_payload(prompt['messages']);body=json.dumps(payload,ensure_ascii=False).encode()
        prior=sum(r['cell']==cell and r['segment_id']==prompt['segment_id'] for r in ledger)
        for attempt in range(prior+1,4):
            if abort.is_set():raise RuntimeError('Stopped after another request failed')
            reserve=reserve_usd(payload)
            with mutex:
                if spent+reserve>p['api']['hard_cap_usd']:
                    abort.set();raise RuntimeError('Conservative API budget cap reached')
                entry={'utc':utc(),'cell':cell,'segment_id':prompt['segment_id'],'attempt':attempt,
                    'reservation_usd':reserve,'payload_sha256':hashlib.sha256(body).hexdigest(),
                    'status':'reserved_before_request_including_uncertain_billing'}
                append(ledger_path,entry);ledger.append(entry);spent+=reserve
            request=urllib.request.Request(p['api']['endpoint'],data=body,
                headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'},method='POST')
            started=time.monotonic()
            try:
                with urllib.request.build_opener(NoRedirect).open(request,timeout=60) as response:
                    raw=json.loads(response.read())
                if key in json.dumps(raw):raise ValueError('Credential in response; refusing archival')
                choice=raw['choices'][0];message=choice['message'];usage=raw.get('usage',{})
                if message.get('reasoning_content'):
                    raise ValueError('Thinking was returned despite disabled setting')
                value={'cell':cell,'index':prompt['index'],'segment_id':prompt['segment_id'],
                    'group_id':prompt['group_id'],'status':'ok','raw_text':message.get('content') or '',
                    'stop_reason':choice.get('finish_reason'),'output_tokens':usage.get('completion_tokens'),
                    'usage':usage,'returned_model':raw.get('model'),'provider_response':raw,
                    'attempt':attempt,'utc':utc(),'seconds':time.monotonic()-started,
                    'payload_sha256':hashlib.sha256(body).hexdigest()}
                with mutex:append(journal,value)
                return value
            except Exception as error:
                code=error.code if isinstance(error,urllib.error.HTTPError) else None
                # Never persist arbitrary exception bodies/headers that might echo credentials.
                with mutex:append(RUN/'logs/api-failures.jsonl',{'utc':utc(),'cell':cell,
                    'segment_id':prompt['segment_id'],'attempt':attempt,'error_type':type(error).__name__,
                    'http_status':code,'reservation_usd':reserve})
                retry=(code in (429,500,502,503,504) or isinstance(error,(TimeoutError,urllib.error.URLError)))
                if not retry or attempt==3:
                    abort.set();raise RuntimeError(f'API failed: {type(error).__name__}, HTTP {code}; full row retained pending') from None
                time.sleep(min(2**(attempt-1),4))
        raise RuntimeError('Prior attempts exhausted; no automatic replacement requests')

    for repeat in range(1,11):
        cell=f'DS_{repeat:02}';journal=RUN/f'logs/{cell}.responses.jsonl'
        complete=RUN/f'outputs/{cell}.complete.json'
        if complete.exists():
            verify(read(complete)['files']);check_outputs(cell,prompts);continue
        existing=rows(journal) if journal.exists() else []
        done={r['segment_id']:r for r in existing}
        assert len(done)==len(existing),'Duplicate completed API output; do not silently choose one'
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(one,cell,row,journal) for row in prompts if row['segment_id'] not in done]
            try:
                for future in as_completed(futures):
                    value=future.result();done[value['segment_id']]=value
                    if len(done)==1 or len(done)%25==0:
                        event('api_progress',cell=cell,done=len(done),total=300,reserved_upper_bound_usd=spent)
            except BaseException:
                abort.set()
                for future in futures:future.cancel()
                raise
        assert len(done)==300
        output=RUN/f'outputs/{cell}.jsonl'
        if not output.exists():
            with output.open('x') as stream:
                for prompt in prompts:stream.write(json.dumps(done[prompt['segment_id']],ensure_ascii=False)+'\n')
        results=check_outputs(cell,prompts)
        save(complete,{'status':'PASS','utc':utc(),'records':300,'cell':cell,'files':[item(output),item(journal)],
            'caps':sum(r['stop_reason']=='length' for r in results),
            'empty':sum(not r['raw_text'].strip() for r in results),
            'returned_models':sorted({str(r['returned_model']) for r in results})},exclusive=True)
        event('api_round_complete',cell=cell,reserved_upper_bound_usd=spent)
    all_rows=[row for repeat in range(1,11) for row in check_outputs(f'DS_{repeat:02}',prompts)]
    for row in all_rows:
        for field in usage_totals:usage_totals[field]+=row['usage'].get(field,0)
    estimate=(usage_totals['prompt_tokens']*0.3+usage_totals['completion_tokens']*1.2)/1_000_000
    save(RUN/'outputs/api-complete.json',{'status':'PASS','utc':utc(),'successful_requests':len(all_rows),
        'total_attempts':len(ledger),'conservative_reserved_usd':spent,'hard_cap_usd':p['api']['hard_cap_usd'],
        'successful_usage':usage_totals,'peak_usage_estimate_usd':estimate,'invoice_verified':False,
        'returned_models':sorted({str(r['returned_model']) for r in all_rows}),
        'fingerprints':sorted({str(r['provider_response'].get('system_fingerprint')) for r in all_rows}),
        'failed_attempt_reservations_not_refunded':True},exclusive=True)
    event('api_complete',records=len(all_rows),conservative_reserved_usd=spent)

if __name__=='__main__':
    try:main()
    except BaseException as error:
        save(RUN/f'logs/api-failure.{os.getpid()}.json',{'utc':utc(),'error_type':type(error).__name__,
            'message':'API process stopped; see sanitized per-attempt journal; no credential bodies archived'},exclusive=True)
        raise RuntimeError('Independent test API stopped; inspect sanitized journals') from None
