"""公共 HTTP 客户端：密钥只通过请求头发送，不写入日志。"""
from http.client import HTTPException
import json
import os
import time
import urllib.error
import urllib.request


INFO_TIMEOUT_SECONDS = 15
GENERATION_TIMEOUT_SECONDS = 60
RETRYABLE_HTTP = {408, 429, 502, 503, 504, 520, 521, 522, 523, 524}


def request(path, payload=None):
    key = os.environ.get('CEVAL_API_KEY', '').strip()
    if not key:
        raise ValueError('请设置 CEVAL_API_KEY 环境变量。')
    base = os.environ.get('CEVAL_API_URL', 'http://127.0.0.1:8000').rstrip('/')
    req = urllib.request.Request(base + path,
        data=None if payload is None else json.dumps(payload, ensure_ascii=False).encode('utf-8'),
        headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'})
    timeout = INFO_TIMEOUT_SECONDS if payload is None else GENERATION_TIMEOUT_SECONDS
    attempts = 3 if path == '/generate/reliable' else 1
    for attempt in range(attempts):
        last = attempt == attempts - 1
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            if last or exc.code not in RETRYABLE_HTTP:
                raise RuntimeError(f'HTTP {exc.code}: {exc.read().decode("utf-8", errors="replace")}') from None
            exc.close()
        except (OSError, HTTPException, json.JSONDecodeError) as exc:
            if last:
                reason = exc.reason if isinstance(exc, urllib.error.URLError) else exc
                if isinstance(reason, TimeoutError):
                    raise TimeoutError(f'{path} 等待超过 {timeout} 秒。请检查接口；已有实验可用 --resume 续跑。') from exc
                raise
        time.sleep(2 ** attempt)


def generate(messages, config, *, run_id, sample_id, call_id, seed, do_sample=False):
    generation = dict(config['generation'], do_sample=do_sample)
    payload = {'run_id': run_id, 'sample_id': sample_id, 'call_id': call_id,
               'messages': messages, 'seed': seed, 'generation_config': generation}
    started = time.perf_counter()
    result = request('/generate/reliable', payload)
    elapsed = round(time.perf_counter() - started, 6)
    if result.get('replayed'):
        result['client_elapsed_seconds'] = None
        result['recovery_elapsed_seconds'] = elapsed
    else:
        result['client_elapsed_seconds'] = elapsed
    return {'request': payload, 'response': result}
