"""Read-only author and DOI lookup on loopback. No persistent query log."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
import json, argparse, webbrowser, time, threading
import demo_paper,target_check,identity,credits,labs,screen,frontpage,version_diff,citations
import bibliography,papers,evidence_pdf,attribution,faculty,regions
import records,career,influence
import hashlib,recheck
work=threading.BoundedSemaphore(1)
check_gate=threading.BoundedSemaphore(1)
reference_gate=threading.BoundedSemaphore(1)
semantic_gate=threading.BoundedSemaphore(1)
review_gate=threading.BoundedSemaphore(1)
order_gate=threading.BoundedSemaphore(2)
lookup_gate=threading.BoundedSemaphore(1)
ROOT=Path(__file__).resolve().parent
ASSETS={"index.html":"text/html","INTEGRITY.md":"text/plain","README.md":"text/plain","README.zh-CN.md":"text/plain","DESIGN.md":"text/plain","llms.txt":"text/plain"}
ASSETS.update({k+".js":"application/javascript" for k in "synthetic signals profile app audit byline directory target identity roles desk atlas_meta atlas_query atlas_engine atlas_list atlas labs atlas_data.min atlas_labels.min tools versions_ui batch_ui cv_diff cv_ui reference_ui artifact_ui".split()})
ASSETS.update({k+".css":"text/css" for k in "style audit desk roles tools batch_ui cv_ui reference_ui artifact_ui".split()})
ASSETS.update({k+".md":"text/plain" for k in "CV REFERENCES ARTIFACTS BUNDLE WINDOWS PDF-TOOLS fflate-LICENSE".split()})
ASSETS.update({k+".js":"application/javascript" for k in "figure_match figure_input figure_ui metric metric_ui baseline baseline_ui".split()})
ASSETS.update({k+".css":"text/css" for k in "figure metric baseline".split()})
ASSETS.update({k+".md":"text/plain" for k in "FIGURES FIGURE-METHOD METRICS BASELINES".split()})
ASSETS.update({k+".js":"application/javascript" for k in "parallel_match parallel_docs parallel_ui cite_map cite_map_ui navigation interface_copy".split()})
ASSETS.update({k+".css":"text/css" for k in "parallel cite_map navigation".split()})
ASSETS.update({k+".js":"application/javascript" for k in "role_demo role_clips tex_roles pdf_roles proof_model proof_ui".split()})
ASSETS["proof.css"]="text/css"
ASSETS.update({k+".js":"application/javascript" for k in "browser_lines browser_pdf pdfjs-browser.min".split()})
ASSETS["PDFJS-LICENSE.md"]="text/plain"
ASSETS.update({"atlas.css":"text/css","atlas_list.css":"text/css","ATLAS.md":"text/plain"})
ASSETS.update({k+".js":"application/javascript" for k in "received_bag second_review reader_task reader_task_ui evidence_identity evidence_map evidence_view received_ui".split()})
ASSETS.update({"evidence_view.css":"text/css","received.css":"text/css","REVIEW.md":"text/plain"})
ASSETS.update({"reader.css":"text/css","reader.js":"application/javascript","READER.md":"text/plain"})
ASSETS.update({k+".md":"text/plain" for k in "PROOF PDF-ROLES TEX-ROLES ROLE-CLIPS".split()})
ASSETS.update({"blind_ui.js":"application/javascript","blind.css":"text/css"})
ASSETS.update({k+".md":"text/plain" for k in "BLIND BLIND-METHOD CLI-SETUP WALKTHROUGH".split()})
ASSETS.update({k+".md":"text/plain" for k in "PARALLEL PARALLEL-METHOD CITE-MAP SEMANTIC VERSIONS SCREEN".split()})
ASSETS.update({"bundle.js":"application/javascript","bundle_ui.js":"application/javascript",
               "fflate.min.js":"application/javascript","bundle.css":"text/css"})
API={'/api/region':regions.lookup,'/api/places':lambda _:regions.options(),'/api/faculty':faculty.lookup,'/api/byline':attribution.lookup,'/api/paper':papers.lookup,'/api/career':career.career,'/api/influence':influence.influence,'/api/labs':labs.search,'/api/lab-authors':labs.people,'/api/positions':credits.positions,'/api/credit-source':credits.article,'/api/candidates':identity.candidates,'/api/history':identity.history,'/api/search':identity.search,'/api/person':bibliography.profile,'/api/doi':records.events}
lock=threading.BoundedSemaphore(2)
details=threading.BoundedSemaphore(4)
navigation=threading.BoundedSemaphore(3)
ASSETS.update({'notices.js':'application/javascript','sources_ui.js':'application/javascript'})

class Site(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def send(self,data,kind='application/json',code=200):
  self.send_response(code)
  if kind=='application/pdf':self.send_header('Content-Disposition','attachment; filename="article.pdf"')
  if kind=='application/zip':self.send_header('Content-Disposition','attachment; filename="walkthrough.zip"')
  self.send_header('Content-Type',kind if kind in ('application/pdf','application/zip') else kind+'; charset=utf-8')
  self.send_header('Cache-Control','no-store')
  self.send_header('Referrer-Policy','no-referrer')
  self.send_header('X-Content-Type-Options','nosniff')
  self.send_header('Content-Security-Policy',"default-src 'self'; worker-src 'self' blob:; img-src 'self' data: https://upload.wikimedia.org; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; form-action 'self'")
  self.send_header('Content-Length',str(len(data)))
  try:
   self.end_headers()
   self.wfile.write(data)
  except ConnectionError:pass
 def reject_post(self,code,data=b'{}'):
  # Windows can reset the connection if the request body is still arriving
  # when the handler closes. Send the error first, then discard a bounded
  # small body. Never parse a rejected payload or wait on a large upload.
  self.close_connection=True
  self.send(data,code=code)
  n=self.headers.get('Content-Length','')
  if len(n)<=5 and n.isascii() and n.isdecimal() and 0<int(n)<=65536:
   try:
    end=time.monotonic()+0.25
    remaining=int(n)
    while remaining:
     budget=end-time.monotonic()
     if budget<=0:break
     self.connection.settimeout(budget)
     chunk=self.rfile.read1(remaining)
     if not chunk:break
     remaining-=len(chunk)
   except OSError:pass
 def do_POST(self):
  host=f'127.0.0.1:{self.server.server_port}'
  upload=self.path in ('/api/pdf','/api/front-local','/api/extract','/api/figure-page')
  mime='application/pdf' if upload else 'application/json'
  if self.path not in ('/api/providers','/api/extract','/api/references','/api/artifact','/api/front','/api/front-local','/api/versions','/api/screen','/api/pdf','/api/audit','/api/exportpdf','/api/target','/api/citations','/api/orders','/api/figure-page','/api/semantic','/api/blind','/api/walkthrough') or self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or self.headers.get('X-Study')!='1' or self.headers.get_content_type()!=mime:
   return self.reject_post(403)
  if self.path=='/api/figure-page':
   page=self.headers.get('X-Page','')
   if len(self.headers.get_all('X-Page',[]))!=1 or not (page.isascii() and page.isdigit() and len(page)<=3 and 1<=int(page)<=160):
    return self.reject_post(422,b'{"error":"page"}')
  n=self.headers.get('Content-Length','')
  limit=2100
  if self.path in ('/api/front','/api/screen'):limit=32768
  if self.path in ('/api/citations','/api/orders'):limit=65536
  if self.path=='/api/target':limit=5120
  if self.path=='/api/references':limit=131072
  if self.path=='/api/artifact':limit=8192
  if self.path=='/api/blind':limit=65536
  if self.path=='/api/semantic':limit=4*1024*1024
  if upload:limit=evidence_pdf.MAX_FILE
  if self.path=='/api/audit':limit=4096
  if len(n)>8 or not n.isdecimal() or int(n)>limit:return self.send(b'{}',code=400)
  gate={'/api/blind':review_gate,'/api/semantic':semantic_gate,'/api/orders':order_gate,'/api/target':check_gate,'/api/citations':reference_gate,
        '/api/references':reference_gate,'/api/artifact':lookup_gate}.get(self.path,work)
  if not gate.acquire(False):return self.reject_post(429)
  try:
   response=self.post_result(n,upload,page if self.path=='/api/figure-page' else None)
  finally:gate.release()
  # Completion must be visible to a client only after its processing slot is free.
  self.send(*response)
 def post_result(self,n,upload,page):
  def reply(data,kind='application/json',code=200):
   return data,kind,code
  try:
   self.connection.settimeout(10)
   raw=self.rfile.read(int(n))
   if len(raw)!=int(n):raise ValueError()
   if upload:
    if self.path=='/api/figure-page':
     import figure_page
     try:result=figure_page.render(raw,int(page))
     except RuntimeError:return reply(b'{"error":"renderer"}',code=503)
     except ValueError:return reply(b'{"error":"pdf"}',code=422)
    elif self.path=='/api/extract':
     # One-shot text only. Do not retain CV bytes or create a reusable paper session.
     pages,truncated=recheck.text_pages(raw)
     result=dict(pages=["\n".join(page) for page in pages],truncated=truncated,
                 sha256=hashlib.sha256(raw).hexdigest())
    elif self.path=='/api/front-local':
     if self.headers.get('X-Byline')=='1':result=frontpage.inspect(raw,include_lines=True)
     else:result=frontpage.inspect(raw)
    else:result=evidence_pdf.parse(raw)
    self.server.touched=time.monotonic()
    return reply(json.dumps(result,ensure_ascii=False).encode())
   if self.path in ('/api/blind','/api/providers'):
    import review_gateway
    obj=json.loads(raw,object_pairs_hook=review_gateway.unique)
   else:obj=json.loads(raw)
   if not isinstance(obj,dict):raise ValueError()
   self.server.touched=time.monotonic()
   if self.path=='/api/providers':
    import provider_settings
    return reply(json.dumps(provider_settings.settings(obj)).encode())
   if self.path=='/api/walkthrough':
    if obj:raise ValueError()
    import walkthrough
    try:return reply(walkthrough.sample_archive(),kind="application/zip")
    except walkthrough.SelfTestError:return reply(b'{"error":"walkthrough"}',code=422)
   if self.path=='/api/exportpdf':
    data,_=evidence_pdf.fetch_pdf(obj.get('id'))
    return reply(data,kind="application/pdf")
   if self.path=='/api/blind':
    result=review_gateway.process(obj)
   elif self.path=='/api/semantic':
    directory=getattr(self.server,"semantic_dir",None)
    if not directory:return reply(b'{"error":"not_configured"}',code=503)
    import semantic_pairs
    try:result=semantic_pairs.score(obj,directory)
    except (RuntimeError,OSError,ImportError):return reply(b'{"error":"model_unavailable"}',code=503)
   elif self.path=='/api/orders':
    try:result=credits.orders(obj)
    except ValueError:return reply(b'{"error":"invalid"}',code=422)
   elif self.path=='/api/target':result=target_check.check(obj)
   elif self.path=='/api/citations':
    try:result=citations.export(obj)
    except ValueError:return reply(b'{"error":"invalid"}',code=422)
   elif self.path=='/api/audit':result=evidence_pdf.action(obj)
   elif self.path=='/api/front':
    data,url=evidence_pdf.fetch_pdf(obj.get("id"))
    if obj.get("byline") is True:result=dict(frontpage.inspect(data,include_lines=True),source=url)
    else:result=frontpage.inspect(data,obj.get("terms",[]))
   elif self.path=='/api/versions':result=version_diff.compare(obj.get("arxiv",""),obj.get("doi",""))
   elif self.path=='/api/screen':result=screen.web(obj)
   elif self.path=='/api/references':
    import reference_check
    try:result=reference_check.web(obj)
    except ValueError as exc:return reply(json.dumps({'error':str(exc)[:160]}).encode(),code=422)
   elif self.path=='/api/artifact':
    import artifact_check
    result=artifact_check.web(obj)
   else:raise ValueError()
   return reply(json.dumps(result,ensure_ascii=False).encode())
  except evidence_pdf.Problem as exc:return reply(json.dumps({'error':str(exc)}).encode(),code=422)
  except ValueError:return reply(b'{"error":"invalid"}',code=422)
  except Exception:return reply(b'{"error":"no review"}',code=502)
 def do_GET(self):
  if self.headers.get('Host')!=f'127.0.0.1:{self.server.server_port}' or len(self.path)>1700:
   return self.send(b'{}',code=403)
  u=urlsplit(self.path)
  name='index.html' if u.path=='/' else u.path[1:]
  if name=="example.pdf":return self.send(demo_paper.build(),kind="application/pdf")
  if name in ASSETS:return self.send((ROOT/name).read_bytes(),ASSETS[name])
  if u.path not in API:return self.send(b'{}',code=404)
  if self.headers.get('Sec-Fetch-Site','same-origin')!='same-origin' or self.headers.get('X-Study')!='1':
   return self.send(b'{}',code=403)
  gate=details if u.path in ('/api/career','/api/influence','/api/history','/api/positions','/api/credit-source') else (
    navigation if u.path in ('/api/faculty','/api/places','/api/region','/api/labs','/api/lab-authors') else lock)
  if not gate.acquire(timeout=2):return self.send(b'{}',code=429)
  try:
   q=parse_qs(u.query).get('q',[])
   if len(q)!=1 or not q[0] or len(q[0])>512:raise ValueError()
   self.server.touched=time.monotonic()
   result=API[u.path](q[0])
   self.send(json.dumps(result,ensure_ascii=False).encode())
  except (ValueError,RuntimeError,OSError,SyntaxError,KeyError,ArithmeticError):self.send(b'{"error":"lookup failed"}',code=502)
  finally:gate.release()
# A system-assigned port may still be on the browser's restricted list.
# Non-privileged entries in https://fetch.spec.whatwg.org/#port-blocking
_WEB_BLOCKED={1719,1720,1723,2049,3659,4045,4190,5060,5061,6000,6566,
              6665,6666,6667,6668,6669,6679,6697,10080}

def local_server():
 """Keep rejected bindings until the OS picks a different loopback port."""
 held=[]
 try:
  for _ in range(len(_WEB_BLOCKED)+1):
   server=ThreadingHTTPServer(('127.0.0.1',0),Site)
   if server.server_port>=1024 and server.server_port not in _WEB_BLOCKED:
    return server
   held.append(server)
  raise OSError("No browser-compatible loopback port available")
 finally:
  for server in held:server.server_close()

if __name__=="__main__":
 from check_setup import enable_local_pdf
 enable_local_pdf()
 parser=argparse.ArgumentParser()
 parser.add_argument('--test',action='store_true')
 parser.add_argument('--semantic-dir',type=Path,help="Optional local encoder directory. No automatic model download.")
 opts=parser.parse_args()
 if opts.semantic_dir and not opts.semantic_dir.is_dir():parser.error("Local semantic model directory not found")
 with local_server() as server:
  server.semantic_dir=opts.semantic_dir
  server.timeout=1
  url='http://127.0.0.1:'+str(server.server_port)+'/'
  print(url,flush=True)
  if not opts.test:webbrowser.open(url)
  server.touched=time.monotonic()
  try:
   while time.monotonic()-server.touched<(420 if opts.test else 3600):
    if opts.test and (ROOT/'end-test').exists():break
    server.handle_request()
    with evidence_pdf.GUARD:evidence_pdf.expire()
  except KeyboardInterrupt:pass
