"""下载固定版本 C-Eval，生成全组共用的题目与示例。"""
import hashlib
import io
import json
from pathlib import Path
import random
import urllib.request

ROOT = Path(__file__).resolve().parent


def write_jsonl(path, rows):
    path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8', newline='\n')


def normalize(row, subject, split):
    answer = str(row['answer']).strip().upper()
    if answer not in 'ABCD' or len(answer) != 1:
        raise ValueError(f'Invalid answer: {subject}/{row["id"]}')
    return {'id': f'{subject}/{split}/{row["id"]}', 'subject': subject,
            'question': row['question'], 'options': {k: row[k] for k in 'ABCD'}, 'answer': answer}


def main():
    import pyarrow.parquet as pq
    config = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))
    data = ROOT / 'data'
    raw = data / 'raw'
    raw.mkdir(parents=True, exist_ok=True)
    rng = random.Random(config['seed'])
    evaluation, examples, spare, sources = [], [], [], []
    for subject in config['subjects']:
        splits = {}
        for split in ('val', 'dev'):
            name = f'{subject}/{split}-00000-of-00001.parquet'
            url = f'https://huggingface.co/datasets/ceval/ceval-exam/resolve/{config["dataset_revision"]}/{name}'
            path = raw / subject / f'{split}.parquet'
            path.parent.mkdir(exist_ok=True)
            if not path.exists():
                with urllib.request.urlopen(url, timeout=90) as response:
                    content = response.read()
                # Validate before saving so an interrupted download cannot become a cached file.
                pq.read_table(io.BytesIO(content))
                path.write_bytes(content)
            rows = pq.read_table(path).to_pylist()
            splits[split] = sorted([normalize(r, subject, split) for r in rows], key=lambda r: r['id'])
            sources.append({'url': url, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
        selected = rng.sample(splits['val'], config['questions_per_subject'])
        evaluation.extend(selected)
        selected_ids = {r['id'] for r in selected}
        spare.extend(r for r in splits['val'] if r['id'] not in selected_ids)
        examples.extend(splits['dev'][:3])
        print(subject, len(selected), flush=True)
    write_jsonl(data / 'eval.jsonl', evaluation)
    write_jsonl(data / 'examples.jsonl', examples)
    write_jsonl(data / 'smoke.jsonl', spare[:5])
    files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
             for p in (data / 'eval.jsonl', data / 'examples.jsonl', data / 'smoke.jsonl')}
    manifest = {'dataset': 'ceval/ceval-exam', 'revision': config['dataset_revision'],
                'license': 'CC-BY-NC-SA-4.0', 'seed': config['seed'],
                'subjects': config['subjects'], 'questions_per_subject': config['questions_per_subject'],
                'files': files, 'sources': sources}
    (data / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8', newline='\n')
    print(f'Ready: {len(evaluation)} evaluation questions, {len(examples)} examples, 5 smoke questions.')


if __name__ == '__main__':
    main()
