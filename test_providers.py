import json, unittest
from io import BytesIO
from contextlib import contextmanager
from unittest.mock import patch
import providers, server

SCHEMA=server.FOLLOW_SCHEMA
VALUE={'question':'What evidence would change your conclusion?'}

def response(kind, value=VALUE):
    s=json.dumps(value)
    if kind=='openai':return {'status':'completed','output':[{'content':[{'type':'output_text','text':s}]}]}
    if kind=='ollama':return {'done':True,'done_reason':'stop','message':{'content':s}}
    return {'choices':[{'finish_reason':'stop','message':{'content':s}}]}

def stream_bytes(kind, value=VALUE, finish='stop', refusal=False, raw=None):
    """Wire-format streamed body: NDJSON for ollama, SSE for openai-compatible.
    Splits the JSON content into two deltas to exercise accumulation.
    Pass raw to stream an arbitrary content string (e.g. fenced JSON) instead of value."""
    s=raw if raw is not None else json.dumps(value); mid=len(s)//2; a,b=s[:mid],s[mid:]
    if kind=='ollama':
        lines=[json.dumps({'message':{'content':a},'done':False}),
               json.dumps({'message':{'content':b},'done':False}),
               json.dumps({'message':{'content':''},'done':True,'done_reason':finish})]
        return BytesIO(('\n'.join(lines)+'\n').encode())
    first={'choices':[{'delta':({'refusal':'No.'} if refusal else {'content':a}),'finish_reason':None}]}
    events=[': keepalive',
            'data: '+json.dumps(first),
            'data: '+json.dumps({'choices':[{'delta':{'content':b},'finish_reason':finish}]}),
            'data: [DONE]']
    return BytesIO(('\n\n'.join(events)+'\n\n').encode())

@contextmanager
def streamed(body):
    """Patch build_opener so stream_content reads the given BytesIO body; yield the mock."""
    with patch.object(providers.urllib.request,'build_opener') as m:
        m.return_value.open.return_value.__enter__.return_value=body
        yield m

class ProviderTests(unittest.TestCase):
    def config(self,kind,**over):
        env={'AI_PROVIDER':kind,'OPENAI_API_KEY':'test-key','COMPATIBLE_BASE_URL':'https://example.org/v1','COMPATIBLE_MODEL':'example-model','COMPATIBLE_API_KEY':'test-compatible','OLLAMA_MODEL':'local-model'}
        env.update(over)
        return providers.load_provider(env)
    def call(self,p):return providers.generate(p,SCHEMA,'followup','Test system instructions',{'case':'Test case'})
    def test_direct_openai(self):
        p=self.config('openai')
        with patch.object(providers,'post_json',return_value=response(p.kind)) as post:
            self.assertEqual(self.call(p),VALUE)
            url,body,key,timeout=post.call_args.args
            self.assertEqual(url,'https://api.openai.com/v1/responses');self.assertEqual(key,'test-key');self.assertFalse(body['store']);self.assertEqual(body['text']['format']['schema'],SCHEMA)
    def test_generic_openai(self):
        p=self.config('openai-compatible')  # streaming is the default for self-hosted paths
        with streamed(stream_bytes(p.kind)) as m:
            self.assertEqual(self.call(p),VALUE)
            req=m.return_value.open.call_args.args[0];body=json.loads(req.data)
            self.assertEqual(req.full_url,'https://example.org/v1/chat/completions');self.assertEqual(req.get_header('Authorization'),'Bearer test-compatible');self.assertTrue(body['stream']);self.assertEqual(body['response_format']['json_schema']['schema'],SCHEMA);self.assertEqual(body['messages'][0]['role'],'system')
    def test_ollama_native(self):
        p=self.config('ollama')  # streaming is the default for self-hosted paths
        with streamed(stream_bytes(p.kind)) as m:
            self.assertEqual(self.call(p),VALUE)
            req=m.return_value.open.call_args.args[0];body=json.loads(req.data)
            self.assertEqual(req.full_url,'http://127.0.0.1:11434/api/chat');self.assertIsNone(req.get_header('Authorization'));self.assertEqual(body['format'],SCHEMA);self.assertEqual(body['options']['num_ctx'],65536);self.assertTrue(body['stream'])
    def test_streaming_accumulates_and_completes(self):
        for kind in ('openai-compatible','ollama'):
            with self.subTest(kind=kind),streamed(stream_bytes(kind)):
                self.assertEqual(self.call(self.config(kind)),VALUE)
    def test_streaming_preserves_multibyte(self):
        val={'question':'Is the end—the good pursued—ordered rightly toward a flourishing life?'}
        for kind in ('openai-compatible','ollama'):
            with self.subTest(kind=kind),streamed(stream_bytes(kind,val)):
                self.assertEqual(self.call(self.config(kind)),val)  # em dashes survive the stream reader
    def test_streaming_truncation_and_refusal(self):
        for kind in ('openai-compatible','ollama'):
            with self.subTest(kind=kind,case='length'),streamed(stream_bytes(kind,finish='length')):
                with self.assertRaises(ValueError):self.call(self.config(kind))
        with self.subTest(case='refusal'),streamed(stream_bytes('openai-compatible',refusal=True)):
            with self.assertRaises(ValueError):self.call(self.config('openai-compatible'))
    def test_non_streaming_fallback(self):
        for kind in ('openai-compatible','ollama'):
            with self.subTest(kind=kind),patch.object(providers,'post_json',return_value=response(kind)) as post:
                p=self.config(kind,AI_STREAM='0');self.assertEqual(self.call(p),VALUE)
                self.assertFalse(post.call_args.args[1]['stream'])
    def test_extract_json_tolerates_fences_and_prose(self):
        # Proxies that drop response_format make the model wrap JSON in markdown or prose.
        obj={'question':'Is the end {the good} ordered rightly? Say "yes".'}  # braces + quotes inside a value
        s=json.dumps(obj)
        for label,wrapped in (('bare',s),
                              ('fenced','```json\n'+s+'\n```'),
                              ('preamble','Here is the assessment:\n'+s),
                              ('fenced+trailing','```\n'+s+'\n```\nLet me know if you need changes.')):
            with self.subTest(case=label):
                self.assertEqual(providers._extract_json(wrapped),obj)
    def test_extract_json_rejects_unrecoverable(self):
        for bad in ('','no json here','{"unterminated": '):
            with self.subTest(text=bad):
                with self.assertRaises(ValueError):providers._extract_json(bad)
    def test_streaming_recovers_fenced_json(self):
        # The whole streamed body is one fenced blob split across deltas by stream_bytes.
        fenced='```json\n'+json.dumps(VALUE)+'\n```'
        for kind in ('openai-compatible','ollama'):
            with self.subTest(kind=kind),streamed(stream_bytes(kind,raw=fenced)):
                self.assertEqual(self.call(self.config(kind)),VALUE)
    def test_temperature_pinned_for_structured_output(self):
        # openai-compatible must send temperature 0 (do not inherit the server's chat default)
        with patch.object(providers,'post_json',return_value=response('openai-compatible')) as post:
            self.call(self.config('openai-compatible',AI_STREAM='0'))
            self.assertEqual(post.call_args.args[1]['temperature'],0)
        # ollama pins it in options
        with patch.object(providers,'post_json',return_value=response('ollama')) as post:
            self.call(self.config('ollama',AI_STREAM='0'))
            self.assertEqual(post.call_args.args[1]['options']['temperature'],0)
    def test_generic_modes_and_token_field(self):
        for mode in ('json_object','prompt'):
            with self.subTest(mode=mode):
                p=providers.load_provider({'AI_PROVIDER':'openai-compatible','COMPATIBLE_BASE_URL':'http://localhost:8000/v1','COMPATIBLE_MODEL':'local','COMPATIBLE_JSON_MODE':mode,'COMPATIBLE_TOKEN_FIELD':'max_completion_tokens','AI_STREAM':'0'})
                with patch.object(providers,'post_json',return_value=response(p.kind)) as post:
                    self.assertEqual(self.call(p),VALUE);body=post.call_args.args[1];self.assertIn('max_completion_tokens',body);self.assertIn('matching this schema',body['messages'][0]['content'])
                    if mode=='prompt':self.assertNotIn('response_format',body)
                    else:self.assertEqual(body['response_format'],{'type':'json_object'})
    def test_coercion_fills_defaults_and_passes_through(self):
        # Missing/wrong-typed fields are coerced to shape defaults, never rejected (model-agnostic).
        schema=server.O(a=server.T(),b=server.A(server.T()),c=server.O(d=server.T()))
        self.assertEqual(providers.coerce_to_schema({},schema),{'a':'','b':[],'c':{'d':''}})          # all missing -> defaults
        self.assertEqual(providers.coerce_to_schema({'a':5,'b':'x','c':7},schema),{'a':'','b':[],'c':{'d':''}})  # wrong types -> defaults
        self.assertEqual(providers.coerce_to_schema('not an object',schema),{'a':'','b':[],'c':{'d':''}})        # non-dict -> all-defaulted
        self.assertEqual(providers.coerce_to_schema({'a':'ok','b':['x','y'],'c':{'d':'z'}},schema),{'a':'ok','b':['x','y'],'c':{'d':'z'}})  # valid passes through
    def test_unknown_keys_are_dropped(self):
        # A noisy/unconstrained model adds stray fields; drop them, keep the structure.
        schema=server.O(a=server.T(),b=server.A(server.O(c=server.T())))
        out=providers.coerce_to_schema({'a':'x','b':[{'c':'y','junk':1}],'extra':'z'},schema)
        self.assertEqual(out,{'a':'x','b':[{'c':'y'}]})  # top-level 'extra' and nested 'junk' removed
        for kind in providers.LABELS:  # end-to-end: a stray key in the response does not fail the call
            with self.subTest(kind=kind),patch.object(providers,'post_json',return_value=response(kind,{**VALUE,'stray':'noise'})):
                self.assertEqual(self.call(self.config(kind,AI_STREAM='0')),VALUE)
    def test_unsupported_schema_raises(self):
        # A schema keyword/type the coercer does not implement is a programming error, still fatal.
        with self.assertRaises(ValueError): providers.coerce_to_schema({},{'type':'number'})
        with self.assertRaises(ValueError): providers.coerce_to_schema({},{'type':'object','properties':{},'weird':1})
    def test_truncation_and_refusal(self):
        for kind,raw in [('openai',{'status':'incomplete'}),('openai',{'status':'completed','output':[{'content':[{'type':'refusal'}]}]}),('openai-compatible',{'choices':[{'finish_reason':'length','message':{'content':json.dumps(VALUE)}}]}),('ollama',{'done':True,'done_reason':'length','message':{'content':json.dumps(VALUE)}})]:
            with self.subTest(kind=kind),patch.object(providers,'post_json',return_value=raw):
                with self.assertRaises(ValueError):self.call(self.config(kind,AI_STREAM='0'))
    def test_incomplete_configuration(self):
        for kind in providers.LABELS:
            p=providers.load_provider({'AI_PROVIDER':kind});self.assertFalse(p.ready)
            with patch.object(providers,'post_json') as post:
                with self.assertRaises(ValueError):self.call(p)
                post.assert_not_called()
    def test_invalid_configuration(self):
        for e in ({'AI_PROVIDER':'unknown'},{'AI_PROVIDER':'ollama','OLLAMA_BASE_URL':'file:///tmp'},{'AI_PROVIDER':'openai-compatible','COMPATIBLE_BASE_URL':'https://user:pass@example.org/v1'},{'AI_PROVIDER':'openai-compatible','COMPATIBLE_BASE_URL':'http://example.org/v1','COMPATIBLE_API_KEY':'secret'},{'AI_PROVIDER':'ollama','AI_TIMEOUT_SECONDS':'601'}):
            with self.subTest(e=e),self.assertRaises(ValueError):providers.load_provider(e)
    def test_prefix_and_reviewer_config(self):
        env={'AI_PROVIDER':'ollama','OLLAMA_MODEL':'primary-model',
             'REVIEW_AI_PROVIDER':'openai','REVIEW_OPENAI_API_KEY':'rk','REVIEW_OPENAI_MODEL':'reviewer-model'}
        self.assertIsNone(providers.load_reviewer({'AI_PROVIDER':'ollama','OLLAMA_MODEL':'m'}))  # none configured
        rev=providers.load_reviewer(env)
        self.assertIsNotNone(rev);self.assertEqual(rev.kind,'openai');self.assertEqual(rev.model,'reviewer-model');self.assertEqual(rev.key,'rk')
        self.assertTrue(providers.load_provider(env).model=='primary-model')  # prefix does not affect the primary
    def test_reviewer_incomplete_raises(self):
        with self.assertRaises(ValueError):providers.load_reviewer({'REVIEW_AI_PROVIDER':'openai'})  # set but no key/model
    def test_max_output_budget(self):
        p=providers.load_provider({'AI_PROVIDER':'ollama','OLLAMA_MODEL':'m','AI_MAX_OUTPUT_TOKENS':'24000'})
        self.assertEqual(p.max_output,24000)
        self.assertEqual(providers.load_provider({'AI_PROVIDER':'ollama','OLLAMA_MODEL':'m'}).max_output,16000)  # default
        for bad in ('1000','60001'):
            with self.subTest(bad=bad),self.assertRaises(ValueError):providers.load_provider({'AI_PROVIDER':'ollama','OLLAMA_MODEL':'m','AI_MAX_OUTPUT_TOKENS':bad})
    def test_assessment_budget_applied(self):
        p=providers.load_provider({'AI_PROVIDER':'openai-compatible','COMPATIBLE_BASE_URL':'https://x.org/v1','COMPATIBLE_MODEL':'m','AI_MAX_OUTPUT_TOKENS':'20000','AI_STREAM':'0'})
        with patch.object(providers,'post_json',return_value=response('openai-compatible')) as post:
            providers.generate(p,SCHEMA,'assessment','sys',{'case':'x'})
            self.assertEqual(post.call_args.args[1]['max_tokens'],20000)        # assessment uses the budget
        with patch.object(providers,'post_json',return_value=response('openai-compatible')) as post:
            providers.generate(p,SCHEMA,'followup','sys',{'case':'x'})
            self.assertEqual(post.call_args.args[1]['max_tokens'],2200)         # questions/followup stay small
    def test_no_silent_fallback(self):
        with patch.object(providers,'post_json',side_effect=ValueError('network failed')) as post:
            with self.assertRaisesRegex(ValueError,'network failed'):self.call(self.config('ollama',AI_STREAM='0'))
            post.assert_called_once()
    def test_public_config_redacts_credentials(self):
        for kind in providers.LABELS:
            with patch.object(server,'PROVIDER',self.config(kind)),patch.object(server.corpus,'status',return_value={'available':5}):
                cfg=server.public_config();self.assertTrue(cfg['live']);self.assertEqual(cfg['provider'],providers.LABELS[kind]);self.assertNotIn('key',cfg);self.assertNotIn('endpoint',cfg);self.assertNotIn('test-key',json.dumps(cfg));self.assertNotIn('test-compatible',json.dumps(cfg))
    def test_coercion_ignores_enum_shape_only(self):
        # Coercion is shape-only: an out-of-enum value passes through (enum/semantic correctness is
        # enforced downstream in server.assess_validate, which drops malformed edges).
        out=providers.coerce_to_schema({'lower':'a','higher':'b','relation':'invalid','explanation':'x'},server.EDGE)
        self.assertEqual(out,{'lower':'a','higher':'b','relation':'invalid','explanation':'x'})
    def test_redirect_denied(self):
        self.assertIsNone(providers.NoRedirect().redirect_request(None,None,302,'',{},'https://example.org'))
    def test_json_transport_auth_optional(self):
        from io import BytesIO
        for key in ('','test-token'):
            with patch.object(providers.urllib.request,'build_opener') as opener:
                opener.return_value.open.return_value.__enter__.return_value=BytesIO(b'{"ok":true}')
                self.assertEqual(providers.post_json('https://example.org',{'x':1},key,10),{'ok':True});req=opener.return_value.open.call_args.args[0];self.assertEqual(req.get_header('Authorization'),'Bearer '+key if key else None)
if __name__=='__main__':unittest.main()
