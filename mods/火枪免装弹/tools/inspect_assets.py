"""Record bounded printable evidence from extracted files; does not parse semantics."""
import hashlib
import json
from pathlib import Path
import re
ROOT = Path(__file__).resolve().parents[1]
pattern = re.compile(rb'musket|shotgun|_msk|reload|bullet|ammo|magazine',re.I)
result=[]
for path in sorted((ROOT/'research/extracted').rglob('*')):
    if not path.is_file(): continue
    data=path.read_bytes()
    matches=[{'offset':hex(m.start()),'text':m.group().decode('ascii')} for m in re.finditer(rb'[\x20-\x7e]{4,512}',data) if pattern.search(m.group())]
    result.append({'path':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(data).hexdigest(),'matches':matches})
    print(path.name,len(matches))
    for m in matches[:65]:print(m['offset'],m['text'])
(ROOT/'research/asset_strings.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
