import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from urllib.error import URLError

import client
from evaluate import metrics, parse_answer, read_jsonl
from methods import baseline, fewshot, prompt, selfcheck, vote
import run


class ExperimentTests(unittest.TestCase):
    def test_client_reports_shorter_timeouts(self):
        cases = [
            ('/info', None, 15, URLError(TimeoutError())),
            ('/generate', {'messages': []}, 60, TimeoutError()),
        ]
        with patch.dict(os.environ, {'CEVAL_API_KEY': 'test-key', 'CEVAL_API_URL': 'http://127.0.0.1:8000'}):
            for path, body, seconds, error in cases:
                with self.subTest(path=path), patch('client.urllib.request.urlopen', side_effect=error) as send:
                    with self.assertRaisesRegex(TimeoutError, str(seconds)):
                        client.request(path, body)
                    self.assertEqual(send.call_args.kwargs['timeout'], seconds)
                    send.assert_called_once()

    def test_old_checkpoint_accepts_only_the_reviewed_update(self):
        root = run.ROOT
        allowed = json.loads((root / 'resume_compatibility.json').read_text(encoding='utf-8'))
        sources = allowed['source_sha256']
        current = {name: run.sha(root / name) for name in (*sources, 'methods/vote.py')}
        saved = dict(current, **{
            'client.py': '00885b662018e8265f9366b5956a8351febdb255807c337ef7f71be0e073eb77',
            'run.py': '6b0cb0438f267b8a8d28d438fb548487f1c00dbf50e915aab1010d643083ae9e',
            'evaluate.py': '19e634af7a36f28baa76b249760e2dce1e4dfec7cfd81cb00fb01d5ff85de7cd',
        })
        self.assertTrue(run.resume_sources_match(saved, current, sources))
        self.assertFalse(run.resume_sources_match(dict(saved, **{'methods/vote.py': 'changed'}), current, sources))
        self.assertFalse(run.resume_sources_match(saved, dict(current, **{'client.py': 'unreviewed'}), sources))
        server = allowed['server_code_sha256']
        previous_model = {'model': 'Qwen', 'code_sha256': server['previous'][0]}
        current_model = dict(previous_model, code_sha256=run.sha(root / 'model/server.py'))
        self.assertTrue(run.model_versions_match(previous_model, current_model, server))
        self.assertFalse(run.model_versions_match(previous_model, dict(current_model, model='different'), server))

    def test_lost_response_retries_the_same_request_and_marks_missing_time(self):
        from io import BytesIO
        with (patch.dict(os.environ, {'CEVAL_API_KEY': 'test-key', 'CEVAL_API_URL': 'http://127.0.0.1:8000'}),
              patch('client.urllib.request.urlopen', side_effect=[TimeoutError(), BytesIO(b'{"replayed":true}')]) as send,
              patch('client.time.sleep')):
            record = client.generate([], {'generation': {}}, run_id='vote', sample_id='test', call_id='call-3', seed=44)
        first, second = (call.args[0] for call in send.call_args_list)
        self.assertEqual(first.data, second.data)
        self.assertTrue(second.full_url.endswith('/generate/reliable'))
        self.assertIsNone(record['response']['client_elapsed_seconds'])
        self.assertIn('recovery_elapsed_seconds', record['response'])

    def test_parser_does_not_pick_options_from_reasoning(self):
        for text, expected in [('A', 'A'), ('分析 A 和 B\n答案：C', 'C'), ('答案: D', 'D'),
                               ('A 或 B', None), ('答案：A/B', None), ('选项 A 是错的', None), ('', None)]:
            self.assertEqual(parse_answer(text), expected)

    def test_vote_invalid_and_ties(self):
        self.assertEqual(vote.choose(['B', 'A', 'B']), 'B')
        self.assertEqual(vote.choose(['C', 'B', 'A']), 'C')
        self.assertEqual(vote.choose([None, 'D', None]), 'D')
        self.assertIsNone(vote.choose([None] * 3))

    def test_method_calls_and_no_gold(self):
        question = {'id': 'x', 'subject': 's', 'question': '测试题', 'options': dict(zip('ABCD', '甲乙丙丁'))}
        config = {'seed': 42, 'shots': 1, 'vote_seeds': [42, 43, 44],
                  'examples': [dict(question, id='example', answer='B')]}
        for method, count in [(baseline, 1), (prompt, 1), (fewshot, 1), (selfcheck, 2), (vote, 3)]:
            calls = []
            def call(messages, **kwargs):
                calls.append((messages, kwargs))
                return '答案：A'
            self.assertEqual(method.solve(question, config, call)['answer'], 'A')
            self.assertEqual(len(calls), count)
        self.assertEqual([kwargs['seed'] for _, kwargs in calls], [42, 43, 44])

    def test_metrics_include_invalid_and_all_calls(self):
        response = {'input_tokens': 10, 'output_tokens': 2, 'raw_text': 'A', 'truncated': False,
                    'inference_seconds': 1, 'queue_wait_seconds': 2, 'client_elapsed_seconds': 4}
        rows = [{'subject': 's', 'gold': 'A', 'answer': 'A', 'calls': [{'response': response}] * 2},
                {'subject': 's', 'gold': 'B', 'answer': None, 'calls': [{'response': response}]}]
        result = metrics(rows)
        self.assertEqual(result['accuracy'], 0.5)
        self.assertEqual(result['model_calls'], 3)
        self.assertEqual(result['inference_seconds'], 3)
        self.assertEqual(result['output_tokens'], 6)

    def test_resume_reuses_successful_first_round(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copyfile(run.ROOT / 'resume_compatibility.json', root / 'resume_compatibility.json')
            (root / 'data').mkdir()
            question = {'id': 's/val/1', 'subject': 's', 'question': '题干', 'options': dict(zip('ABCD', '甲乙丙丁')), 'answer': 'B'}
            (root / 'data/eval.jsonl').write_text(json.dumps(question) + '\n', encoding='utf-8')
            (root / 'data/examples.jsonl').write_text('', encoding='utf-8')
            config = {'seed': 42, 'generation': {'max_new_tokens': 256, 'do_sample': False}}
            (root / 'config.json').write_text(json.dumps(config), encoding='utf-8')
            args = SimpleNamespace(method='selfcheck', shots=3, dataset='eval', limit=None,
                                   resume=None, run_id='test', owner='C', stage='experiment')
            calls = []
            def generate(messages, config, **kwargs):
                calls.append(messages)
                if len(calls) == 2:
                    raise RuntimeError('simulated timeout')
                answer = 'A' if len(calls) == 1 else 'B'
                return {'request': dict(kwargs, messages=messages, generation_config=dict(config['generation'], do_sample=False)),
                        'response': {'raw_text': answer, 'model_version': {}, 'truncated': False, 'input_tokens': 10,
                                     'output_tokens': 1, 'inference_seconds': 1, 'queue_wait_seconds': 0, 'client_elapsed_seconds': 1}}
            with patch.object(run, 'ROOT', root), patch.object(run, 'check_data'), patch.object(run.client, 'request', return_value={}), patch.object(run.client, 'generate', side_effect=generate):
                with self.assertRaises(RuntimeError):
                    run.execute(args)
                args.resume = root / 'results/test'
                run.execute(args)
            rows = read_jsonl(root / 'results/test/predictions.jsonl')
            self.assertEqual(len(calls), 3)  # 成功首轮、失败二轮、续跑二轮；首轮未重发。
            self.assertEqual(rows[0]['answer'], 'B')
            self.assertEqual(len(rows[0]['calls']), 2)
            self.assertNotIn('answer', calls[0][0])

    def test_frozen_data(self):
        run.check_data()
        root = Path(__file__).resolve().parents[1]
        evaluation = read_jsonl(root / 'data/eval.jsonl')
        smoke = read_jsonl(root / 'data/smoke.jsonl')
        examples = read_jsonl(root / 'data/examples.jsonl')
        self.assertEqual(len(evaluation), 200)
        self.assertEqual(len({r['id'] for r in evaluation}), 200)
        self.assertEqual(len(examples), 30)
        self.assertTrue({r['id'] for r in evaluation}.isdisjoint(r['id'] for r in smoke + examples))
        for subject in {r['subject'] for r in evaluation}:
            self.assertEqual(sum(r['subject'] == subject for r in evaluation), 20)


if __name__ == '__main__':
    unittest.main()
