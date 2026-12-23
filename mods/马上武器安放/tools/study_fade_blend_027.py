"""Read existing captures and public schema; write research only."""
from pathlib import Path
import json,struct,urllib.request
M=Path(__file__).resolve().parents[1];O=M/'research/fade-blend-0.2.7';O.mkdir(exist_ok=True)
url='https://raw.githubusercontent.com/NattKh/CrimsonDesertModdingTools/main/schemas/pabgb_full_schema_with_readers.json'
p=O/'public-schema.json'
if not p.exists():p.write_bytes(urllib.request.urlopen(url,timeout=30).read())
schema=json.loads(p.read_text())
matches={k:v for k,v in schema.items() if any('blend' in str(x).lower() for x in v) and ('action' in k.lower() or 'anim' in k.lower() or 'motion' in k.lower())}
(O/'blend-schema.json').write_text(json.dumps(matches,indent=2),encoding='utf8')
print(json.dumps({k:[x.get('f') for x in v if 'blend' in str(x).lower()] for k,v in matches.items()},indent=2))
samples=[];seen=set()
for line in (M/'research/bone-follow-0.2.4/capture/20260915T165336Z.jsonl').open(encoding='utf8'):
 r=json.loads(line)
 for c in r.get('playback',{}).get('channels',[]):
  for n in c.get('query_chain',[]):
   e=n.get('embedded_request',{});name=e.get('resource_name',{}).get('text','')
   if name and name not in seen:
    seen.add(name);samples.append({'t':r['t'],'chart':r.get('chart'),'layout':r.get('layout'),'node':n,'channel':c})
(O/'existing-clock-examples.json').write_text(json.dumps(samples,indent=2),encoding='utf8')
print('EXISTING CLIPS',json.dumps(sorted(seen)))
