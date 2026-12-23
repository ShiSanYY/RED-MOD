"""Read-only character scene tree, bounded; no game calls or writes."""
import sys,json,struct,hashlib,time
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game

def capture(g):
 r=Reader(*g[:3]);out=dict(pid=g[0],read_only=True,scenes=[])
 def weak(p):
  v=r.ptr(p+8);return v-0x28 if v else 0
 def array(p,limit):
  a,n=struct.unpack('<QI',r.read(p,12));assert n<=limit, f'array {p:x} count={n}'
  return [r.ptr(a+8*i) for i in range(n)]
 try:
  w=r.ptr(g[1]+0x6c2d9f0);u=r.ptr(r.ptr(w+0x30)+0x58);actor=r.ptr(u+0xd8)
  control=r.ptr(r.ptr(actor+0x68)+0x40);state=weak(r.ptr(r.ptr(control+0x130)));node=r.ptr(state+0xa0)
  data,count=struct.unpack('<QI',r.read(node+0x58,12));assert count<=96
  root=0
  for i in range(count):
   owner=r.ptr(data+16*i+8)
   try:
    ref=r.ptr(owner+0x28)
    if not ref:continue
    comp=weak(ref);entity=weak(r.ptr(comp+0x60));candidate=weak(r.ptr(entity+0x80))
    if r.ptr(candidate)==g[1]+0x546f4c0:root=candidate;break
   except (OSError,ValueError):continue
  assert root,'No verified character scene root'
  out.update(node=hex(node),root=hex(root),root_vtable=hex(r.ptr(root)-g[1]))
  pending=[(root,0)];seen=set()
  while pending:
   scene,depth=pending.pop(0)
   if scene in seen:continue
   seen.add(scene);assert len(seen)<=128
   entry=dict(scene=hex(scene),depth=depth,vtable=hex(r.ptr(scene)-g[1]),components=[])
   for c in array(scene+0x210,96):
    component=dict(address=hex(c),vtable=hex(r.ptr(c)-g[1]),raw=r.read(c,256).hex())
    if component['vtable']=='0x5a33e40':
     name_reader=Reader(*g[:3])
     try:
      for offset,key in ((0xd8,'model_path'),(0xe8,'skeleton_path')):
       resource=name_reader.ptr(c+offset)
       if not resource:continue
       wrapper=name_reader.ptr(resource+0x28)
       chars,length=struct.unpack('<QI',name_reader.read(wrapper,12))
       if 0<length<256:component[key]=name_reader.read(chars,length).decode('ascii')
     except (OSError,ValueError,UnicodeError):pass
     finally:name_reader.close()
    entry['components'].append(component)
   entry['children']=[hex(c) for c in array(scene+0x230,96)]
   out['scenes'].append(entry)
   if depth<3:pending.extend((int(c,16),depth+1) for c in entry['children'])
  out['stable']=r.ptr(u+0xd8)==actor and r.ptr(state+0xa0)==node
 finally:r.close()
 return out

def main():
 g=find_game();assert g
 assert hashlib.sha256(Path(g[3]).read_bytes()).hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
 seconds=int(sys.argv[1]) if len(sys.argv)>1 else 0
 start=time.monotonic();events=[]
 while True:
  try:
   out=capture(g);out['second']=round(time.monotonic()-start,3);events.append(out)
   print(json.dumps(dict(second=out['second'],scenes=len(out['scenes']),root_vtable=out['root_vtable'])),flush=True)
  except (OSError,ValueError,AssertionError) as e:
   events.append(dict(error=str(e)));print('capture error',repr(e),flush=True)
  if time.monotonic()-start>=seconds:break
  time.sleep(.25)
 folder=ROOT/'research/hand-scenes';folder.mkdir(exist_ok=True)
 path=folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json')
 path.write_text(json.dumps(events),encoding='utf-8');print(str(path),flush=True)
if __name__=='__main__':main()
