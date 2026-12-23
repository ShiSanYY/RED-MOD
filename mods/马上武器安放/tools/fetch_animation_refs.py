from pathlib import Path
import json,urllib.request,hashlib
m=Path('mods/马上武器安放');root=m/'research/public';commit=json.loads((root/'CDMW-Full-tree.json').read_text())['sha'];out=[]
for name in ['carry_replacements','carry','animation','paac','paac_layout','paac_events','chart_lanes','clips','clip_names']:
 path='tools/placement_studio/'+name+'.py';url=f'https://raw.githubusercontent.com/Ratty123/CDMW-Full/{commit}/{path}'
 try:d=urllib.request.urlopen(url,timeout=20).read()
 except Exception as e:print(name,str(e));continue
 p=root/'CDMW-Full'/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(d);out.append({'url':url,'sha256':hashlib.sha256(d).hexdigest()})
(root/'ANIMATION-SOURCES.json').write_text(json.dumps(out,indent=2));print(len(out),'saved')
