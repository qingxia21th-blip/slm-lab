import asyncio
import json
import threading
import time
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest
import server

KEY = 'test-only-key-not-valid-in-production'

@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(server, 'ROOT', tmp_path)
    (tmp_path / '.api_key').write_text(KEY)
    def fake_load(self):
        self.info = {'model': server.MODEL_ID}
        self.device = 'cpu'
    def fake_generate(self, request):
        return {'raw_text': 'A', 'call_id': request.call_id, 'input_tokens': 12,
                'output_tokens': 1, 'finish_reason': 'stop',
                'do_sample': request.generation_config.do_sample, 'seed': request.seed}, 'rendered prompt'
    monkeypatch.setattr(server.Engine, 'load', fake_load)
    monkeypatch.setattr(server.Engine, 'generate', fake_generate)
    with TestClient(server.app) as c:
        yield c

def headers():
    return {'Authorization': 'Bearer ' + KEY}

def payload():
    return {'messages': [{'role': 'user', 'content': 'Which option?'}]}

def test_authentication_and_public_health(client):
    assert client.get('/health').status_code == 200
    assert client.post('/generate', json=payload()).status_code == 401
    assert client.get('/info', headers={'Authorization': 'Bearer wrong'}).status_code == 401

def test_extra_gold_and_invalid_budget_are_rejected(client):
    assert client.post('/generate', headers=headers(), json={**payload(), 'gold': 'A'}).status_code == 422
    assert client.post('/generate', headers=headers(), json={**payload(), 'generation_config': {'max_new_tokens': 100000}}).status_code == 422
    assert client.post('/generate', headers=headers(), json={'messages': [{'role': 'assistant', 'content': 'A'}]}).status_code == 422

def test_generate_records_prompt_and_raw_response(client):
    response = client.post('/generate', headers=headers(), json=payload())
    assert response.status_code == 200
    assert response.json()['raw_text'] == 'A'
    record = json.loads(next((server.ROOT / 'logs').glob('*.jsonl')).read_text().strip())
    assert record['prompt'] == 'rendered prompt'
    assert record['response']['raw_text'] == 'A'
    assert KEY not in json.dumps(record)

def test_openai_mapping_and_unsupported_options(client):
    response = client.post('/v1/chat/completions', headers=headers(), json={**payload(), 'temperature': 0.8, 'seed': 17})
    assert response.status_code == 200
    result = response.json()
    assert result['choices'][0]['message']['content'] == 'A'
    assert result['experiment_metadata']['do_sample'] is True
    assert result['experiment_metadata']['seed'] == 17
    assert client.post('/v1/chat/completions', headers=headers(), json={**payload(), 'model': 'other-model'}).status_code == 404
    assert client.post('/v1/chat/completions', headers=headers(), json={**payload(), 'stream': True}).status_code == 422

def test_cancelled_request_keeps_gpu_serialized(monkeypatch, tmp_path):
    monkeypatch.setattr(server, 'ROOT', tmp_path)
    active = 0
    maximum = 0
    started = threading.Event()
    def fake_generate(request):
        nonlocal active, maximum
        active += 1
        maximum = max(maximum, active)
        started.set()
        time.sleep(0.1)
        active -= 1
        return {'raw_text': 'A'}, 'prompt'
    async def scenario():
        server.app.state.engine = SimpleNamespace(generate=fake_generate, device='cpu')
        server.app.state.lock = asyncio.Lock()
        server.app.state.pending = 0
        request = server.GenerateRequest(**payload())
        first = asyncio.create_task(server.execute(request))
        await asyncio.to_thread(started.wait, 2)
        first.cancel()
        second = asyncio.create_task(server.execute(request))
        await asyncio.gather(first, second, return_exceptions=True)
        assert server.app.state.pending == 0
    asyncio.run(scenario())
    assert maximum == 1
