import json, unittest
from unittest.mock import patch
import providers, server

SCHEMA=server.FOLLOW_SCHEMA
VALUE={'question':'What evidence would change your conclusion?'}

def response(kind, value=VALUE):
    s=json.dumps(value)
    if kind=='openai':return {'status':'completed','output':[{'content':[{'type':'output_text','text':s}]}]}
    if kind=='ollama':return {'done':True,'done_reason':'stop','message':{'content':s}}
    return {'choices':[{'finish_reason':'stop','message':{'content':s}}]}

class ProviderTests(unittest.TestCase):
    def config(self,kind):
        return providers.load_provider({'AI_PROVIDER':kind,'OPENAI_API_KEY':'test-key','COMPATIBLE_BASE_URL':'https://example.org/v1','COMPATIBLE_MODEL':'example-model','COMPATIBLE_API_KEY':'test-compatible','OLLAMA_MODEL':'local-model'})
    def call(self,p):return providers.generate(p,SCHEMA,'followup','Test system instructions',{'case':'Test case'})
    def test_direct_openai(self):
        p=self.config('openai')
        with patch.object(providers,'post_json',return_value=response(p.kind)) as post:
            self.assertEqual(self.call(p),VALUE)
            url,body,key,timeout=post.call_args.args
            self.assertEqual(url,'https://api.openai.com/v1/responses');self.assertEqual(key,'test-key');self.assertFalse(body['store']);self.assertEqual(body['text']['format']['schema'],SCHEMA)
    def test_generic_openai(self):
        p=self.config('openai-compatible')
        with patch.object(providers,'post_json',return_value=response(p.kind)) as post:
            self.assertEqual(self.call(p),VALUE)
            url,body,key,_=post.call_args.args
            self.assertEqual(url,'https://example.org/v1/chat/completions');self.assertEqual(key,'test-compatible');self.assertFalse(body['stream']);self.assertEqual(body['response_format']['json_schema']['schema'],SCHEMA);self.assertEqual(body['messages'][0]['role'],'system')
    def test_ollama_native(self):
        p=self.config('ollama')
        with patch.object(providers,'post_json',return_value=response(p.kind)) as post:
            self.assertEqual(self.call(p),VALUE)
            url,body,key,_=post.call_args.args
            self.assertEqual(url,'http://127.0.0.1:11434/api/chat');self.assertEqual(key,'');self.assertEqual(body['format'],SCHEMA);self.assertEqual(body['options']['num_ctx'],65536);self.assertFalse(body['stream'])
    def test_generic_modes_and_token_field(self):
        for mode in ('json_object','prompt'):
            with self.subTest(mode=mode):
                p=providers.load_provider({'AI_PROVIDER':'openai-compatible','COMPATIBLE_BASE_URL':'http://localhost:8000/v1','COMPATIBLE_MODEL':'local','COMPATIBLE_JSON_MODE':mode,'COMPATIBLE_TOKEN_FIELD':'max_completion_tokens'})
                with patch.object(providers,'post_json',return_value=response(p.kind)) as post:
                    self.assertEqual(self.call(p),VALUE);body=post.call_args.args[1];self.assertIn('max_completion_tokens',body);self.assertIn('matching this schema',body['messages'][0]['content'])
                    if mode=='prompt':self.assertNotIn('response_format',body)
                    else:self.assertEqual(body['response_format'],{'type':'json_object'})
    def test_local_schema_enforced_for_all(self):
        for kind in providers.LABELS:
            for invalid in ({},{'question':3},{'question':'valid','extra':'unwanted'}):
                with self.subTest(kind=kind,invalid=invalid),patch.object(providers,'post_json',return_value=response(kind,invalid)):
                    with self.assertRaises(ValueError):self.call(self.config(kind))
    def test_truncation_and_refusal(self):
        for kind,raw in [('openai',{'status':'incomplete'}),('openai',{'status':'completed','output':[{'content':[{'type':'refusal'}]}]}),('openai-compatible',{'choices':[{'finish_reason':'length','message':{'content':json.dumps(VALUE)}}]}),('ollama',{'done':True,'done_reason':'length','message':{'content':json.dumps(VALUE)}})]:
            with self.subTest(kind=kind),patch.object(providers,'post_json',return_value=raw):
                with self.assertRaises(ValueError):self.call(self.config(kind))
    def test_incomplete_configuration(self):
        for kind in providers.LABELS:
            p=providers.load_provider({'AI_PROVIDER':kind});self.assertFalse(p.ready)
            with patch.object(providers,'post_json') as post:
                with self.assertRaises(ValueError):self.call(p)
                post.assert_not_called()
    def test_invalid_configuration(self):
        for e in ({'AI_PROVIDER':'unknown'},{'AI_PROVIDER':'ollama','OLLAMA_BASE_URL':'file:///tmp'},{'AI_PROVIDER':'openai-compatible','COMPATIBLE_BASE_URL':'https://user:pass@example.org/v1'},{'AI_PROVIDER':'openai-compatible','COMPATIBLE_BASE_URL':'http://example.org/v1','COMPATIBLE_API_KEY':'secret'},{'AI_PROVIDER':'ollama','AI_TIMEOUT_SECONDS':'601'}):
            with self.subTest(e=e),self.assertRaises(ValueError):providers.load_provider(e)
    def test_no_silent_fallback(self):
        with patch.object(providers,'post_json',side_effect=ValueError('network failed')) as post:
            with self.assertRaisesRegex(ValueError,'network failed'):self.call(self.config('ollama'))
            post.assert_called_once()
    def test_public_config_redacts_credentials(self):
        for kind in providers.LABELS:
            with patch.object(server,'PROVIDER',self.config(kind)),patch.object(server.corpus,'status',return_value={'available':5}):
                cfg=server.public_config();self.assertTrue(cfg['live']);self.assertEqual(cfg['provider'],providers.LABELS[kind]);self.assertNotIn('key',cfg);self.assertNotIn('endpoint',cfg);self.assertNotIn('test-key',json.dumps(cfg));self.assertNotIn('test-compatible',json.dumps(cfg))
    def test_nested_schema_rejects_unknown_enum(self):
        with self.assertRaises(ValueError):providers.validate_schema({'lower':'a','higher':'b','relation':'invalid','explanation':'x'},server.EDGE)
    def test_redirect_denied(self):
        self.assertIsNone(providers.NoRedirect().redirect_request(None,None,302,'',{},'https://example.org'))
    def test_json_transport_auth_optional(self):
        from io import BytesIO
        for key in ('','test-token'):
            with patch.object(providers.urllib.request,'build_opener') as opener:
                opener.return_value.open.return_value.__enter__.return_value=BytesIO(b'{"ok":true}')
                self.assertEqual(providers.post_json('https://example.org',{'x':1},key,10),{'ok':True});req=opener.return_value.open.call_args.args[0];self.assertEqual(req.get_header('Authorization'),'Bearer '+key if key else None)
if __name__=='__main__':unittest.main()
