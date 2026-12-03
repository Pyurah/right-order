"""Gunicorn WSGI entry point. No case persistence. Shared rate limits in SQLite."""
import hashlib,hmac,json,os,sqlite3,time
from contextlib import closing
from pathlib import Path
from urllib.parse import urlparse
import server,corpus,logging_setup
logging_setup.configure()
LOG=logging_setup.get_logger()
ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get('RIGHT_ORDER_DATA',str(ROOT/'data')));DATA.mkdir(parents=True,exist_ok=True)
DB=DATA/'limits.sqlite3'
ORIGIN=os.environ.get('RIGHT_ORDER_ORIGIN','').rstrip('/')
DAILY=int(os.environ.get('RIGHT_ORDER_DAILY_AI_REQUESTS','150'))
PER_IP=int(os.environ.get('RIGHT_ORDER_PER_IP_DAILY','15'))
if os.environ.get('RIGHT_ORDER_PRODUCTION')=='1':
    if not server.PROVIDER.ready or len(os.environ.get('RIGHT_ORDER_SECRET',''))<32 or urlparse(ORIGIN).scheme!='https' or not urlparse(ORIGIN).hostname or not server.DISCORD:
        LOG.critical('preflight.failed',extra={'reason':'provider/secret/origin/discord'});raise RuntimeError('Configure the selected AI provider, secret (32+ characters), HTTPS origin and Guild Discord URL before deployment.')
    if corpus.status()['available']<5:
        LOG.critical('preflight.failed',extra={'reason':'corpus','available':corpus.status()['available']});raise RuntimeError('Build the primary-text corpus before deployment.')
HEADERS=[('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer'),('X-Frame-Options','DENY'),('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self' https://api.github.com; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"),('Permissions-Policy','camera=(), microphone=(), geolocation=()')]
ASSETS={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','application/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/favicon.svg':('favicon.svg','image/svg+xml')}

def client_hash(ip): return hmac.new(server.SECRET,ip.encode(),hashlib.sha256).hexdigest()

def reserve(ip,cost):
    day=int(time.time()//86400);key=client_hash(ip)
    with closing(sqlite3.connect(DB,timeout=10,isolation_level=None)) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS limits(day INTEGER, client TEXT, used INTEGER, PRIMARY KEY(day,client))')
        conn.execute('BEGIN IMMEDIATE');conn.execute('DELETE FROM limits WHERE day < ?',(day-1,))
        total=conn.execute('SELECT COALESCE(SUM(used),0) FROM limits WHERE day=?',(day,)).fetchone()[0]
        row=conn.execute('SELECT used FROM limits WHERE day=? AND client=?',(day,key)).fetchone();used=row[0] if row else 0
        if total+cost>DAILY or used+cost>PER_IP:conn.rollback();return False
        conn.execute('INSERT INTO limits VALUES(?,?,?) ON CONFLICT(day,client) DO UPDATE SET used=used+excluded.used',(day,key,cost));conn.commit();return True

def application(env,start):
    logging_setup.new_id()
    def reply(status,data,typ='application/json; charset=utf-8'):
        body=json.dumps(data,ensure_ascii=False).encode() if typ.startswith('application/json') else data
        start(status,[('Content-Type',typ),('Content-Length',str(len(body))),*HEADERS]);return [body]
    path=env.get('PATH_INFO','');method=env.get('REQUEST_METHOD','GET')
    if method=='GET':
        if path in ASSETS:
            f,t=ASSETS[path];return reply('200 OK',(ROOT/'static'/f).read_bytes(),t)
        if path=='/api/config':return reply('200 OK',server.public_config())
        if path=='/healthz':return reply('200 OK',{'status':'ok','corpus':corpus.status()['available']})
    if method!='POST' or path not in ('/api/questions','/api/followup','/api/assessment'):return reply('404 Not Found',{'error':'Not found.'})
    if env.get('HTTP_SEC_FETCH_SITE')=='cross-site' or (ORIGIN and env.get('HTTP_ORIGIN')!=ORIGIN):
        LOG.warning('request.error',extra={'path':path,'status':403,'reason':'cross_origin'});return reply('403 Forbidden',{'error':'Cross-origin request rejected.'})
    if env.get('CONTENT_TYPE','').split(';')[0]!='application/json':return reply('415 Unsupported Media Type',{'error':'Expected JSON.'})
    ip=env.get('HTTP_X_REAL_IP') or env.get('REMOTE_ADDR','unknown') if os.environ.get('RIGHT_ORDER_TRUST_PROXY')=='1' else env.get('REMOTE_ADDR','unknown')
    chash=client_hash(ip)[:12]  # Non-reversible client id for abuse diagnosis. Never the raw IP.
    try:
        n=int(env.get('CONTENT_LENGTH') or 0)
        if not 0<n<=100000:raise ValueError('Invalid request size.')
        d=json.loads(env['wsgi.input'].read(n))
        if not isinstance(d,dict):raise ValueError('Expected JSON object.')
        # Proxy MUST overwrite X-Real-IP. Use one deployment instance with a shared persistent data volume.
        # Every POST reserves at least one unit — independent-mode navigation included — to limit abuse of the public endpoint. The assessment (two AI calls) costs two.
        cost=2 if path=='/api/assessment' else 1
        try: allowed=reserve(ip,cost)
        except sqlite3.OperationalError:
            LOG.warning('rate_limit.unavailable',extra={'path':path,'client':chash});return reply('503 Service Unavailable',{'error':'The service is briefly busy. Please retry.'})
        if not allowed:
            LOG.warning('rate_limit.block',extra={'path':path,'client':chash});return reply('429 Too Many Requests',{'error':'Daily usage limit reached. Try again tomorrow.'})
        return reply('200 OK',server.process(path,d))
    except (ValueError,TypeError,KeyError) as e:
        LOG.warning('request.error',extra={'path':path,'status':400,'category':type(e).__name__,'client':chash});return reply('400 Bad Request',{'error':str(e) if isinstance(e,ValueError) else 'Invalid response or request.'})
    except Exception:
        LOG.exception('request.error',extra={'path':path,'status':500,'client':chash});return reply('500 Internal Server Error',{'error':'Unexpected server error. No assessment was saved.'})
