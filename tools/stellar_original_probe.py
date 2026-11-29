#!/usr/bin/env python3
"""Probe original publicly released Fabric mod in a disposable world. Never redistribute the mod."""
from pathlib import Path
import hashlib,json,urllib.request,subprocess,threading,queue,time
root=Path.cwd(); out=root/'z_mems/hybrid-check';out.mkdir(parents=True,exist_ok=True)
tmp=Path('/tmp/stellar-fabric-probe');(tmp/'mods').mkdir(parents=True,exist_ok=True)
report={'original_mod_tested':False,'client_tested':False,'cardboard_tested':False,'status':'FAIL'};lines=[]
def download(url):
 req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 ZMemServerCompatibilityResearch/1.0'})
 with urllib.request.urlopen(req,timeout=120) as r:return r.read()
try:
 raw=download('https://api.cfwidget.com/minecraft/mc-mods/rimulib');data=json.loads(raw)
 report['widget_fields']=list(data.keys()) if isinstance(data,dict) else []
 candidates=[]
 def scan(x):
  if isinstance(x,dict):
   if 'rimulib-1.3.1-fabric.jar' in str(x.get('name','')) or 'rimulib-1.3.1-fabric.jar' in str(x.get('fileName','')):candidates.append(x)
   for v in x.values():scan(v)
  elif isinstance(x,list):
   for v in x:scan(v)
 scan(data);report['rimulib_matches']=candidates[:3]
 if not candidates:raise RuntimeError('RimuLib 1.3.1 not found in public metadata')
 ident=str(candidates[0].get('id') or candidates[0].get('fileId'))
 if not ident.isdigit() or len(ident)<5:raise RuntimeError('RimuLib file ID missing')
 rimulib_url='https://edge.forgecdn.net/files/'+ident[:-3]+'/'+ident[-3:]+'/rimulib-1.3.1-fabric.jar'
 urls={'server.jar':('https://meta.fabricmc.net/v2/versions/loader/1.21.11/0.18.4/1.1.0/server/jar',None),
       'mods/fabric-api.jar':('https://cdn.modrinth.com/data/P7dR8mSH/versions/DdVHbeR1/fabric-api-0.141.1%2B1.21.11.jar',None),
       'mods/shooting-star.jar':('https://edge.forgecdn.net/files/9857/953/the-shooting-star-demo-1.6.1-fabric.jar','e96e5c1b8f3f1a2ee1b65bdb41253adda776c969c1929288a72079ab9496dc37'),
       'mods/rimulib.jar':(rimulib_url,'e9e22b245b2b3c1903647097bd1fffee7268d22a3cdd30e75e1a8b9f6734d1c1')}
 for name,(url,expected) in urls.items():
  payload=download(url);actual=hashlib.sha256(payload).hexdigest()
  if expected and actual!=expected:raise RuntimeError('SHA-256 mismatch for '+name)
  (tmp/name).write_bytes(payload)
 report['original_mod_tested']=True
 (tmp/'eula.txt').write_text('eula=true\n');(tmp/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25594\nonline-mode=false\nmax-tick-time=-1\nview-distance=3\nsimulation-distance=3\ngenerate-structures=false\n')
 p=subprocess.Popen(['java','-Xms512M','-Xmx3G','-jar','server.jar','nogui'],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
 events=queue.Queue()
 def reader():
  for line in p.stdout:lines.append(line);events.put(line)
 threading.Thread(target=reader,daemon=True).start();deadline=time.monotonic()+240;ready=False
 while time.monotonic()<deadline and p.poll() is None:
  try:line=events.get(timeout=2)
  except queue.Empty:continue
  if 'Done (' in line:ready=True;break
 if p.poll() is None:
  p.stdin.write('stop\n');p.stdin.flush()
  try:p.wait(timeout=40)
  except subprocess.TimeoutExpired:p.kill();p.wait()
 report['server_ready']=ready;report['status']='PASS' if ready else 'FAIL';report['exit_code']=p.returncode
 report['important_log_lines']=[l.strip() for l in lines if any(w in l.lower() for w in ['error','exception','failed','shooting_star','done ('])][-60:]
except Exception as e:report['error']=repr(e)
(out/'original-probe.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');(out/'original-server.log').write_text(''.join(lines));print(json.dumps(report,ensure_ascii=False,indent=2))
