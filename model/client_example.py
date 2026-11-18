"""Group client: standard-library-only; does not need model weights or PyTorch."""
import argparse
import json
import os
from pathlib import Path
import time
import urllib.error
import urllib.request

def generate(base_url, api_key, messages, *, run_id='member-A-demo', sample_id='demo-001',
             call_id='round-1', seed=42, do_sample=False, max_new_tokens=128):
    payload = {
        'run_id': run_id, 'sample_id': sample_id, 'call_id': call_id,
        'messages': messages, 'seed': seed,
        'generation_config': {'max_new_tokens': max_new_tokens, 'do_sample': do_sample,
                              'temperature': 0.7, 'top_p': 0.9, 'top_k': 50},
    }
    request = urllib.request.Request(base_url.rstrip('/') + '/generate',
        data=json.dumps(payload).encode('utf-8'), method='POST',
        headers={'Authorization': 'Bearer ' + api_key, 'Content-Type': 'application/json'})
    started = time.perf_counter()
    # Long enough for local inference + server queue. Do not silently retry wrong answers.
    with urllib.request.urlopen(request, timeout=900) as response:
        result = json.load(response)
    result['client_elapsed_seconds'] = round(time.perf_counter() - started, 6)
    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    default_url = os.getenv('CEVAL_API_URL', '')
    if not default_url:
        for name in ('api_url.txt', 'remote_url.txt'):
            url_file = Path(__file__).resolve().parent / name
            if url_file.exists():
                default_url = url_file.read_text(encoding='utf-8-sig').strip()
                break
    parser.add_argument('--url', default=default_url or 'http://127.0.0.1:8000')
    parser.add_argument('--sample', action='store_true')
    parser.add_argument('--prompt', default='中国的首都是哪里？A.北京 B.上海 C.广州 D.深圳。仅输出选项字母。')
    args = parser.parse_args()
    key = os.getenv('CEVAL_API_KEY', '').strip()
    if not key:
        parser.error('Set CEVAL_API_KEY to the key privately shared by the host.')
    try:
        result = generate(args.url, key, [{'role': 'user', 'content': args.prompt}], do_sample=args.sample)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except urllib.error.HTTPError as exc:
        print(f'HTTP {exc.code}: {exc.read().decode("utf-8", errors="replace")}')
        raise SystemExit(1)
