"""Resumable range downloader for AMD's official Windows ROCm wheels."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import shutil
import subprocess
import urllib.request
import urllib.parse

ROOT = Path(__file__).resolve().parent / '.runtime'
WHEELS = ROOT / 'wheels'
BASE = 'https://repo.radeon.com/rocm/windows/rocm-rel-7.2.1/'
NAMES = ['torch-2.9.1+rocm7.2.1-cp312-cp312-win_amd64.whl',
         'rocm_sdk_core-7.2.1-py3-none-win_amd64.whl',
         'rocm_sdk_devel-7.2.1-py3-none-win_amd64.whl',
         'rocm_sdk_libraries_custom-7.2.1-py3-none-win_amd64.whl']

def main():
    WHEELS.mkdir(exist_ok=True)
    step = 8 * 1024 * 1024
    specs = []
    jobs = []
    sizes_file = ROOT / 'wheel_sizes.json'
    sizes = json.loads(sizes_file.read_text()) if sizes_file.exists() else {}
    for name in NAMES:
        url = BASE + urllib.parse.quote(name)
        if name not in sizes:
            with urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=40) as response:
                sizes[name] = int(response.headers['Content-Length'])
            sizes_file.write_text(json.dumps(sizes, indent=2))
        size = sizes[name]
        target = WHEELS / name
        if target.exists() and target.stat().st_size == size:
            continue
        chunks = ROOT / 'wheel_chunks' / name
        chunks.mkdir(parents=True, exist_ok=True)
        specs.append((target, chunks, size))
        for i, start in enumerate(range(0, size, step)):
            jobs.append((url, chunks / f'{i:04d}.bin', start, min(size, start + step) - 1))
    def fetch(job):
        url, path, start, end = job
        expected = end - start + 1
        for attempt in range(8):
            present = path.stat().st_size if path.exists() else 0
            if present == expected:
                return
            if present > expected:
                raise RuntimeError(f'Oversized chunk: {path}')
            offset = start + present
            tail = path.with_suffix('.tail')
            result = subprocess.run(['curl.exe', '--fail', '--location', '--silent', '--show-error',
                '--connect-timeout', '20', '--max-time', '90',
                '--range', f'{offset}-{end}', url + f'?range={offset}&attempt={attempt}',
                '--output', str(tail), '--write-out', '%{http_code}'], capture_output=True, text=True)
            if result.stdout == '206' and tail.exists():
                received = tail.stat().st_size
                if received > expected - present:
                    raise RuntimeError('Range response exceeded expected size.')
                with path.open('ab') as output, tail.open('rb') as source:
                    shutil.copyfileobj(source, output)
                tail.unlink()
        if not path.exists() or path.stat().st_size != expected:
            raise RuntimeError(f'Incomplete chunk after resumptions: {path}')
    with ThreadPoolExecutor(max_workers=32) as pool:
        for n, future in enumerate(as_completed([pool.submit(fetch, job) for job in jobs]), 1):
            future.result()
            if n % 12 == 0 or n == len(jobs):
                print(f'AMD wheel chunks: {n}/{len(jobs)}', flush=True)
    for target, chunks, size in specs:
        with target.open('wb') as output:
            for i in range((size + step - 1) // step):
                with (chunks / f'{i:04d}.bin').open('rb') as source:
                    shutil.copyfileobj(source, output, 4 * 1024 * 1024)
        print(f'Assembled {target.name}', flush=True)

if __name__ == '__main__':
    main()
