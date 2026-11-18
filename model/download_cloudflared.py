"""Fetch a pinned official Cloudflare release and verify its published SHA-256."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent / '.runtime'

def main():
    release = json.loads((ROOT / 'cloudflared-release.json').read_text())
    asset = next(x for x in release['assets'] if x['name'] == 'cloudflared-windows-amd64.exe')
    url, size = asset['browser_download_url'], asset['size']
    chunks = ROOT / 'cloudflared_chunks'
    chunks.mkdir(exist_ok=True)
    step = 4 * 1024 * 1024
    jobs = [(i, start, min(size, start + step) - 1) for i, start in enumerate(range(0, size, step))]
    def fetch(job):
        i, start, end = job
        path = chunks / f'{i:04d}.bin'
        expected = end - start + 1
        for attempt in range(6):
            present = path.stat().st_size if path.exists() else 0
            if present == expected:
                return
            if present > expected:
                raise RuntimeError('Oversized chunk')
            offset = start + present
            tail = path.with_suffix('.tail')
            r = subprocess.run(['curl.exe', '--fail', '--location', '--silent', '--show-error',
                '--connect-timeout', '15', '--max-time', '75', '--range', f'{offset}-{end}',
                url + f'?range={offset}&attempt={attempt}', '--output', str(tail),
                '--write-out', '%{http_code}'], capture_output=True, text=True)
            if r.stdout == '206' and tail.exists():
                if tail.stat().st_size > expected - present:
                    raise RuntimeError('Invalid ranged response')
                with path.open('ab') as output, tail.open('rb') as source:
                    shutil.copyfileobj(source, output)
                tail.unlink()
        if not path.exists() or path.stat().st_size != expected:
            raise RuntimeError(f'Incomplete chunk {i}')
    with ThreadPoolExecutor(max_workers=14) as pool:
        for n, future in enumerate(as_completed([pool.submit(fetch, job) for job in jobs]), 1):
            future.result()
            print(f'Cloudflared chunks: {n}/{len(jobs)}', flush=True)
    staging = ROOT / 'cloudflared.verified.part'
    with staging.open('wb') as output:
        for i, _, _ in jobs:
            with (chunks / f'{i:04d}.bin').open('rb') as source:
                shutil.copyfileobj(source, output)
    with staging.open('rb') as source:
        digest = 'sha256:' + hashlib.file_digest(source, 'sha256').hexdigest()
    if digest != asset['digest']:
        raise RuntimeError('Official release SHA-256 mismatch')
    staging.replace(ROOT / 'cloudflared.exe')
    print('Verified official release ' + release['tag_name'], flush=True)

if __name__ == '__main__':
    main()
