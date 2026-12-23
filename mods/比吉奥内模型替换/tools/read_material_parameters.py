"""Bounded read-only observation of already identified helmet materials."""
import sys,json,struct
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game
g=find_game(); prior=json.loads((ROOT/'research/live-models.json').read_text())
assert g and g[0]==prior['pid']
out=[]
for model in prior['attachments']:
 if 'component' not in model:continue
 r=Reader(*g[:3])
 try:
  comp=int(model['component']['address'],16)
  assert r.ptr(comp)==g[1]+0x5a33e40
  assert r.ptr(r.ptr(int(model['address'],16)+0x28)+8)-0x28==comp
  rp=r.ptr(comp+0xb8);p,n=struct.unpack('<QI',r.read(rp+0x40,12));assert n<=8
  for i in range(n):
   r.close();r=Reader(*g[:3])
   mat=r.ptr(p+i*8);entry={'model':model['name'],'index':i,'address':hex(mat),'arrays':[]}
   for off in [0x38,0x70]:
    a,c=struct.unpack('<QI',r.read(mat+off,12));assert c<=64
    raw=b''.join(r.read(a+k,min(512,c*8-k)) for k in range(0,c*8,512))
    arr={'offset':hex(off),'raw':raw.hex(),'count':c,'entries':[]}
    for (ptr,) in struct.iter_unpack('<Q',raw):
     obj={'address':hex(ptr)}
     try:
      b=r.read(ptr,0x80);obj['raw']=b.hex()
      # Only inspect bounded strings directly referenced by parameter object.
      ss={}
      for j in [8,16,24,32,40,48,56]:
       q=struct.unpack_from('<Q',b,j)[0]
       if q>0x100000000 and not g[1]<=q<g[1]+g[2]:
        try:
         s=r.read(q,96).split(b'\0',1)[0]
         if s and all(32<=ch<127 for ch in s):ss[hex(j)]=s.decode()
        except (ValueError,OSError):pass
      if ss:obj['strings']=ss
     except (ValueError,OSError) as ex:obj['error']=str(ex)
     arr['entries'].append(obj)
    entry['arrays'].append(arr)
   out.append(entry)
 finally:r.close()
(ROOT/'research/material-parameters.json').write_text(json.dumps(out,indent=2))
for entry in out:
 print(entry['model'],entry['index'])
 for a in entry['arrays']:
  print(a['offset'],a['count'],[(o['address'],o.get('strings')) for o in a['entries'][:8]])
