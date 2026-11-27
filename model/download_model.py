"""Download and verify the model files pinned in model_manifest.json."""
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEST = ROOT / 'Qwen2.5-1.5B-Instruct'

def download_large(url, target, size, chunks):
    """Bounded range requests avoid long stalls on a single multi-GB response."""
    chunks.mkdir(parents=True, exist_ok=True)
    step = 16 * 1024 * 1024
    ranges = [(i, start, min(start + step, size) - 1) for i, start in enumerate(range(0, size, step))]
    def fetch(item):
        i, start, end = item
        path = chunks / f'{i:04d}.bin'
        if path.exists() and path.stat().st_size == end - start + 1:
            return i
        subprocess.run(['curl.exe', '--fail', '--location', '--silent', '--show-error',
                        '--retry', '4', '--retry-delay', '2', '--connect-timeout', '20', '--max-time', '180',
                        '--range', f'{start}-{end}', url + f'?download=true&chunk={i}',
                        '--output', str(path)], check=True)
        if path.stat().st_size != end - start + 1:
            raise RuntimeError(f'Invalid range response for chunk {i}')
        return i
    with ThreadPoolExecutor(max_workers=8) as pool:
        for completed, future in enumerate(as_completed([pool.submit(fetch, item) for item in ranges]), 1):
            future.result()
            if completed % 8 == 0 or completed == len(ranges):
                print(f'Weight chunks verified: {completed}/{len(ranges)}', flush=True)
    with target.open('wb') as output:
        for i, _, _ in ranges:
            with (chunks / f'{i:04d}.bin').open('rb') as source:
                shutil.copyfileobj(source, output, 4 * 1024 * 1024)

def verify_file(path, entry):
    if path.stat().st_size != entry['size']:
        raise RuntimeError(f'Size mismatch: {path.name}')
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest != entry['sha256']:
        raise RuntimeError(f'SHA-256 mismatch: {path.name}')


def main():
    manifest = json.loads((ROOT / 'model_manifest.json').read_text(encoding='utf-8'))
    revision = manifest['revision']
    base_url = f'https://huggingface.co/{manifest["repo_id"]}/resolve/{revision}'
    DEST.mkdir(parents=True, exist_ok=True)
    for entry in manifest['files']:
        name = entry['name']
        target = DEST / name
        partial = target.with_name(target.name + '.part')
        if not target.exists():
            print(f'Downloading {name} ({entry["size"]} bytes)', flush=True)
            url = f'{base_url}/{name}'
            if entry['size'] > 100 * 1024 * 1024:
                chunks = ROOT / '.runtime' / 'model_chunks' / revision / name
                download_large(url, partial, entry['size'], chunks)
            else:
                subprocess.run(['curl.exe', '--fail', '--location', '--silent', '--show-error',
                            '--retry', '5', '--retry-delay', '3', '--connect-timeout', '30',
                            '--continue-at', '-', url,
                            '--output', str(partial)], check=True)
            verify_file(partial, entry)
            partial.replace(target)
        else:
            verify_file(target, entry)
        print(f'Verified {name}', flush=True)
    print(f'Complete. Pinned revision: {revision}', flush=True)

if __name__ == '__main__':
    main()
