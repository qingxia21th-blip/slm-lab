"""Single-model, serialized Transformers API for the C-Eval group project."""
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import logging
import os
from pathlib import Path
import secrets
import time
from typing import Literal
import uuid

os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, model_validator

ROOT = Path(__file__).resolve().parent
MODEL_ID = 'Qwen2.5-1.5B-Instruct'
CONFIG = json.loads((ROOT / 'server_config.json').read_text(encoding='utf-8'))
LOG = logging.getLogger('qwen-api')
security = HTTPBearer(auto_error=False)
COMPATIBILITY = Path(__file__).resolve().parent.parent / 'resume_compatibility.json'


class Message(BaseModel):
    model_config = ConfigDict(extra='forbid')
    role: Literal['system', 'user', 'assistant']
    content: str = Field(min_length=1, max_length=24000)


class GenerationConfig(BaseModel):
    model_config = ConfigDict(extra='forbid')
    max_new_tokens: int = Field(default=256, ge=1, le=CONFIG['max_new_tokens'])
    do_sample: bool = False
    temperature: float = Field(default=0.7, gt=0, le=2)
    top_p: float = Field(default=0.9, gt=0, le=1)
    top_k: int = Field(default=50, ge=0, le=200)
    repetition_penalty: float = Field(default=1.0, ge=0.5, le=2)


class GenerateRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    run_id: str = Field(default='interactive', min_length=1, max_length=100)
    sample_id: str = Field(default='manual', min_length=1, max_length=100)
    call_id: str = Field(default_factory=lambda: uuid.uuid4().hex, max_length=100)
    messages: list[Message] = Field(min_length=1, max_length=32)
    generation_config: GenerationConfig = Field(default_factory=GenerationConfig)
    seed: int = Field(default=42, ge=0, le=4294967295)

    @model_validator(mode='after')
    def validate_messages(self):
        if sum(len(m.content) for m in self.messages) > 64000:
            raise ValueError('Total message length must be <= 64000 characters.')
        if self.messages[-1].role != 'user':
            raise ValueError('The last message must have role=user.')
        return self


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    model: str = MODEL_ID
    messages: list[Message] = Field(min_length=1, max_length=32)
    temperature: float = Field(default=0, ge=0, le=2)
    top_p: float = Field(default=1, gt=0, le=1)
    max_tokens: int = Field(default=256, ge=1, le=CONFIG['max_new_tokens'])
    seed: int = Field(default=42, ge=0, le=4294967295)
    stream: Literal[False] = False
    n: Literal[1] = 1


class Engine:
    def load(self):
        import torch
        import transformers
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch = torch
        torch.set_num_threads(CONFIG['cpu_threads'])
        torch.set_num_interop_threads(1)
        self.device = CONFIG['device']
        if self.device.startswith('cuda') and not torch.cuda.is_available():
            raise RuntimeError('Configured GPU is unavailable. Inspect the ROCm setup; no silent CPU fallback.')
        dtype = getattr(torch, CONFIG['dtype'])
        model_path = ROOT / CONFIG['model_dir']
        self.tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True, trust_remote_code=False)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_path, local_files_only=True, trust_remote_code=False,
            dtype=dtype, attn_implementation='eager').to(self.device).eval()
        manifest = json.loads((ROOT / 'model_manifest.json').read_text(encoding='utf-8'))
        self.info = {
            'model': MODEL_ID, 'repo_id': manifest['repo_id'], 'revision': manifest['revision'],
            'device': self.device, 'device_name': torch.cuda.get_device_name(0) if self.device.startswith('cuda') else 'CPU',
            'dtype': CONFIG['dtype'], 'torch_version': torch.__version__, 'hip_version': torch.version.hip,
            'transformers_version': transformers.__version__, 'cpu_threads': torch.get_num_threads(),
            'attention_implementation': 'eager',
            'chat_template_sha256': hashlib.sha256(self.tokenizer.chat_template.encode()).hexdigest(),
            'code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'max_context_tokens': CONFIG['max_context_tokens'], 'max_new_tokens': CONFIG['max_new_tokens'],
            'serialization': 'one inference at a time', 'warmup_excluded_from_request_timing': True,
        }
        # A GPU may be available while a precision/backend combination produces NaNs.
        probe = self.tokenizer('1+1=', return_tensors='pt').to(self.device)
        with torch.inference_mode():
            probe_logits = self.model(**probe).logits
        if not torch.isfinite(probe_logits).all().item():
            raise RuntimeError('Non-finite warmup logits. Check dtype and GPU runtime before serving.')
        del probe, probe_logits
        self.info['finite_logits_check_passed'] = True
        # Warmup and model loading are excluded from experiment timings.
        self.generate(GenerateRequest(messages=[Message(role='user', content='请回答：1+1等于几？')],
                                      generation_config=GenerationConfig(max_new_tokens=8)))
        (ROOT / 'runtime_info.json').write_text(json.dumps(self.info, ensure_ascii=False, indent=2), encoding='utf-8')
        LOG.info('Ready: %s on %s (%s)', MODEL_ID, self.info['device_name'], CONFIG['dtype'])

    def synchronize(self):
        if self.device.startswith('cuda'):
            self.torch.cuda.synchronize()

    def generate(self, request: GenerateRequest):
        torch = self.torch
        from transformers import set_seed
        self.synchronize()
        started = time.perf_counter()
        messages = [m.model_dump() for m in request.messages]
        prompt = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.tokenizer(prompt, add_special_tokens=False, return_tensors='pt').to(self.device)
        input_tokens = inputs['input_ids'].shape[-1]
        cfg = request.generation_config
        if input_tokens + cfg.max_new_tokens > CONFIG['max_context_tokens']:
            raise ValueError(f'Input ({input_tokens}) + requested output ({cfg.max_new_tokens}) exceeds context limit {CONFIG["max_context_tokens"]}; input was not truncated.')
        set_seed(request.seed)
        eos_ids = self.model.generation_config.eos_token_id
        kwargs = dict(max_new_tokens=cfg.max_new_tokens, do_sample=cfg.do_sample,
                      repetition_penalty=cfg.repetition_penalty, use_cache=True,
                      num_beams=1, num_return_sequences=1,
                      pad_token_id=self.tokenizer.pad_token_id or self.tokenizer.eos_token_id,
                      eos_token_id=eos_ids)
        if cfg.do_sample:
            kwargs.update(temperature=cfg.temperature, top_p=cfg.top_p, top_k=cfg.top_k)
        else:
            # Override checkpoint sampling defaults, not just do_sample.
            kwargs.update(temperature=1.0, top_p=1.0, top_k=50)
        self.synchronize()
        inference_start = time.perf_counter()
        with torch.inference_mode():
            outputs = self.model.generate(**inputs, **kwargs)
        self.synchronize()
        inference_seconds = time.perf_counter() - inference_start
        generated = outputs[0, input_tokens:]
        raw_text = self.tokenizer.decode(generated, skip_special_tokens=True)
        output_tokens = int(generated.shape[-1])
        eos_set = set(eos_ids if isinstance(eos_ids, list) else [eos_ids])
        ended_with_eos = output_tokens > 0 and int(generated[-1]) in eos_set
        truncated = output_tokens >= cfg.max_new_tokens and not ended_with_eos
        effective = cfg.model_dump()
        if not cfg.do_sample:
            effective.update(temperature=None, top_p=None, top_k=None)
        effective.update(seed=request.seed, num_beams=1, use_cache=True)
        result = {
            'run_id': request.run_id, 'sample_id': request.sample_id, 'call_id': request.call_id,
            'status': 'ok', 'raw_text': raw_text, 'input_tokens': input_tokens,
            'output_tokens': output_tokens, 'output_characters': len(raw_text), 'model_calls': 1,
            'inference_seconds': round(inference_seconds, 6),
            'server_duration_seconds': round(time.perf_counter() - started, 6),
            'truncated': truncated, 'finish_reason': 'length' if truncated else 'stop',
            'seed': request.seed, 'generation_config': effective,
            'model_version': self.info if hasattr(self, 'info') else {},
        }
        return result, prompt


def append_log(record):
    log_dir = ROOT / 'logs'
    log_dir.mkdir(exist_ok=True)
    date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    with (log_dir / f'requests-{date}.jsonl').open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(record, ensure_ascii=False) + '\n')


def generation_key(request):
    return request['run_id'], request['sample_id'], request['call_id']


def load_completed():
    completed = {}
    for path in sorted((ROOT / 'logs').glob('requests-*.jsonl')):
        with path.open(encoding='utf-8') as stream:
            for line in stream:
                try:
                    record = json.loads(line)
                    if record.get('response', {}).get('status') == 'ok':
                        completed.setdefault(generation_key(record['request']), record)
                except (json.JSONDecodeError, KeyError):
                    LOG.warning('Skipping incomplete request record in %s', path.name)
    return completed


def replay_result(request):
    cached = app.state.completed.get(generation_key(request))
    if cached is None:
        return None
    if cached['request'] != request:
        raise HTTPException(409, 'Call ID already used with different inputs. Use the original inputs or a new run ID.')
    result = cached['response']
    current = app.state.engine.info
    saved = result.get('model_version', {})
    if saved != current:
        old_code = saved.get('code_sha256')
        updated = dict(saved, code_sha256=current.get('code_sha256'))
        if not (updated == current and current.get('code_sha256') == app.state.server_compatibility.get('current')
                and old_code in app.state.server_compatibility.get('previous', [])):
            raise HTTPException(409, 'Call was completed by a different model version. Use a new run ID.')
    return dict(result, replayed=True)


@asynccontextmanager
async def lifespan(app):
    key_path = ROOT / '.api_key'
    app.state.api_key = key_path.read_text(encoding='utf-8').strip()
    if len(app.state.api_key) < 24:
        raise RuntimeError('API key must contain at least 24 characters.')
    app.state.engine = Engine()
    app.state.lock = asyncio.Lock()
    app.state.pending = 0
    app.state.completed = await asyncio.to_thread(load_completed)
    app.state.server_compatibility = json.loads(COMPATIBILITY.read_text(encoding='utf-8'))['server_code_sha256']
    await asyncio.to_thread(app.state.engine.load)
    yield


app = FastAPI(title='C-Eval Qwen2.5-1.5B Group API', version='1.0.0', lifespan=lifespan)


def authorize(credentials: HTTPAuthorizationCredentials | None = Depends(security)):
    if credentials is None or not secrets.compare_digest(credentials.credentials, app.state.api_key):
        raise HTTPException(status_code=401, detail='A valid Bearer API key is required.', headers={'WWW-Authenticate': 'Bearer'})


async def execute(request: GenerateRequest, *, replay=False):
    payload = request.model_dump()
    if replay:
        cached = replay_result(payload)
        if cached is not None:
            return cached
    if app.state.pending >= CONFIG['max_pending_requests']:
        raise HTTPException(429, 'Queue is full. Retry later without changing experiment parameters.')
    app.state.pending += 1
    queued_at = time.perf_counter()
    acquired = False
    record = {'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'request': payload}
    try:
        try:
            await asyncio.wait_for(app.state.lock.acquire(), timeout=CONFIG['queue_timeout_seconds'])
        except TimeoutError:
            raise HTTPException(503, 'Queue timeout; inference did not run.')
        acquired = True
        if replay:
            cached = replay_result(payload)
            if cached is not None:
                return cached
        queue_wait = time.perf_counter() - queued_at
        task = asyncio.create_task(asyncio.to_thread(app.state.engine.generate, request))
        try:
            result, prompt = await asyncio.shield(task)
        except asyncio.CancelledError:
            # Cancellation must not release the GPU lock while its thread is still generating.
            result, prompt = await task
            result['client_cancelled'] = True
            result['queue_wait_seconds'] = round(queue_wait, 6)
            result['total_server_seconds'] = round(time.perf_counter() - queued_at, 6)
            record.update(prompt=prompt, response=result)
            append_log(record)
            app.state.completed.setdefault(generation_key(payload), record)
            raise
        result['queue_wait_seconds'] = round(queue_wait, 6)
        result['total_server_seconds'] = round(time.perf_counter() - queued_at, 6)
        record.update(prompt=prompt, response=result)
        append_log(record)
        app.state.completed.setdefault(generation_key(payload), record)
        return result
    except ValueError as exc:
        record['error'] = {'status': 422, 'message': str(exc)}
        append_log(record)
        raise HTTPException(422, str(exc))
    except HTTPException as exc:
        record['error'] = {'status': exc.status_code, 'message': exc.detail}
        append_log(record)
        raise
    except Exception as exc:
        LOG.exception('Inference failed for call_id=%s', request.call_id)
        record['error'] = {'status': 500, 'type': type(exc).__name__, 'message': str(exc)}
        append_log(record)
        if app.state.engine.device.startswith('cuda'):
            app.state.engine.torch.cuda.empty_cache()
        raise HTTPException(500, 'Inference failed; inspect server logs. Do not drop the question.')
    finally:
        if acquired:
            app.state.lock.release()
        app.state.pending -= 1


@app.get('/health')
def health():
    return {'status': 'ready', 'model': MODEL_ID, 'pending_requests': app.state.pending}


@app.get('/info', dependencies=[Depends(authorize)])
def info():
    return app.state.engine.info


@app.get('/v1/models', dependencies=[Depends(authorize)])
def models():
    return {'object': 'list', 'data': [{'id': MODEL_ID, 'object': 'model', 'created': 0, 'owned_by': 'local-group'}]}


@app.post('/generate', dependencies=[Depends(authorize)])
async def generate(request: GenerateRequest):
    return await execute(request)


@app.post('/generate/reliable', dependencies=[Depends(authorize)])
async def generate_reliable(request: GenerateRequest):
    return await execute(request, replay=True)


@app.post('/v1/chat/completions', dependencies=[Depends(authorize)])
async def chat(request: ChatRequest):
    if request.model not in (MODEL_ID, 'Qwen/' + MODEL_ID):
        raise HTTPException(404, 'Only Qwen2.5-1.5B-Instruct is deployed.')
    try:
        internal = GenerateRequest(messages=request.messages, seed=request.seed,
            generation_config=GenerationConfig(max_new_tokens=request.max_tokens,
                do_sample=request.temperature > 0, temperature=request.temperature or 1.0,
                top_p=request.top_p, top_k=0))
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    result = await execute(internal)
    return {
        'id': 'chatcmpl-' + result['call_id'], 'object': 'chat.completion',
        'created': int(time.time()), 'model': MODEL_ID,
        'choices': [{'index': 0, 'message': {'role': 'assistant', 'content': result['raw_text']},
                     'finish_reason': result['finish_reason']}],
        'usage': {'prompt_tokens': result['input_tokens'], 'completion_tokens': result['output_tokens'],
                  'total_tokens': result['input_tokens'] + result['output_tokens']},
        'experiment_metadata': result,
    }


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host=CONFIG['host'], port=CONFIG['port'], workers=1, access_log=True)
