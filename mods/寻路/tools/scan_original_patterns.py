"""Read-only matching of original sparse signatures against the game EXE."""
from pathlib import Path
import pefile, struct, json, hashlib, re
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/original-8.0.1'
p=pefile.PE(str(ROOT/'original/CrimsonRoute.asi'))
game=Path(r'E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe')
g=pefile.PE(str(game),fast_load=True)
sections=[(s.VirtualAddress,s.get_data()) for s in g.sections if s.Characteristics & 0x20000000]
listing='\n'.join(q.read_text(encoding='utf8') for q in (OUT/'code').glob('*.asm'))
starts=sorted({int(v,16) for v in re.findall(r'; mem RVA (48[0-9a-f]+)',listing)})
rows=[]
for start in starts:
    pairs=[]
    for n in range(512):
        offset,value=struct.unpack('<QQ',p.get_data(start+16*n,16))
        if offset>4096 or value>255 or (pairs and offset<=pairs[-1][0]): break
        pairs.append((offset,value))
    if len(pairs)<8 or pairs[0][0]!=0: continue
    runs=[]
    for offset,value in pairs:
        if not runs or offset!=runs[-1][0]+len(runs[-1][1]): runs.append((offset,bytearray()))
        runs[-1][1].append(value)
    anchor,needle=max(runs,key=lambda x:len(x[1]))
    matches=[]; near=[]
    for rva,data in sections:
        pos=0
        while True:
            found=data.find(needle,pos)
            if found<0: break
            pos=found+1; candidate=found-anchor
            if candidate<0 or candidate+pairs[-1][0]>=len(data):continue
            wrong=[dict(offset=o,expected=v,actual=data[candidate+o]) for o,v in pairs if data[candidate+o]!=v]
            if not wrong: matches.append(hex(rva+candidate))
            elif len(wrong)<=4: near.append(dict(rva=hex(rva+candidate),mismatches=wrong))
    rows.append(dict(table=hex(start),pairs=pairs,anchor_offset=anchor,anchor_hex=needle.hex(),matches=matches,near=near[:30],near_count=len(near)))
report=dict(game=str(game),sha256=hashlib.sha256(game.read_bytes()).hexdigest(),timestamp=hex(g.FILE_HEADER.TimeDateStamp),patterns=rows,note='Sparse tables recovered statically; matches alone do not validate field semantics or justify patching.')
(OUT/'pattern-matches.json').write_text(json.dumps(report,indent=2),encoding='utf8')
for r in rows: print(r['table'],len(r['pairs']),'matches',r['matches'],'near',[(x['rva'],len(x['mismatches'])) for x in r['near']])
