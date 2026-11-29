#!/usr/bin/env python3
"""Append the supplied Shooting Star demo's item textures and selected sounds to pack 1.18."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from merge_smplore_pack import read_pack,check_references
import json,hashlib
R=Path(__file__).resolve().parents[1]
source=R/'z_mems/assets/shooting_star'
base=read_pack(R/'dist/Z_Server_Pack_1.18.zip'); data=dict(base)
def add(path, data_bytes):
 if path in data: raise ValueError('Resource collision: '+path)
 data[path]=data_bytes if isinstance(data_bytes,bytes) else json.dumps(data_bytes,separators=(',',':')).encode()
for name in ('stellar_remote_icon','stellar_core','shield_module','shield_module_cracked','shield_module_fractured'):
 add('assets/shooting_star_demo/textures/item/'+name+'.png',(source/'textures'/f'{name}.png').read_bytes())
 add('assets/shooting_star_demo/models/item/'+name+'.json',{'parent':'minecraft:item/generated','textures':{'layer0':'shooting_star_demo:item/'+name}})
add('assets/z_mems/items/stellar_remote.json',{'model':{'type':'minecraft:model','model':'shooting_star_demo:item/stellar_remote_icon'}})
sounds={}
for path in sorted((source/'sounds').glob('*.ogg')):
 add('assets/shooting_star_demo/sounds/'+path.name,path.read_bytes())
 sounds[path.stem]={'sounds':[{'name':'shooting_star_demo:'+path.stem}]}
add('assets/shooting_star_demo/sounds.json',sounds)
add('SHOOTING_STAR_ATTRIBUTION.txt',b'The Shooting Star (Demo) 1.6.1 by rimuru.dev. Selected textures and audio from the user-provided demo. All rights reserved by their respective owner. https://www.tiktok.com/@rimuru.dev\n')
meta=json.loads(data['pack.mcmeta']);meta['pack']['description']='Z_Server_Pack 1.19 | Z_Mems Stellar';data['pack.mcmeta']=json.dumps(meta,ensure_ascii=False).encode()
for n,b in base.items(): assert n=='pack.mcmeta' or data[n]==b,n
check=check_references(data)
out=R/'dist/Z_Server_Pack_1.19.zip'
with ZipFile(out,'w',ZIP_DEFLATED) as z:
 for name,content in sorted(data.items()):
  info=ZipInfo(name,(2026,1,1,0,0,0));info.compress_type=ZIP_DEFLATED;z.writestr(info,content)
digest=hashlib.sha1(out.read_bytes()).hexdigest();out.with_suffix('.zip.sha1').write_text(digest+'\n')
(R/'z_mems/qa/stellar-pack.json').write_text(json.dumps({'base':'Z_Server_Pack_1.18.zip','old_files_preserved':len(base)-1,'sha1':digest,'references':check},indent=2)+'\n')
print(out.name,'sha1',digest,'existing files preserved',len(base)-1,'validated',check)
