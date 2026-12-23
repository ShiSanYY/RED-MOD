"""Bounded list of exact native removal/save labels for subsequent static xrefs."""
import hashlib,json,re
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]/'research/campfire-update'
data=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
if hashlib.sha256(data).hexdigest()!='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e':raise ValueError('Wrong EXE')
results=[]
for match in re.finditer(rb'[ -~]{8,220}\x00',data):
    value=match.group()[:-1].decode('ascii')
    lower=value.lower()
    if (('actor' in lower or 'gimmick' in lower) and any(v in lower for v in ('unspawn','despawn','destroy','remove','notsave','dontsave','nosave'))):
        if '.?AV?$' not in value:
            results.append({'file_offset':hex(match.start()),'text':value})
(OUT/'removal-string-leads.json').write_text(json.dumps(results,indent=2),encoding='utf8')
print(json.dumps({'count':len(results),'labels':[r['text'] for r in results if not r['text'].startswith('.?A')][:100]}))
