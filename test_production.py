import io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import production,corpus
class ProductionTests(unittest.TestCase):
    def call(self,path,method='GET',body=None,origin='https://order.example.org'):
        raw=json.dumps(body).encode() if body is not None else b''; result={}
        def start(status,headers):result.update(status=status,headers=dict(headers))
        env={'PATH_INFO':path,'REQUEST_METHOD':method,'CONTENT_LENGTH':str(len(raw)),'CONTENT_TYPE':'application/json','HTTP_ORIGIN':origin,'REMOTE_ADDR':'127.0.0.1','wsgi.input':io.BytesIO(raw)}
        result['body']=b''.join(production.application(env,start));return result
    def test_static(self):
        r=self.call('/');self.assertEqual(r['status'],'200 OK');self.assertIn('Content-Security-Policy',r['headers']);self.assertIn(b'RIGHT ORDER',r['body'])
    def test_unknown(self):self.assertEqual(self.call('/.env')['status'],'404 Not Found')
    def test_cross_origin(self):
        with patch.object(production,'ORIGIN','https://order.example.org'):self.assertEqual(self.call('/api/questions','POST',{},'https://evil.example')['status'],'403 Forbidden')
    def test_rate_limit(self):
        with tempfile.TemporaryDirectory() as d,patch.object(production,'DB',Path(d)/'limits.db'),patch.object(production,'PER_IP',2),patch.object(production,'DAILY',3):
            self.assertTrue(production.reserve('a',2));self.assertFalse(production.reserve('a',1));self.assertTrue(production.reserve('b',1));self.assertFalse(production.reserve('c',1))
    def test_retrieval(self):
        s=corpus.SOURCES[0]['id'];p={'id':'fixture','source_id':s,'text':'Justice concerns duties and truthfulness. A good end does not justify unjust means.'}
        with patch.object(corpus,'load',return_value={s:[p]}):self.assertEqual(corpus.retrieve('justice duties')[0]['id'],'fixture')
    def test_missing_corpus(self):
        with patch.object(corpus,'load',return_value={}):
            with self.assertRaises(ValueError):corpus.retrieve('justice')
if __name__=='__main__':unittest.main()
