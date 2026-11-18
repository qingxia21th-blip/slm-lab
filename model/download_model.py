"""Download the official pinned model snapshot, then verify LFS SHA-256."""
import hashlib
import json
import subprocess
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = 'Qwen/Qwen2.5-1.5B-Instruct'
DEST = ROOT / 'Qwen2.5-1.5B-Instruct'

def download_large(url, target, size):
    """Bounded range requests avoid long stalls on a single multi-GB response."""
    chunks = ROOT / '.runtime' / 'model_chunks'
    chunks.mkdir(exist_ok=True)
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

def main():
    DEST.mkdir(exist_ok=True)
    with urllib.request.urlopen(f'https://huggingface.co/api/models/{REPO}?blobs=true', timeout=60) as response:
        info = json.load(response)
    revision = info['sha']
    (ROOT / 'model_source.json').write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding='utf-8')
    manifest = {'repo_id': REPO, 'revision': revision, 'weight_download_source': 'Qwen official ModelScope mirror, verified against Hugging Face LFS SHA-256', 'files': []}
    for entry in info['siblings']:
        name = entry['rfilename']
        if '/' in name or not (name.endswith(('.json', '.safetensors', '.txt', '.md')) or name == 'LICENSE'):
            continue
        target = DEST / name
        partial = target.with_name(target.name + '.part')
        if not target.exists():
            print(f'Downloading {name} ({entry.get("size", "unknown")} bytes)', flush=True)
            if entry.get('size', 0) > 100 * 1024 * 1024:
                download_large(f'https://modelscope.cn/models/{REPO}/resolve/master/{name}', partial, entry['size'])
            else:
                subprocess.run(['curl.exe', '--fail', '--location', '--silent', '--show-error',
                            '--retry', '5', '--retry-delay', '3', '--connect-timeout', '30',
                            '--continue-at', '-', f'https://huggingface.co/{REPO}/resolve/{revision}/{name}',
                            '--output', str(partial)], check=True)
            partial.replace(target)
        digest = hashlib.file_digest(target.open('rb'), 'sha256').hexdigest()
        expected = entry.get('lfs', {}).get('sha256')
        if expected and digest != expected:
            raise RuntimeError(f'SHA-256 mismatch: {name}')
        if entry.get('size') is not None and target.stat().st_size != entry['size']:
            raise RuntimeError(f'Size mismatch: {name}')
        manifest['files'].append({'name': name, 'size': target.stat().st_size, 'sha256': digest})
        print(f'Verified {name}', flush=True)
    (ROOT / 'model_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(f'Complete. Pinned revision: {revision}', flush=True)

if __name__ == '__main__':
    main()
