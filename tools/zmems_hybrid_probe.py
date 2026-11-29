#!/usr/bin/env python3
"""Temporary Fabric+Cardboard startup probe; no user worlds or server settings are touched."""
from pathlib import Path
import urllib.request,urllib.parse,subprocess,threading,queue,time,json,os,shutil,hashlib
root=Path.cwd();tmp=Path('/tmp/zmems-hybrid-isolated');tmp.mkdir(exist_ok=True)
q=root/'z_mems/hybrid-check';q.mkdir(parents=True,exist_ok=True)
urls={
 'server.jar':'https://meta.fabricmc.net/v2/versions/loader/1.21.11/0.18.4/1.1.0/server/jar',
 'mods/fabric-api.jar':'https://cdn.modrinth.com/data/P7dR8mSH/versions/DdVHbeR1/fabric-api-0.141.1%2B1.21.11.jar',
 'mods/cardboard.jar':'https://cdn.modrinth.com/data/MLYQ9VGP/versions/DAoifce4/Cardboard-1.21.11.jar',
 'mods/shooting-star.jar':'https://edge.forgecdn.net/files/9857/953/the-shooting-star-demo-1.6.1-fabric.jar',
 'mods/rimulib.jar':'https://edge.forgecdn.net/files/9857/943/rimulib-1.3.1-fabric.jar'
}
report={'environment':'isolated disposable world','server':'Fabric 1.21.11 / Cardboard 1.21.11-18','shooting_star_mod_tested':False,'minecraft_client_tested':False,'status':'FAIL'}
lines=[]
try:
 query=urllib.parse.urlencode({'query':'icommon','limit':20})
 req=urllib.request.Request('https://api.modrinth.com/v2/search?'+query,headers={'User-Agent':'ZMemServerCompatibilityResearch/1.0'})
 hits=json.load(urllib.request.urlopen(req,timeout=60))['hits'];report['icommon_candidates']=[{'slug':x['slug'],'title':x['title']} for x in hits]
 project=next((x for x in hits if x['slug']=='icommon'),None)
 if not project:raise RuntimeError('No exact icommon project found')
 params=urllib.parse.urlencode({'game_versions':json.dumps(['1.21.11']),'loaders':json.dumps(['fabric'])})
 req=urllib.request.Request('https://api.modrinth.com/v2/project/'+project['project_id']+'/version?'+params,headers={'User-Agent':'ZMemServerCompatibilityResearch/1.0'})
 versions=json.load(urllib.request.urlopen(req,timeout=60));report['icommon_versions']=[x['version_number'] for x in versions[:5]]
 if not versions:raise RuntimeError('No icommon for 1.21.11')
 urls['mods/icommon.jar']=next(f['url'] for f in versions[0]['files'] if f['primary'])
 for rel,url in urls.items():
  target=tmp/rel;target.parent.mkdir(parents=True,exist_ok=True)
  req=urllib.request.Request(url,headers={'User-Agent':'ZMemServerCompatibilityResearch/1.0'})
  with urllib.request.urlopen(req,timeout=120) as r:target.write_bytes(r.read())
  if target.stat().st_size<1000:raise RuntimeError('Invalid download '+rel)
  hashes={'mods/shooting-star.jar':'e96e5c1b8f3f1a2ee1b65bdb41253adda776c969c1929288a72079ab9496dc37','mods/rimulib.jar':'e9e22b245b2b3c1903647097bd1fffee7268d22a3cdd30e75e1a8b9f6734d1c1'}
  if rel in hashes and hashlib.sha256(target.read_bytes()).hexdigest()!=hashes[rel]:raise RuntimeError('SHA-256 mismatch '+rel)
 report['shooting_star_mod_tested']=True
 (tmp/'plugins').mkdir(exist_ok=True)
 for name in ['Z_Mems-1.1.0.jar','Z_Test-1.0.3.jar','Z_Lor-1.1.1.jar','Z_Verity_1.0.2.jar']:
  shutil.copyfile(root/'dist'/name,tmp/'plugins'/name)
 (tmp/'eula.txt').write_text('eula=true\n')
 (tmp/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=25593\nonline-mode=false\nmax-tick-time=-1\nview-distance=3\nsimulation-distance=3\ngenerate-structures=false\n')
 process=subprocess.Popen(['java','-Xms512M','-Xmx3G','-jar','server.jar','nogui'],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
 events=queue.Queue()
 def reader():
  for line in process.stdout: lines.append(line);events.put(line)
 threading.Thread(target=reader,daemon=True).start()
 deadline=time.monotonic()+240; ready=False
 while time.monotonic()<deadline and process.poll() is None:
  try:line=events.get(timeout=2)
  except queue.Empty:continue
  if 'Done (' in line:ready=True;break
 if ready:
  process.stdin.write('plugins\n');process.stdin.flush();time.sleep(5)
 if process.poll() is None:
  process.stdin.write('stop\n');process.stdin.flush()
  try:process.wait(timeout=50)
  except subprocess.TimeoutExpired:process.kill();process.wait()
 text=''.join(lines);report['server_ready']=ready;report['exit_code']=process.returncode
 startup=lines[:next((i for i,l in enumerate(lines) if 'Stopping the server' in l),len(lines))]
 report['enabled_plugins']={name:any(('Enabling '+name in l or 'Enabled '+name in l) for l in startup) and not any(('Disabling '+name in l or ('/ERROR]' in l and name in l)) for l in startup) for name in ['Z_Mems','Z_Test','Z_Lor','Z_Verity']}
 report['important_log_lines']=[l.strip() for l in lines if any(w in l.lower() for w in ['error','exception','failed','enabling z_','enabled z_','plugins (','done ('])][-60:]
 report['status']='PASS' if ready and all(report['enabled_plugins'].values()) and not any('/ERROR]' in l for l in startup) else 'FAIL'
except Exception as exc: report['error']=repr(exc)
(q/'cardboard-probe.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
(q/'cardboard-server.log').write_text(''.join(lines))
print(json.dumps(report,ensure_ascii=False,indent=2))
