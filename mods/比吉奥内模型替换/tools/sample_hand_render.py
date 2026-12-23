"""Bounded VM_READ-only capture of realized temporary appearance records."""
import sys,struct,json,hashlib,time,re
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game

def main():
 g=find_game();assert g
 assert hashlib.sha256(Path(g[3]).read_bytes()).hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
 r=Reader(*g[:3]);out=dict(pid=g[0],read_only=True,records=[])
 def name(w):
  try:
   p,n=struct.unpack('<QI',r.read(w,12))
   if 0<n<200:return r.read(p,n).decode('ascii')
  except (OSError,ValueError,UnicodeError):pass
  return ''
 try:
  world=r.ptr(g[1]+0x6c2d9f0);u=r.ptr(r.ptr(world+0x30)+0x58);actor=r.ptr(u+0xd8)
  control=r.ptr(r.ptr(actor+0x68)+0x40);state=r.ptr(r.ptr(r.ptr(control+0x130))+8)-0x28;node=r.ptr(state+0xa0)
  out['node']=hex(node)
  data,count=struct.unpack('<QI',r.read(node+0x190,12));assert count<=128
  out['temporary_count']=count
  for i in range(count):
   raw=r.read(data+i*0x78,0x78);source,target=struct.unpack_from('<QQ',raw)
   out['records'].append(dict(source=name(source),realized=name(target),raw=raw.hex()))
  out['object_graph']=[]
  queue=[]
  for record in out['records']:
   raw=bytes.fromhex(record['raw'])
   for offset in (0x60,0x68):
    ptr=struct.unpack_from('<Q',raw,offset)[0]
    if ptr:queue.append((ptr,0,hex(offset)))
  for record in out['records']:
   owner=struct.unpack_from('<Q',bytes.fromhex(record['raw']),0x60)[0]
   try:
    ref=r.ptr(owner+0x28);comp=r.ptr(ref+8)-0x28
    queue.insert(0,(comp,0,'component'))
    queue.insert(0,(r.ptr(comp+0xb8),0,'render'))
   except (OSError,ValueError):pass
  seen=set()
  while queue and len(seen)<160:
   ptr,depth,trail=queue.pop(0)
   if ptr in seen:continue
   seen.add(ptr)
   try:block=r.read(ptr,256)
   except (OSError,ValueError):continue
   strings=[m.group().decode('ascii') for m in re.finditer(rb'[a-zA-Z_][a-zA-Z0-9_./-]{7,}',block)]
   out['object_graph'].append(dict(address=hex(ptr),depth=depth,trail=trail,raw=block.hex(),strings=strings))
   if depth<4:
    for offset in range(0,256,8):
     value=struct.unpack_from('<Q',block,offset)[0]
     if 0x200000000<value<0x800000000000 and value%8==0:queue.append((value,depth+1,trail+'+'+hex(offset)))
  out['stable']=r.ptr(u+0xd8)==actor and r.ptr(state+0xa0)==node and r.ptr(node+0x190)==data
 finally:r.close()
 path=ROOT/'research/animation-0.6.3'/('hand-render-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
 path.write_text(json.dumps(out,indent=2),encoding='utf-8');print(json.dumps({'pid':g[0],'count':count,'graph_nodes':len(out['object_graph'])}),flush=True)
if __name__=='__main__':
 for sample in range(45):
  main()
  time.sleep(.5)
