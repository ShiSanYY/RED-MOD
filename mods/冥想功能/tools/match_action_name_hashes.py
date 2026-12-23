"""Match local extracted ASCII tokens to sampled values, never call game code.

Arithmetic transcribed from RVA 0x12D5630: initial len-0x2145E233,
12-byte mixing, and final rotations. A match alone is collision-prone.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MASK = 0xffffffff


def rot(x, k):
    return ((x << k) | (x >> (32-k))) & MASK


def name_hash(data):
    a = b = c = (len(data)-0x2145e233) & MASK
    i = 0
    while len(data)-i > 12:
        a = (a+int.from_bytes(data[i:i+4], 'little')) & MASK
        b = (b+int.from_bytes(data[i+4:i+8], 'little')) & MASK
        c = (c+int.from_bytes(data[i+8:i+12], 'little')) & MASK
        a = ((a-c)&MASK)^rot(c,4); c=(c+b)&MASK
        b = ((b-a)&MASK)^rot(a,6); a=(a+c)&MASK
        c = ((c-b)&MASK)^rot(b,8); b=(b+a)&MASK
        a = ((a-c)&MASK)^rot(c,16); c=(c+b)&MASK
        b = ((b-a)&MASK)^rot(a,19); a=(a+c)&MASK
        c = ((c-b)&MASK)^rot(b,4); b=(b+a)&MASK
        i += 12
    tail = data[i:]
    if not tail: return c
    a=(a+int.from_bytes(tail[:4], 'little'))&MASK
    b=(b+int.from_bytes(tail[4:8], 'little'))&MASK
    c=(c+int.from_bytes(tail[8:12], 'little'))&MASK
    c=((c^b)-rot(b,14))&MASK
    a=((a^c)-rot(c,11))&MASK
    b=((b^a)-rot(a,25))&MASK
    c=((c^b)-rot(b,16))&MASK
    a=((a^c)-rot(c,4))&MASK
    b=((b^a)-rot(a,14))&MASK
    return ((c^b)-rot(b,24))&MASK


if __name__ == '__main__':
    targets={0x1a52a653,0x1ed1ac18,0x10c8718e}
    seen={};matches=[];files=0;skipped=[]
    for path in sorted((ROOT/'research/extracted').rglob('*')):
        if not path.is_file():continue
        if path.stat().st_size>32*1024*1024:
            skipped.append(str(path.relative_to(ROOT)));continue
        files+=1
        for token in set(re.findall(rb'[A-Za-z0-9_./\\:-]{3,240}',path.read_bytes())):
            if token in seen:continue
            value=name_hash(token);seen[token]=value
            if value in targets:
                matches.append({'hash':hex(value),'token':token.decode('ascii'),
                                'first_source':str(path.relative_to(ROOT))})
    report={'scope':'ASCII token candidates, no collision-free identity claim',
            'files':files,'tokens':len(seen),'skipped':skipped,'matches':matches}
    (ROOT/'research/action_name_hash_matches.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
