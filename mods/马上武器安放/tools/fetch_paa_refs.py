from pathlib import Path
import json,urllib.request
m=Path('mods/马上武器安放/research/public');c=json.loads((m/'CDMW-Full-tree.json').read_text())['sha']
for f in ['format.py','timing.py']:
 d=urllib.request.urlopen(f'https://raw.githubusercontent.com/Ratty123/CDMW-Full/{c}/tools/paa_motion/{f}',timeout=20).read();p=m/'CDMW-Full/tools/paa_motion'/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(d)
