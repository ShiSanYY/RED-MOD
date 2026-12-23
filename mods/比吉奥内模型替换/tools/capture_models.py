"""Bounded read-only live helmet attachment graph; no input or game calls."""
from pathlib import Path
import sys,json,struct,hashlib
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game
g=find_game();assert g and hashlib.sha256(Path(g[3]).read_bytes()).hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
r=Reader(*g[:3]);out={'pid':g[0],'attachments':[]}
def name(k):
 pool=r.ptr(g[1]+0x6b52e30);n=struct.unpack('<I',r.read(pool+0x54,4))[0];assert k<n<=0x30000
 a=r.ptr(pool+0x58);p,h,l=struct.unpack('<QIH',r.read(a+k*16,14));assert 0<l<240
 return r.read(p,l).decode('ascii')
def typed(p):
 try:return r.rtti(p)
 except (OSError,ValueError,UnicodeError):return None
try:
 w=r.ptr(g[1]+0x6c2d9f0);u=r.ptr(r.ptr(w+0x30)+0x58);actor=r.ptr(u+0xd8);control=r.ptr(r.ptr(actor+0x68)+0x40)
 member=r.ptr(control+0x130);state=r.ptr(r.ptr(member)+8)-0x28;am=r.ptr(state+0xa0);a=r.ptr(am+0x58);n=struct.unpack('<I',r.read(am+0x60,4))[0];assert n<=96
 for i in range(n):
  key,_,p=struct.unpack('<IIQ',r.read(a+i*16,16));raw=r.read(p,0x98);row={'name':name(key),'address':hex(p),'raw':raw.hex()}
  if 'Helm' in row['name']:
   ref=struct.unpack_from('<Q',raw,0x28)[0]
   if ref:
    sub=r.ptr(ref+8);component=sub-0x28
    row['component']={'address':hex(component),'type':typed(component),'raw':r.read(component,512).hex()}
  out['attachments'].append(row)
 out['state']={'address':hex(state),'raw':r.read(state,0x100).hex()}
finally:r.close()
(ROOT/'research/live-models.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
