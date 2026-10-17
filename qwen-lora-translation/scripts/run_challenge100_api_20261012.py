"""Ten complete DeepSeek Flash repeats, independently journaled, hard USD5 reserve."""
import fcntl
import threading
import time
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from challenge100_support_20261012 import *
from run_deepseek_valid import NoRedirect

API_CONFIG = ROOT / 'configs/challenge100_api_20261012.json'

def payload(messages):
    return {'model': 'deepseek-flash', 'messages': messages, 'temperature': 0, 'top_p': 1,
            'max_tokens': 512, 'thinking': {'type': 'disabled'}, 'stream': False,
            'presence_penalty': 0, 'frequency_penalty': 0}

def reserve_usd(body):
    input_bound = len(json.dumps(body['messages'], ensure_ascii=False).encode('utf-8')) + 256
    return (input_bound * 0.3 + 512 * 1.2) / 1_000_000

def main():
    check_frozen()
    lock_file = (RUN / 'logs/api.lock').open('a')
    fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    prompts = rows(RUN / 'inputs/prompts.jsonl')
    assert len(prompts) == 100
    if not API_CONFIG.exists():
        config = {'utc': utc(), 'authorization': 'User explicitly selected ten repeats on these 100 challenge entries, with USD5 maximum new fees.',
                  'endpoint': 'https://api.deepseek.com/chat/completions', 'model': 'deepseek-flash',
                  'version_from_official_docs': 'DeepSeek-V4.1-Flash', 'repeats': 10, 'records_per_repeat': 100,
                  'max_attempts_per_entry_per_repeat': 3, 'workers': 8, 'hard_cap_usd': 5.0,
                  'price_bound_usd_per_million': {'input_cache_miss': 0.3, 'output': 1.2},
                  'pricing_source': 'https://api-docs.deepseek.com/quick_start/pricing/',
                  'model_source': 'https://api-docs.deepseek.com/quick/_start/pricing/',
                  'checked_utc': '2026-10-12T06:20:00+00:00', 'payload_without_messages': payload([]),
                  'budget_policy': 'Reserve UTF8 message bytes plus256 input tokens and all512 output tokens at peak prices before every attempt; never refund failed/uncertain attempts. Stop before exceeding5.',
                  'interpretation': 'Mean and spread of all ten complete runs, no best-of-ten selection; 100 unique source entries, not1000 independent examples.',
                  'source_files': [item(CONFIG), item(RUN / 'inputs/prompts.jsonl'), item(Path(__file__)), item(ROOT / 'scripts/run_deepseek_valid.py')]}
        save(API_CONFIG, config, exclusive=True)
    config = read(API_CONFIG); verify(config['source_files'])
    key = os.environ.get('DEEPSEEK_API_KEY')
    if not key:
        for line in (ROOT / '.env.deepseek.local').read_text().splitlines():
            if line.startswith('DEEPSEEK_API_KEY='): key = line.split('=', 1)[1].strip()
    assert key, 'Missing local API credential'
    ledger_path = RUN / 'logs/api-reservations.jsonl'
    ledger = rows(ledger_path) if ledger_path.exists() else []
    spent = sum(x['reservation_usd'] for x in ledger)
    mutex = threading.Lock(); abort = threading.Event()
    nominal = 10 * sum(reserve_usd(payload(x['messages'])) for x in prompts)
    assert nominal <= config['hard_cap_usd']
    save(QUEUE / 'api-budget-preflight.json', {'utc': utc(), 'nominal_requests': 1000, 'first_attempt_upper_bound_usd': nominal, 'hard_cap_usd': 5.0})
    event('api_started', nominal_requests=1000, workers=8, first_attempt_upper_bound_usd=nominal, reserved_so_far_usd=spent)

    def one(cell, prompt, journal):
        nonlocal spent
        body_object = payload(prompt['messages']); body = json.dumps(body_object, ensure_ascii=False).encode()
        prior = sum(x['cell'] == cell and x['segment_id'] == prompt['segment_id'] for x in ledger)
        for attempt in range(prior + 1, 4):
            if abort.is_set(): raise RuntimeError('Stopped after an API failure')
            reservation = reserve_usd(body_object)
            with mutex:
                if spent + reservation > 5.0:
                    abort.set(); raise RuntimeError('USD5 conservative cap reached')
                entry = {'utc': utc(), 'cell': cell, 'segment_id': prompt['segment_id'], 'attempt': attempt,
                         'reservation_usd': reservation, 'payload_sha256': hashlib.sha256(body).hexdigest()}
                append(ledger_path, entry); ledger.append(entry); spent += reservation
            request = urllib.request.Request(config['endpoint'], data=body,
                headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'}, method='POST')
            start = time.monotonic()
            try:
                with urllib.request.build_opener(NoRedirect).open(request, timeout=90) as response:
                    raw_bytes = response.read(); raw = json.loads(raw_bytes)
                if key in raw_bytes.decode('utf-8', errors='replace'):
                    raise ValueError('Credential echoed; raw response excluded for security')
                assert len(raw['choices']) == 1
                choice = raw['choices'][0]; message = choice['message']; usage = raw['usage']
                value = {'system': cell, 'status': 'ok', 'index': prompt['index'], 'segment_id': prompt['segment_id'],
                         'group_id': prompt['group_id'], 'raw_text': message.get('content') or '',
                         'stop_reason': choice.get('finish_reason'), 'output_tokens': usage.get('completion_tokens'),
                         'usage': usage, 'returned_model': raw.get('model'), 'provider_response': raw,
                         'generated_token_ids': None, 'token_ids_note': 'Provider does not expose generated token IDs in this API response.',
                         'attempt': attempt, 'utc': utc(), 'seconds': time.monotonic() - start,
                         'payload_sha256': hashlib.sha256(body).hexdigest()}
                with mutex: append(journal, value)
                assert not message.get('reasoning_content'), 'Unexpected thinking output retained; comparison stopped'
                assert choice.get('finish_reason') in ('stop', 'length'), 'Unexpected finish reason retained'
                assert usage['completion_tokens'] <= 512
                assert usage['prompt_tokens'] <= len(json.dumps(body_object['messages'], ensure_ascii=False).encode()) + 256
                return value
            except Exception as error:
                code = error.code if isinstance(error, urllib.error.HTTPError) else None
                error_body = None
                if isinstance(error, urllib.error.HTTPError):
                    b = error.read(); text_body = b.decode('utf-8', errors='replace')
                    error_body = text_body if key not in text_body else '[credential echo redacted]'
                with mutex:
                    append(RUN / 'logs/api-failures.jsonl', {'utc': utc(), 'cell': cell, 'segment_id': prompt['segment_id'],
                        'attempt': attempt, 'error_type': type(error).__name__, 'http_status': code, 'response_body': error_body,
                        'reservation_usd': reservation})
                retry = code in (429, 500, 502, 503, 504) or isinstance(error, (TimeoutError, urllib.error.URLError))
                if not retry or attempt == 3:
                    abort.set(); raise RuntimeError('API request failed; sanitized failure and source identity retained') from None
                time.sleep(min(2**(attempt - 1), 4))
        raise RuntimeError('Previous attempts exhausted')

    for repeat in range(1, 11):
        cell = f'DS_{repeat:02}'
        journal = RUN / f'logs/{cell}.responses.jsonl'
        output = RUN / f'outputs/{cell}.jsonl'
        complete = RUN / f'outputs/{cell}.complete.json'
        if complete.exists(): verify(read(complete)['files']); continue
        old = rows(journal) if journal.exists() else []
        done = {r['segment_id']: r for r in old}
        assert len(done) == len(old), 'Duplicate output: never silently choose a response'
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(one, cell, prompt, journal) for prompt in prompts if prompt['segment_id'] not in done]
            try:
                for future in as_completed(futures):
                    value = future.result(); done[value['segment_id']] = value
                    if len(done) == 1 or len(done) % 25 == 0:
                        event('api_progress', cell=cell, completed=len(done), total=100, reserved_upper_bound_usd=spent)
            except BaseException:
                abort.set()
                for future in futures: future.cancel()
                raise
        assert len(done) == 100
        if not output.exists():
            for prompt in prompts: append(output, done[prompt['segment_id']])
        actual = rows(output)
        assert [r['segment_id'] for r in actual] == [r['segment_id'] for r in prompts]
        save(complete, {'status': 'PASS', 'utc': utc(), 'records': 100, 'system': cell,
             'caps': sum(r['stop_reason'] == 'length' for r in actual), 'empty': sum(not r['raw_text'].strip() for r in actual),
             'returned_models': sorted({str(r['returned_model']) for r in actual}), 'files': [item(output), item(journal)]}, exclusive=True)
        event('api_round_complete', cell=cell, reserved_upper_bound_usd=spent)
    results = [r for i in range(1, 11) for r in rows(RUN / f'outputs/DS_{i:02}.jsonl')]
    totals = {k: sum(r['usage'].get(k, 0) for r in results) for k in ('prompt_tokens', 'completion_tokens', 'prompt_cache_hit_tokens', 'prompt_cache_miss_tokens')}
    peak_estimate = (totals['prompt_tokens'] * 0.3 + totals['completion_tokens'] * 1.2) / 1_000_000
    assert peak_estimate <= spent <= 5
    save(RUN / 'outputs/api-complete.json', {'status': 'PASS', 'utc': utc(), 'successful_requests': len(results),
        'total_attempts': len(ledger), 'conservative_reserved_usd': spent, 'hard_cap_usd': 5.0,
        'successful_usage': totals, 'successful_usage_peak_estimate_usd': peak_estimate, 'invoice_verified': False,
        'returned_models': sorted({str(r['returned_model']) for r in results}),
        'fingerprints': sorted({str(r['provider_response'].get('system_fingerprint')) for r in results}),
        'failed_attempt_reservations_not_refunded': True}, exclusive=True)
    event('api_complete', records=len(results), conservative_reserved_usd=spent, peak_usage_estimate_usd=peak_estimate)

if __name__ == '__main__':
    try: main()
    except BaseException:
        save(RUN / f'logs/api-failure-{os.getpid()}.json', {'utc': utc(), 'message': 'API stopped; inspect sanitized per-attempt records, no authorization headers archived'}, exclusive=True)
        raise RuntimeError('Challenge API stopped; inspect sanitized journals') from None
