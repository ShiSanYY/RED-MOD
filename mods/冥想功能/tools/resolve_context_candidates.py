"""Offline candidate matching; report exact matches separately from inference."""
import json
import re
import struct
from pathlib import Path
from match_action_name_hashes import name_hash
ROOT=Path(__file__).resolve().parents[1]
matches=json.loads((ROOT/'research/context_resource_matches.json').read_text(encoding='utf-8'))
wanted={int(row['word_at_0x18'],16) for row in matches}
results=[]
for path in (ROOT/'research/extracted').rglob('*.paac'):
    data=path.read_bytes()
    for m in re.finditer(rb'[A-Za-z_][A-Za-z0-9_./\\-]{2,}',data):
        original=m.group().decode('ascii'); variants={original,original.lower()}
        if original.endswith('.paa'):
            clean=original.replace('\\','/')
            parts=clean.split('/')
            for i in range(len(parts)):
                suffix='/'.join(parts[i:]);variants.update((suffix,suffix[:-4]))
            variants.update(('character/motion/'+clean,'character/motion/'+clean[:-4]))
        for variant in variants:
            value=name_hash(variant.encode('ascii'))
            if value in wanted:results.append({'word':hex(value),'variant':variant,'source':str(path.relative_to(ROOT)),'string_offset':hex(m.start())})
out={'scope':'Finite path/hash hypotheses; no match does not prove field is not a hash','matches':results}
(ROOT/'research/context_hash_variants.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps(out,indent=2))
