"""Exact byte matching only; offsets do not establish animation semantics."""
import json
import re
import struct
from match_action_name_hashes import name_hash
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'research/runtime_observations/20260907T073143407170Z_rehearsal.jsonl'
contexts={}
for line in source.read_text(encoding='utf-8').splitlines():
    row=json.loads(line)
    if row.get('stable'):
        for c in row['channels']:contexts[c['context_pointer']]=c
report=[]
files=[(p,p.read_bytes()) for p in (ROOT/'research/extracted').rglob('*.paac')]
tokens={m.group() for _,data in files for m in re.finditer(rb'[A-Za-z_][A-Za-z0-9_./\\-]{2,}',data)}
hashes={}
for token in tokens:hashes.setdefault(name_hash(token),[]).append(token.decode('ascii'))
for ptr,c in contexts.items():
    needle=bytes.fromhex(c['context_bytes']);matches=[]
    for path,data in files:
        start=0
        while (at:=data.find(needle,start))>=0:
            matches.append({'file':str(path.relative_to(ROOT)),'offset':hex(at),'matched_bytes':len(needle)})
            start=at+1
    key=struct.unpack_from('<I',needle,0x18)[0]
    report.append({'pointer':ptr,'chart':c['chart'],'matches':matches,
        'word_at_0x18':hex(key),'possible_string_hash_matches':hashes.get(key,[])})
(ROOT/'research/context_resource_matches.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
