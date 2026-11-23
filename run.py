"""共用实验入口：方法只负责作答，runner 负责记录、续跑和评分。"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import client
from evaluate import read_jsonl, summarize

ROOT = Path(__file__).resolve().parent
METHODS = ('baseline', 'prompt', 'fewshot', 'selfcheck', 'vote')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_json(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(path)


def append_jsonl(path, value):
    with path.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(value, ensure_ascii=False) + '\n')
        stream.flush()
        os.fsync(stream.fileno())


def git_state():
    def git(*args):
        result = subprocess.run(['git', *args], cwd=ROOT, text=True, capture_output=True, encoding='utf-8')
        return result.stdout.strip() if result.returncode == 0 else None
    return {'commit': git('rev-parse', 'HEAD'), 'dirty': bool(git('status', '--porcelain'))}


def check_data():
    manifest = json.loads((ROOT / 'data/manifest.json').read_text(encoding='utf-8'))
    for name, expected in manifest['files'].items():
        if sha(ROOT / 'data' / name) != expected:
            raise ValueError(f'数据校验失败：{name}')


def resume_sources_match(saved, current, allowed):
    if saved == current:
        return True
    if not isinstance(saved, dict) or saved.keys() != current.keys():
        return False
    return all(saved[path] == digest or compatible_hash(saved[path], digest, allowed.get(path, {}))
               for path, digest in current.items())


def compatible_hash(saved, current, allowed):
    return current == allowed.get('current') and saved in allowed.get('previous', [])


def model_versions_match(saved, current, allowed):
    if saved == current:
        return True
    return (isinstance(saved, dict)
            and compatible_hash(saved.get('code_sha256'), current.get('code_sha256'), allowed)
            and dict(saved, code_sha256=current.get('code_sha256')) == current)


def execute(args):
    check_data()
    config = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))
    config['shots'] = args.shots if args.method == 'fewshot' else 0
    config['examples'] = read_jsonl(ROOT / 'data/examples.jsonl')
    questions = read_jsonl(ROOT / 'data' / f'{args.dataset}.jsonl')
    if args.limit:
        questions = questions[:args.limit]
    model_info = client.request('/info')
    compatibility = json.loads((ROOT / 'resume_compatibility.json').read_text(encoding='utf-8'))
    server_compatibility = compatibility['server_code_sha256']
    sources = sorted(ROOT.glob('*.py')) + sorted((ROOT / 'methods').glob('*.py'))
    signature = {'method': args.method, 'shots': config['shots'], 'dataset': args.dataset,
                 'sample_ids': [q['id'] for q in questions], 'config': config,
                 'data_sha256': sha(ROOT / 'data' / f'{args.dataset}.jsonl'),
                 'source_sha256': {str(p.relative_to(ROOT)): sha(p) for p in sources}, 'model': model_info}
    if args.resume:
        directory = args.resume.resolve()
        if directory.parent != (ROOT / 'results').resolve():
            raise ValueError('--resume 必须指向本项目 results 下的运行目录。')
        meta = json.loads((directory / 'run.json').read_text(encoding='utf-8'))
        if (any(meta.get(k) != v for k, v in signature.items() if k not in ('source_sha256', 'model'))
                or not resume_sources_match(meta.get('source_sha256'), signature['source_sha256'], compatibility['source_sha256'])
                or not model_versions_match(meta.get('model'), model_info, server_compatibility)):
            raise ValueError('配置、数据、代码或模型发生变化，不能续跑；请新建运行。')
    else:
        run_id = args.run_id or datetime.now().strftime('%Y%m%d-%H%M%S-%f') + '-' + args.method
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', run_id):
            raise ValueError('run-id 只允许 1—80 个英文字母、数字、下划线和连字符。')
        directory = ROOT / 'results' / run_id
        directory.mkdir(parents=True, exist_ok=False)
        meta = dict(signature, created_at=datetime.now(timezone.utc).isoformat(),
                    git=git_state(), python=sys.version, owner=args.owner, stage=args.stage)
        save_json(directory / 'run.json', meta)
    run_id = directory.name
    completed = read_jsonl(directory / 'predictions.jsonl')
    if [r['id'] for r in completed] != signature['sample_ids'][:len(completed)]:
        raise ValueError('已有结果顺序或题号不匹配。')
    journal = read_jsonl(directory / 'calls.jsonl')
    solve = importlib.import_module(f'methods.{args.method}').solve
    print(f'Run: {run_id}; {len(completed)}/{len(questions)} completed', flush=True)
    for question in questions[len(completed):]:
        calls = []

        def call(messages, *, seed, do_sample=False):
            call_id = f'call-{len(calls) + 1}'
            existing = [c for c in journal if c['request']['sample_id'] == question['id'] and c['request']['call_id'] == call_id]
            if existing:
                record = existing[0]
                expected = dict(config['generation'], do_sample=do_sample)
                if record['request']['messages'] != messages or record['request']['seed'] != seed or record['request']['generation_config'] != expected:
                    raise ValueError('续跑调用内容不一致。')
            else:
                record = client.generate(messages, config, run_id=run_id, sample_id=question['id'],
                                         call_id=call_id, seed=seed, do_sample=do_sample)
                if not model_versions_match(record['response']['model_version'], model_info, server_compatibility):
                    raise ValueError('运行中模型服务版本改变。')
                append_jsonl(directory / 'calls.jsonl', record)
                journal.append(record)
            calls.append(record)
            return record['response']['raw_text']

        # 不将 gold 交给方法，避免自检或投票意外利用参考答案。
        public_question = {k: question[k] for k in ('id', 'subject', 'question', 'options')}
        try:
            output = solve(public_question, config, call)
        except Exception as exc:
            append_jsonl(directory / 'errors.jsonl', {'sample_id': question['id'], 'error': str(exc),
                'time': datetime.now(timezone.utc).isoformat(), 'note': '需核对服务端日志，网络失败不代表模型未执行。'})
            summarize(directory)
            raise
        row = dict(output, id=question['id'], subject=question['subject'], gold=question['answer'],
                   correct=output['answer'] == question['answer'], calls=calls)
        append_jsonl(directory / 'predictions.jsonl', row)
        print(f'{question["id"]}: {output["answer"] or "INVALID"}', flush=True)
    result = summarize(directory)
    print(f'Complete={result["complete"]}; accuracy={result["accuracy"]:.3f}; {directory}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--method', choices=METHODS, required=True)
    parser.add_argument('--shots', type=int, choices=(0, 1, 3), default=3)
    parser.add_argument('--dataset', choices=('eval', 'smoke'), default='eval')
    parser.add_argument('--limit', type=int)
    parser.add_argument('--run-id')
    parser.add_argument('--resume', type=Path)
    parser.add_argument('--owner', default='unassigned')
    parser.add_argument('--stage', choices=('experiment', 'final'), default='experiment')
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error('--limit 必须大于 0')
    execute(args)


if __name__ == '__main__':
    main()
