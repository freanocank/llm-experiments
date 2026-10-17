#!/usr/bin/env python3
"""Budgeted official Flash requests; same frozen source-only final messages."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import threading
import time
import urllib.error
import urllib.request

from final_eval_support import (check_result_ids, event, file_item, frozen,
    read_jsonl, ROOT, timestamp, write_json, write_jsonl)
from run_deepseek_valid import NoRedirect


def payload(prompt, api):
    return {**{k: api[k] for k in ('model', 'temperature', 'top_p', 'max_tokens',
        'thinking', 'presence_penalty', 'frequency_penalty', 'stream')},
        'messages': prompt['messages']}


def reservation(body, prices):
    # Deliberately conservative billing estimate, not a tokenizer equivalence claim.
    input_allowance = len(json.dumps(body['messages'], ensure_ascii=False).encode('utf-8'))+256
    return (input_allowance*prices['input_cache_miss']
            +body['max_tokens']*prices['output'])/1_000_000


def run_api(run):
    frozen(run)
    protocol = json.loads((run/'inputs/final_protocol.json').read_text())
    api = protocol['api']
    prompts = read_jsonl(run/'inputs/prompts.local.jsonl')
    bodies = [payload(p, api) for p in prompts]
    prices = api['prices_peak_per_million_usd']
    max_reserved = sum(reservation(b, prices) for b in bodies)*api['max_attempts']
    if max_reserved > api['budget_usd']:
        raise ValueError('Conservative full-run budget exceeds the frozen spending cap')
    key = os.environ.get('DEEPSEEK_API_KEY')
    if not key:
        for line in (ROOT/'.env.deepseek.local').read_text().splitlines():
            if line.startswith('DEEPSEEK_API_KEY='):
                key = line.split('=', 1)[1].strip()
    if not key:
        raise ValueError('Missing local DeepSeek credential')
    write_json(run/'inputs/api_payloads.local.json', bodies)
    write_json(run/'outputs/api_budget_preflight.json', {'max_reserved_usd_all_attempts': max_reserved,
        'cap_usd': api['budget_usd'], 'requests': len(bodies), 'actual_billed_cost': None,
        'note': 'Peak-price conservative reservation; unknown timed-out billing retained separately.'})
    lock = threading.Lock()
    reserved = 0.0
    abort = threading.Event()
    ledger = (run/'outputs/api_attempts.local.jsonl').open('x')

    def reserve(index, attempt):
        nonlocal reserved
        estimate = reservation(bodies[index], prices)
        with lock:
            if reserved+estimate > api['budget_usd']:
                abort.set()
                raise ValueError('API reserved budget reached')
            reserved += estimate
            ledger.write(json.dumps({'utc': timestamp(), 'index': index+1, 'attempt': attempt,
                'reservation_usd': estimate, 'cumulative_reserved_usd': reserved})+'\n')
            ledger.flush()

    def call(index):
        p = prompts[index]
        attempts = []
        start = time.monotonic()
        common = {k: p[k] for k in ('segment_id', 'group_id', 'split', 'index')}
        common['cell'] = 'E'+str(p['condition'])
        for attempt in range(1, api['max_attempts']+1):
            if abort.is_set():
                break
            reserve(index, attempt)
            request = urllib.request.Request(api['endpoint'], method='POST',
                data=json.dumps(bodies[index], ensure_ascii=False).encode(),
                headers={'Authorization': 'Bearer '+key, 'Content-Type': 'application/json'})
            try:
                with urllib.request.build_opener(NoRedirect).open(request, timeout=api['timeout_seconds']) as response:
                    content = response.read(4*1024*1024).decode()
                    status = response.status
                if key in content:
                    abort.set()
                    raise ValueError('Credential appeared in provider response; response not saved')
                raw = json.loads(content)
                choice = raw['choices'][0]
                message = choice['message']
                usage = raw.get('usage', {})
                attempts.append({'attempt': attempt, 'status': status})
                return {**common, 'status': 'ok', 'raw_text': message.get('content') or '',
                    'reasoning_content': message.get('reasoning_content'),
                    'stop_reason': choice.get('finish_reason'), 'usage': usage,
                    'output_tokens': usage.get('completion_tokens'),
                    'returned_model': raw.get('model'), 'system_fingerprint': raw.get('system_fingerprint'),
                    'received_utc': timestamp(), 'seconds': time.monotonic()-start,
                    'attempts': attempts, 'raw_response': raw}
            except urllib.error.HTTPError as error:
                attempts.append({'attempt': attempt, 'status': error.code})
                if error.code in (401, 403):
                    abort.set()
                if error.code not in (429, 500, 502, 503, 504):
                    break
            except Exception as error:
                attempts.append({'attempt': attempt, 'error': type(error).__name__})
            if attempt < api['max_attempts'] and not abort.is_set():
                time.sleep(2**(attempt-1))
        return {**common, 'status': 'exception', 'raw_text': '', 'output_tokens': 0,
            'stop_reason': 'request_failed', 'seconds': time.monotonic()-start, 'attempts': attempts}

    results = []
    try:
        with (run/'outputs/provider_responses.local.jsonl').open('x') as stream:
            def record(result):
                stream.write(json.dumps(result, ensure_ascii=False, allow_nan=False)+'\n')
                stream.flush()
                results.append(result)
                if len(results) == 1 or len(results) % 25 == 0:
                    event(run, 'api_generation', done=len(results), total=len(prompts),
                          failures=sum(r['status'] != 'ok' for r in results))
            first = call(0)
            record(first)
            if first['status'] != 'ok':
                raise RuntimeError('First API request failed; status-only evidence saved')
            with ThreadPoolExecutor(max_workers=api['max_parallel_requests']) as pool:
                futures = [pool.submit(call, i) for i in range(1, len(prompts))]
                for future in as_completed(futures):
                    record(future.result())
            if abort.is_set():
                raise RuntimeError('API execution stopped by authentication, privacy or budget guard')
    finally:
        ledger.close()
    outputs = []
    for condition in (0, 1):
        cell = 'E'+str(condition)
        rows = sorted((r for r in results if r['cell'] == cell), key=lambda r: r['index'])
        check_result_ids(rows, prompts, cell)
        path = run/f'outputs/{cell}.local.jsonl'
        write_jsonl(path, [{k: v for k, v in r.items() if k != 'raw_response'} for r in rows])
        outputs.append(file_item(path, run))
    usage = {k: sum(r.get('usage', {}).get(k, 0) or 0 for r in results)
             for k in ('prompt_tokens', 'completion_tokens', 'total_tokens',
                       'prompt_cache_hit_tokens', 'prompt_cache_miss_tokens')}
    successful_peak_estimate = ((usage['prompt_tokens']-usage['prompt_cache_hit_tokens'])*prices['input_cache_miss']
        +usage['prompt_cache_hit_tokens']*prices['input_cache_hit']+usage['completion_tokens']*prices['output'])/1_000_000
    if successful_peak_estimate > api['budget_usd']:
        raise ValueError('Returned usage exceeded the configured budget; no more calls')
    summary = {'status': 'COMPLETE', 'records': len(results),
        'failures': sum(r['status'] != 'ok' for r in results), 'usage': usage,
        'attempts': sum(len(r['attempts']) for r in results),
        'returned_models': sorted({r['returned_model'] for r in results if r['status'] == 'ok'}),
        'fingerprints': sorted({str(r['system_fingerprint']) for r in results if r['status'] == 'ok'}),
        'reserved_usd_including_uncertain_attempts': reserved,
        'successful_responses_peak_price_estimate_usd': successful_peak_estimate,
        'actual_billed_cost': None, 'outputs': outputs,
        'billing_note': 'Successful usage estimate only; timeouts may also have been billed.'}
    write_json(run/'outputs/E.completion.json', summary)
    event(run, 'api_complete', records=len(results), failures=summary['failures'],
          peak_price_usage_estimate_usd=successful_peak_estimate)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True)
    run_api(parser.parse_args().run_dir.resolve())
