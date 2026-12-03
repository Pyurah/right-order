"""Curated primary-text retrieval, with bounded downloads and verifiable passage IDs.
No user-controlled URLs. Text is evidence, never executable instructions.
"""
import collections, concurrent.futures, hashlib, io, json, math, os, re, time, urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parent
SOURCES=json.loads((ROOT/'sources.json').read_text())
CACHE=Path(os.environ.get('RIGHT_ORDER_DATA',str(ROOT/'data')))/'corpus.json'
STOP=set('the a an and is are of to for in on as by be it that this with or from was were should would could can not have has had their they them he she his her you your we our what which who when how about into than then there these those some all more so do does did'.split())
def tokens(s): return [x for x in re.findall(r'[a-z]{3,}',s.lower()) if x not in STOP]
class Text(HTMLParser):
    def __init__(self): super().__init__(convert_charrefs=True); self.parts=[]; self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','nav','footer','header','noscript'): self.skip+=1
        if tag in ('p','h1','h2','h3','h4','li','br','div','section','blockquote') and not self.skip: self.parts.append('\n')
    def handle_endtag(self,tag):
        if tag in ('script','style','nav','footer','header','noscript') and self.skip: self.skip-=1
        if tag in ('p','h1','h2','h3','h4','li','div','section','blockquote') and not self.skip: self.parts.append('\n')
    def handle_data(self,data):
        if not self.skip: self.parts.append(data)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if urlparse(newurl).scheme!='https' or urlparse(newurl).hostname!=urlparse(req.full_url).hostname: raise ValueError('Unexpected source redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(s):
    req=urllib.request.Request(s['url'],headers={'User-Agent':'RightOrder educational source reader/2.0','Accept':'text/html,text/plain,application/pdf'})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=18) as res:
        raw=res.read(12_000_001)
        if len(raw)>12_000_000: raise ValueError('Source exceeds size limit')
        typ=res.headers.get_content_type()
        if typ=='application/pdf' or raw.startswith(b'%PDF'):
            from pypdf import PdfReader
            reader=PdfReader(io.BytesIO(raw)); pages=[(f'PDF page {i+1}',p.extract_text() or '') for i,p in enumerate(reader.pages[:250])]
        else:
            text=raw.decode(res.headers.get_content_charset() or 'utf-8',errors='replace')
            if typ=='text/plain': pages=[('Text',text)]
            else:
                p=Text();p.feed(text);pages=[('Online text',''.join(p.parts))]
    passages=[]
    for loc,txt in pages:
        words=re.sub(r'\s+',' ',txt).strip().split()
        for start in range(0,len(words),190):
            chunk=' '.join(words[max(0,start-35):start+210])
            if len(chunk)<240:continue
            ident=s['id']+'-'+hashlib.sha256(chunk.encode()).hexdigest()[:14]
            passages.append({'id':ident,'source_id':s['id'],'source':s['title'],'url':s['url'],'location':loc+' · word '+str(max(0,start-35)+1),'text':chunk,'fetched':time.strftime('%Y-%m-%d',time.gmtime())})
    if len(passages)<2: raise ValueError('Insufficient readable source text')
    return passages

def load():
    try:
        v=json.loads(CACHE.read_text(encoding='utf-8'));return v if isinstance(v,dict) else {}
    except (OSError,ValueError): return {}

def refresh():
    old=load(); current=dict(old); errors={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        jobs={pool.submit(fetch,s):s for s in SOURCES}
        for f in concurrent.futures.as_completed(jobs):
            s=jobs[f]
            try: current[s['id']]=f.result()
            except Exception as e: errors[s['id']]=type(e).__name__
    CACHE.parent.mkdir(parents=True,exist_ok=True)
    tmp=CACHE.with_suffix('.tmp');tmp.write_text(json.dumps(current,ensure_ascii=False),encoding='utf-8');tmp.replace(CACHE)
    return {'available':len(current),'configured':len(SOURCES),'failures':errors}

def retrieve(query,limit=12,required=()):
    data=load(); chunks=[p for s in SOURCES for p in data.get(s['id'],[])]
    if not chunks: raise ValueError('Primary-text corpus is not available. No source-grounded assessment can be generated. Contact the operator.')
    q=collections.Counter(tokens(query)); docs=[collections.Counter(tokens(c['text'])) for c in chunks]; df=collections.Counter(w for d in docs for w in d); n=len(docs)
    ranked=sorted(zip(chunks,docs),key=lambda pair:sum((1+math.log(count))*math.log(1+(n-df[w]+.5)/(df[w]+.5))*pair[1][w]/(pair[1][w]+1.5) for w,count in q.items() if pair[1][w]),reverse=True)
    out=[];counts=collections.Counter()
    for sid in required:
        match=next((p for p,d in ranked if p['source_id']==sid),None)
        if match and match not in out:out.append(match);counts[sid]+=1
    for p,d in ranked:
        if len(out)>=limit:break
        if counts[p['source_id']]>=2 or p in out:continue
        out.append(p);counts[p['source_id']]+=1
    return out

def status():
    d=load();return {'available':len(d),'configured':len(SOURCES),'missing':[s['title'] for s in SOURCES if not d.get(s['id'])]}
if __name__=='__main__':
    print(json.dumps(refresh(),indent=2));raise SystemExit(0 if status()['available']>=5 else 1)
