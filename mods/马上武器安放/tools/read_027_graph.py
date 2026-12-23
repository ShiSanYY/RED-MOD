from probe_mount import *
import json,struct
g=find_game();assert g
r=Reader(*g[:3]);out={'pid':g[0],'read_only':True}
try:
 e=capture(r,False);control=int(e['control'],16)
 substate=r.ptr(r.ptr(r.ptr(control+0x130))+8);receiver=weak(r,r.ptr(substate+0x50));player=r.ptr(receiver+0x200)
 indirect=r.ptr(player+0x1c8);holder=r.ptr(indirect+8)
 out.update(player=hex(player),player_bytes=(r.read(player,0x180)+r.read(player+0x180,0x180)).hex(),indirect=r.read(indirect,64).hex(),holder=hex(holder),holder_bytes=r.read(holder,0x180).hex())
 nodes=[];seen=set()
 def visit(addr,depth):
  if addr in seen or depth>3 or len(nodes)>=24:return
  seen.add(addr)
  try:
   vt=r.ptr(addr);data=r.read(addr,0x180);row={'address':hex(addr),'vtable_rva':hex(vt-g[1]),'data':data.hex()};nodes.append(row)
   query=r.ptr(vt+0x38)-g[1];row['query_rva']=hex(query)
   if query in (0x2d94fc0,0x2d9ad90):
    for off in (0x18,0x28,0x38,0x98,0xa0):
     ptr=struct.unpack_from('<Q',data,off)[0]
     if 0x10000<ptr<0x800000000000:visit(ptr,depth+1)
  except (OSError,ValueError):pass
 for off in range(0,0xa0,8):
  ptr=r.ptr(holder+off)
  if 0x10000<ptr<0x800000000000:visit(ptr,0)
 out['nodes']=nodes
finally:r.close()
p=MOD/'research/fade-blend-0.2.7/LIVE-GRAPH.json';p.write_text(json.dumps(out,indent=2),encoding='utf8')
print([(n['address'],n['vtable_rva'],n.get('query_rva')) for n in nodes])
