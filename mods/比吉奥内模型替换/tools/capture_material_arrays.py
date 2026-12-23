"""Read helmet render material arrays, bounded and scoped to prior live identity."""
import sys,json,struct
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game
d=json.loads((ROOT/'research/live-models.json').read_text());g=find_game();assert g and g[0]==d['pid'];out=[]
for model in d['attachments']:
 if 'component' not in model:continue
 r=Reader(*g[:3])
 try:
  comp=int(model['component']['address'],16);assert r.ptr(comp)==g[1]+0x5a33e40
  ref=r.ptr(int(model['address'],16)+0x28);assert r.ptr(ref+8)-0x28==comp
  rp=r.ptr(comp+0xb8)
  for off in [0x40,0x50,0x60,0x98,0xd8,0xe8,0xf8]:
   p,n=struct.unpack('<QI',r.read(rp+off,12));assert n<=16
   slots=struct.unpack('<'+'Q'*n,r.read(p,8*n)) if n else []
   row={'model':model['name'],'array':hex(off),'entries':[]}
   for ptr in slots:
    try:raw=r.read(ptr,0x100)
    except (OSError,ValueError):row['entries'].append({'address':hex(ptr)});continue
    row['entries'].append({'address':hex(ptr),'raw':raw.hex()})
   out.append(row)
 finally:r.close()
(ROOT/'research/material-arrays.json').write_text(json.dumps(out,indent=2))
for row in out:
 print(row['model'],row['array'],len(row['entries']))
 if row['entries'] and 'raw' in row['entries'][0]:
  b=bytes.fromhex(row['entries'][0]['raw']);print(' '.join(hex(i)+':'+hex(struct.unpack_from('<Q',b,i)[0]) for i in range(0,0x80,8)))
