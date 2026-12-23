"""Download selected public source as research only; never execute it."""
from pathlib import Path
import json, urllib.request, hashlib
from concurrent.futures import ThreadPoolExecutor
OUT=Path(__file__).resolve().parents[1]/'research/public'
SPECS={
 'tkhquang/CrimsonDesertTools':[
 'CrimsonDesertEquipHide/README.md','CrimsonDesertEquipHide/src/constants.hpp',
 'CrimsonDesertEquipHide/src/equip_hide.cpp','CrimsonDesertEquipHide/src/player_detection.cpp',
 'CrimsonDesertLiveTransmog/src/socket_mesh_override.cpp','CrimsonDesertLiveTransmog/src/constants.hpp'],
 'Ratty123/CDMW-Full':['tools/placement_studio/attachment_binding.py',
 'tools/placement_studio/new_socket.py','cdmw/core/archive_attachment_patches.py',
 'cdmw/domain/archives/attachments.py','README.md']}
def fetch(pair):
 repo,path=pair
 commit=json.loads((OUT/(repo.split('/')[-1]+'-tree.json')).read_text())['sha']
 url=f'https://raw.githubusercontent.com/{repo}/{commit}/{path}'
 data=urllib.request.urlopen(url,timeout=30).read()
 dest=OUT/repo.split('/')[-1]/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
 return {'url':url,'path':str(dest),'sha256':hashlib.sha256(data).hexdigest()}
rows=list(ThreadPoolExecutor(4).map(fetch,[(r,p) for r,ps in SPECS.items() for p in ps]))
(OUT/'SOURCES.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
print('Saved',len(rows),'reference sources')
