"""Server-selected AI transport. No credentials or endpoints come from visitors."""
import codecs, ipaddress, json, os, urllib.request, urllib.error
from dataclasses import dataclass
from urllib.parse import urlsplit


def _is_private_host(hostname: str) -> bool:
    """Return True for loopback and RFC 1918 / ULA addresses (safe for HTTP bearer auth)."""
    if hostname in ('localhost', '::1'):
        return True
    try:
        return ipaddress.ip_address(hostname).is_private
    except ValueError:
        return False

LABELS = {'openai': 'OpenAI', 'openai-compatible': 'Generic OpenAI-compatible API', 'ollama': 'Ollama (self-hosted)'}

@dataclass(frozen=True)
class Provider:
    kind: str
    model: str
    endpoint: str
    key: str = ''
    json_mode: str = 'json_schema'
    token_field: str = 'max_tokens'
    timeout: int = 110
    context: int = 65536
    stream: bool = True
    max_output: int = 16000

    @property
    def ready(self):
        return bool(self.model and self.endpoint and (self.kind != 'openai' or self.key))

    @property
    def label(self):
        return LABELS[self.kind]


def load_provider(env=None, prefix=''):
    e = os.environ if env is None else env
    g = lambda key, default='': e.get(prefix + key, default)
    kind = g('AI_PROVIDER', 'openai').strip().lower()
    if kind not in LABELS:
        raise ValueError('AI_PROVIDER must be openai, openai-compatible or ollama.')
    timeout = int(g('AI_TIMEOUT_SECONDS', '110'))
    if not 10 <= timeout <= 600:
        raise ValueError('AI_TIMEOUT_SECONDS must be between 10 and 600.')
    # When streaming, AI_TIMEOUT_SECONDS is an inactivity timeout (max silence between chunks),
    # not a total deadline, so a slow local model never times out while it is still producing.
    stream = g('AI_STREAM', '1').strip().lower() not in ('0', 'false', 'no', 'off')
    # Output-token budget for the assessment/review calls. Must be large enough for a reasoning
    # model's hidden thinking PLUS the structured JSON, or the response truncates (finish_reason
    # 'length') and is rejected. Lowering the model's reasoning effort is the cheaper remedy.
    max_output = int(g('AI_MAX_OUTPUT_TOKENS', '16000'))
    if not 2000 <= max_output <= 60000:
        raise ValueError('AI_MAX_OUTPUT_TOKENS must be between 2000 and 60000.')
    if kind == 'openai':
        return Provider(kind, g('OPENAI_MODEL', 'gpt-5-mini').strip(), 'https://api.openai.com/v1/responses', g('OPENAI_API_KEY', '').strip(), timeout=timeout, stream=False, max_output=max_output)
    if kind == 'openai-compatible':
        base = g('COMPATIBLE_BASE_URL', '').strip().rstrip('/')
        model = g('COMPATIBLE_MODEL', '').strip()
        key = g('COMPATIBLE_API_KEY', '').strip()
        mode = g('COMPATIBLE_JSON_MODE', 'json_schema').strip()
        field = g('COMPATIBLE_TOKEN_FIELD', 'max_tokens').strip()
        if mode not in ('json_schema', 'json_object', 'prompt') or field not in ('max_tokens', 'max_completion_tokens'):
            raise ValueError('Invalid compatible JSON mode or token-limit field.')
        suffix = '/chat/completions'
    else:
        base = g('OLLAMA_BASE_URL', 'http://127.0.0.1:11434').strip().rstrip('/')
        model = g('OLLAMA_MODEL', '').strip()
        key = g('OLLAMA_API_KEY', '').strip()
        mode, field, suffix = 'json_schema', 'max_tokens', '/api/chat'
    if base:
        u = urlsplit(base)
        if u.scheme not in ('http', 'https') or not u.hostname or u.username or u.password or u.query or u.fragment or base.endswith(suffix):
            raise ValueError('Use a valid provider base URL without credentials, query, fragment or final API endpoint.')
        if u.scheme == 'http' and key and not _is_private_host(u.hostname):
            raise ValueError('A bearer-authenticated provider on a public host must use HTTPS.')
    context = int(g('OLLAMA_NUM_CTX', '65536')) if kind == 'ollama' else 65536
    if context < 4096 or context > 262144:
        raise ValueError('OLLAMA_NUM_CTX must be between 4096 and 262144.')
    return Provider(kind, model, base + suffix if base else '', key, mode, field, timeout, context, stream, max_output)


def load_reviewer(env=None):
    """An independent review provider from REVIEW_*-prefixed env, or None if unconfigured.

    None means the primary model performs the review (the one-model default). A configured
    reviewer that is not ready raises, so a misconfiguration is caught at startup.
    """
    e = os.environ if env is None else env
    if not e.get('REVIEW_AI_PROVIDER', '').strip():
        return None
    reviewer = load_provider(e, prefix='REVIEW_')
    if not reviewer.ready:
        raise ValueError('REVIEW_AI_PROVIDER is set but the reviewer is incompletely configured (model/endpoint/key).')
    return reviewer


def _extract_json(content):
    """Parse a JSON object from model output that may be wrapped in prose or markdown fences.

    Some OpenAI-compatible gateways (notably multiplexing proxies that harmonize to a
    different backend) silently drop the response_format/json_schema constraint, so the
    model replies with the object wrapped in a ```json fence or preceded by a preamble.
    We first try a strict parse; failing that, we slice from the first '{' to its matching
    close brace (tracking string literals and escapes so braces inside strings don't fool
    the scan) and parse that. Raises ValueError if no valid object can be recovered.
    """
    text = content.strip()
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        pass
    start = text.find('{')
    if start == -1:
        raise ValueError('AI returned an invalid structured response. No result was accepted.')
    depth = 0
    in_string = False
    escaped = False
    for i in range(start, len(text)):
        c = text[i]
        if in_string:
            if escaped:
                escaped = False
            elif c == '\\':
                escaped = True
            elif c == '"':
                in_string = False
            continue
        if c == '"':
            in_string = True
        elif c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except (ValueError, TypeError):
                    break
    raise ValueError('AI returned an invalid structured response. No result was accepted.')


class SchemaError(ValueError):
    """Structured-output validation failure.

    The message names the offending JSON path and the KIND of mismatch (missing/unexpected keys,
    wrong type, disallowed enum). It is STRUCTURAL metadata only — never model-generated values
    or case content — so it is safe to log for the operator to debug. Callers surface the generic
    USER_MESSAGE to end users instead of this detail.
    """
    USER_MESSAGE = 'AI response failed schema validation. No result was accepted.'


def validate_schema(value, schema, path='$'):
    """Strictly validate the application's schema subset on every transport, returning a cleaned copy.

    Fail closed if a new schema keyword/type is introduced without support. A MISSING required key,
    a wrong type, or a disallowed enum raises SchemaError whose message pinpoints the JSON path and
    the kind of violation (structural only). UNKNOWN keys on an `additionalProperties: false` object
    are DROPPED, not fatal: gateways that harmonize to another backend strip the json_schema
    constraint, so the model freely adds extra fields (e.g. `response_to_objection`) — that noise is
    discarded while the guaranteed structure is kept and re-checked downstream.
    """
    if set(schema) - {'type', 'properties', 'required', 'additionalProperties', 'items', 'enum'}:
        raise ValueError('Unsupported local schema keyword.')
    t = schema.get('type')
    expected = {'string': str, 'object': dict, 'array': list}.get(t)
    if expected is None:
        raise ValueError('Unsupported local schema type.')
    # bool is a subclass of int but must never satisfy string/object/array; isinstance already
    # rejects it here, so a plain isinstance check is sufficient and matches the prior semantics.
    if not isinstance(value, expected):
        raise SchemaError(f'{path}: expected {t}, received {type(value).__name__}')
    if 'enum' in schema and value not in schema['enum']:
        raise SchemaError(f'{path}: value is not one of the {len(schema["enum"])} allowed options')
    if t == 'object':
        props = schema['properties']
        missing = set(schema.get('required', [])) - set(value)
        if missing:
            raise SchemaError(f'{path}: missing required key(s) {sorted(missing)}')
        keep_extra = schema.get('additionalProperties') is not False
        cleaned = {}
        for k, v in value.items():
            if k in props:
                cleaned[k] = validate_schema(v, props[k], f'{path}.{k}')
            elif keep_extra:
                cleaned[k] = v
            # else: unknown key on a closed object — dropped as model noise
        return cleaned
    if t == 'array':
        return [validate_schema(v, schema['items'], f'{path}[{i}]') for i, v in enumerate(value)]
    return value


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # Prevent credentials or case data from crossing provider boundaries.


def post_json(url, payload, key, timeout):
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    if key:
        headers['Authorization'] = 'Bearer ' + key
    req = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode(), headers=headers)
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=timeout) as response:
            raw = response.read(4 * 1024 * 1024 + 1)
        if len(raw) > 4 * 1024 * 1024:
            raise ValueError('AI response exceeded the size limit.')
        return json.loads(raw)
    except urllib.error.HTTPError as e:
        raise ValueError(f'AI provider returned HTTP {e.code}. Check the configured model, endpoint, credentials, structured-output support and quota.') from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ValueError('AI connection failed or timed out. Your answers remain on this page. Retry when ready.') from None
    except (json.JSONDecodeError, UnicodeError):
        raise ValueError('AI provider returned invalid JSON.') from None


def stream_content(provider, payload):
    """Read a streamed Chat Completions (SSE) or Ollama (NDJSON) response incrementally.

    The socket timeout acts as an inactivity timeout: each line read waits up to
    provider.timeout for the next chunk, so a model that keeps producing output never
    times out, while a connection that goes silent is caught after that interval.
    Returns the accumulated content string; raises ValueError on refusal, truncation,
    an incomplete stream, an oversized response, or a transport error.
    """
    headers = {'Content-Type': 'application/json',
               'Accept': 'text/event-stream' if provider.kind == 'openai-compatible' else 'application/x-ndjson'}
    if provider.key:
        headers['Authorization'] = 'Bearer ' + provider.key
    req = urllib.request.Request(provider.endpoint, data=json.dumps(payload, ensure_ascii=False).encode(), headers=headers)
    chunks = []
    total = 0
    done = False
    finish = None
    # Decode the byte stream with an incremental decoder so a multi-byte UTF-8 character
    # split across read boundaries is reassembled rather than turned into replacement chars.
    decoder = codecs.getincrementaldecoder('utf-8')('replace')
    buffer = ''

    def handle(line):
        nonlocal done, finish
        line = line.strip()
        if not line:
            return
        if provider.kind == 'ollama':
            obj = json.loads(line)
            chunks.append((obj.get('message') or {}).get('content', ''))
            if obj.get('done'):
                finish = obj.get('done_reason')
                done = True
        else:  # openai-compatible SSE
            if line.startswith(':') or not line.startswith('data:'):
                return
            data = line[5:].strip()
            if data == '[DONE]':
                done = True
                return
            choice = (json.loads(data).get('choices') or [{}])[0]
            delta = choice.get('delta') or {}
            if delta.get('refusal'):
                raise ValueError('AI declined the request. No result was accepted.')
            chunks.append(delta.get('content') or '')
            if choice.get('finish_reason'):  # a finish_reason ends the stream even if [DONE] never arrives
                finish = choice['finish_reason']
                done = True
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=provider.timeout) as response:
            while not done:
                raw = response.readline()  # bounded by the socket (idle) timeout; b'' at EOF
                if not raw:
                    break
                total += len(raw)
                if total > 4 * 1024 * 1024:
                    raise ValueError('AI response exceeded the size limit.')
                buffer += decoder.decode(raw)
                while '\n' in buffer and not done:
                    line, buffer = buffer.split('\n', 1)
                    handle(line)
            buffer += decoder.decode(b'', True)
            if not done and buffer:
                handle(buffer)
    except urllib.error.HTTPError as e:
        raise ValueError(f'AI provider returned HTTP {e.code}. Check the configured model, endpoint, credentials, structured-output support and quota.') from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ValueError(f'AI stopped sending output for over {provider.timeout} seconds, or the connection failed. Your answers remain on this page. Retry when ready.') from None
    except (json.JSONDecodeError, UnicodeError):
        raise ValueError('AI provider returned invalid JSON.') from None
    if not done:
        raise ValueError('AI did not complete its response. No result was accepted.')
    if finish not in ('stop', None):
        raise ValueError('AI declined or did not complete its response. No result was accepted.')
    content = ''.join(chunks)
    if not content.strip():
        raise ValueError('AI returned an empty response. No result was accepted.')
    return content


def generate(provider, schema, name, instructions, data):
    if not provider.ready:
        raise ValueError('Live AI is not configured. Ask the operator to configure a backend. The worked example remains available.')
    budget = provider.max_output if name in ('assessment', 'review') else 2200
    user = json.dumps(data, ensure_ascii=False)
    if provider.kind == 'openai':
        payload = {'model': provider.model, 'store': False, 'instructions': instructions, 'input': user, 'text': {'format': {'type': 'json_schema', 'name': name, 'strict': True, 'schema': schema}}, 'max_output_tokens': budget}
    else:
        # Also supply the schema in the system prompt for servers which support only JSON mode.
        messages = [{'role': 'system', 'content': instructions + '\nReturn only a JSON object matching this schema exactly:\n' + json.dumps(schema, ensure_ascii=False)}, {'role': 'user', 'content': user}]
        payload = {'model': provider.model, 'messages': messages, 'stream': provider.stream}
        if provider.kind == 'ollama':
            payload.update(format=schema, options={'num_predict': budget, 'num_ctx': provider.context, 'temperature': 0})
        else:
            payload[provider.token_field] = budget
            payload['temperature'] = 0  # Structured, grounded task: pin greedy decoding for consistent names/lengths rather than inherit the server's chat default.
            if provider.json_mode == 'json_schema':
                payload['response_format'] = {'type': 'json_schema', 'json_schema': {'name': name, 'strict': True, 'schema': schema}}
            elif provider.json_mode == 'json_object':
                payload['response_format'] = {'type': 'json_object'}
    if provider.kind != 'openai' and provider.stream:
        content = stream_content(provider, payload)
        return validate_schema(_extract_json(content), schema)
    raw = post_json(provider.endpoint, payload, provider.key, provider.timeout)
    try:
        if provider.kind == 'openai':
            if raw.get('status') != 'completed':
                raise ValueError('AI did not complete its response. No result was accepted.')
            parts = [c for item in raw.get('output', []) for c in item.get('content', [])]
            if any(c.get('type') == 'refusal' for c in parts):
                raise ValueError('AI declined the request. No result was accepted.')
            content = ''.join(c['text'] for c in parts if c.get('type') == 'output_text')
        elif provider.kind == 'ollama':
            if raw.get('done') is not True or raw.get('done_reason') not in ('stop', None):
                raise ValueError('Ollama did not complete its response. No result was accepted.')
            content = raw['message']['content']
        else:
            choice = raw['choices'][0]
            if choice.get('finish_reason') != 'stop' or choice['message'].get('refusal') or choice['message'].get('tool_calls'):
                raise ValueError('AI declined or did not complete its response. No result was accepted.')
            content = choice['message']['content']
        result = _extract_json(content)
    except (KeyError, TypeError, IndexError, AttributeError, json.JSONDecodeError):
        raise ValueError('AI returned an invalid structured response. No result was accepted.') from None
    return validate_schema(result, schema)
