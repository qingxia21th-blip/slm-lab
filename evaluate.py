"""统一评分：完整保存无效答案，所有成本由逐次调用记录汇总。"""
import argparse
import csv
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def parse_answer(text):
    text = text.strip()
    if re.fullmatch('[ABCD]', text):
        return text
    last = text.splitlines()[-1].strip() if text else ''
    match = re.fullmatch(r'答案\s*[:：]\s*([ABCD])', last)
    return match[1] if match else None


def read_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def measured_seconds(calls, key):
    values = [c[key] for c in calls if c.get(key) is not None]
    return sum(values) if values or not calls else None


def metrics(rows):
    count = len(rows)
    calls = [call['response'] for row in rows for call in row['calls']]
    correct = sum(r['answer'] == r['gold'] for r in rows)
    subjects = {}
    for subject in sorted({r['subject'] for r in rows}):
        group = [r for r in rows if r['subject'] == subject]
        subjects[subject] = {'count': len(group), 'accuracy': sum(r['answer'] == r['gold'] for r in group) / len(group)}
    return {'count': count, 'correct': correct, 'accuracy': correct / count if count else None,
            'format_valid_rate': sum(r['answer'] is not None for r in rows) / count if count else None,
            'truncated_question_rate': sum(any(c['response']['truncated'] for c in r['calls']) for r in rows) / count if count else None,
            'model_calls': len(calls), 'input_tokens': sum(c['input_tokens'] for c in calls),
            'output_tokens': sum(c['output_tokens'] for c in calls),
            'output_characters': sum(c.get('output_characters', len(c['raw_text'])) for c in calls),
            'inference_seconds': sum(c['inference_seconds'] for c in calls),
            'queue_seconds': measured_seconds(calls, 'queue_wait_seconds'),
            'client_seconds': measured_seconds(calls, 'client_elapsed_seconds'),
            'client_timing_missing_calls': sum(c.get('client_elapsed_seconds') is None for c in calls),
            'recovered_calls': sum(bool(c.get('replayed')) for c in calls),
            'recovery_seconds': sum(c.get('recovery_elapsed_seconds', 0) for c in calls),
            'per_subject': subjects}


def summarize(directory):
    meta = json.loads((directory / 'run.json').read_text(encoding='utf-8'))
    rows = read_jsonl(directory / 'predictions.jsonl')
    result = dict(metrics(rows), run_id=directory.name, method=meta['method'], shots=meta['shots'],
                  owner=meta['owner'], stage=meta['stage'],
                  dataset=meta['dataset'], expected_count=len(meta['sample_ids']),
                  complete=[r['id'] for r in rows] == meta['sample_ids'])
    if rows and meta['method'] == 'selfcheck':
        result['wrong_to_correct'] = sum(r['details']['initial_answer'] != r['gold'] and r['answer'] == r['gold'] for r in rows)
        result['correct_to_wrong'] = sum(r['details']['initial_answer'] == r['gold'] and r['answer'] != r['gold'] for r in rows)
        first = [dict(r, answer=r['details']['initial_answer'], calls=r['calls'][:1]) for r in rows]
        result['initial_baseline'] = metrics(first)
    if rows and meta['method'] == 'vote':
        first = [dict(r, answer=r['details']['single_answer'], calls=r['calls'][:1]) for r in rows]
        result['single_sample_control'] = metrics(first)
    # 成功但尚未完成整题的调用也保留在账本中，避免遗漏中断时的实际成本。
    journal = read_jsonl(directory / 'calls.jsonl')
    responses = [c['response'] for c in journal]
    result['successful_calls_including_partial_questions'] = len(journal)
    result['successful_call_cost_including_partial_questions'] = {
        key: sum(c[key] for c in responses) for key in ('input_tokens', 'output_tokens', 'inference_seconds')}
    result['successful_call_cost_including_partial_questions'].update({
        key: measured_seconds(responses, key) for key in ('queue_wait_seconds', 'client_elapsed_seconds')})
    result['request_error_count'] = len(read_jsonl(directory / 'errors.jsonl'))
    result['cost_requires_server_log_review'] = result['request_error_count'] > 0
    result['mean_inference_seconds_per_question'] = result['inference_seconds'] / len(rows) if rows else None
    (directory / 'summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    errors = [r for r in rows if r['answer'] != r['gold']]
    (directory / 'error_cases.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in errors), encoding='utf-8')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results', type=Path, default=ROOT / 'results')
    args = parser.parse_args()
    summaries = [summarize(p.parent) for p in sorted(args.results.glob('*/run.json'))]
    fields = ['run_id', 'owner', 'stage', 'method', 'shots', 'dataset', 'complete', 'count', 'accuracy', 'format_valid_rate',
              'truncated_question_rate', 'model_calls', 'input_tokens', 'output_tokens',
              'inference_seconds', 'queue_seconds', 'client_seconds', 'client_timing_missing_calls',
              'recovered_calls', 'recovery_seconds']
    args.results.mkdir(exist_ok=True, parents=True)
    with (args.results / 'comparison.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        for result in summaries:
            writer.writerow(result)
            if 'single_sample_control' in result:
                writer.writerow(dict(result, **result['single_sample_control'], method='single_sample'))
    print(f'Summarized {len(summaries)} runs: {args.results / "comparison.csv"}')


if __name__ == '__main__':
    main()
