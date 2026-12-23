from probe_mount import *
g=find_game();r=Reader(*g[:3]);out={'pid':g[0],'read_only':True,'chain':[]}
try:
 manager=r.ptr(r.ptr(g[1]+0x6c2d9f0)+0x30);player=r.ptr(r.ptr(manager+0x58)+0xd8);h=r.ptr(r.ptr(player+0x68)+55*8);pid=int.from_bytes(r.read(h+0x1c,4),'little');array=r.ptr(manager+0x128);cap=int.from_bytes(r.read(manager+0x134,4),'little');assert 0<cap<=4096
 horse=next(a for i in range(cap) if (a:=r.ptr(array+i*8))>0x10000 and r.ptr(a)==g[1]+0x54778f8 and int.from_bytes(r.read(a+0x60,4),'little')==pid)
 control=r.ptr(r.ptr(horse+0x68)+0x40);state=r.ptr(r.ptr(r.ptr(control+0x130))+8)-0x28;node=weak(r,r.ptr(state+0x60));seen=set()
 for depth in range(8):
  assert node not in seen;seen.add(node);s=scene(r,node);s['rtti']=r.rtti(node);s['header']=r.read(node+0x180,240).hex();out['chain'].append(s)
  if s['parent_ref']=='0x0':break
  node=int(s['parent'],16)
finally:r.close()
p=MOD/'research/placement-0.2.2/OBSTACLE-CHAIN.json';p.write_text(json.dumps(out,indent=2));print(json.dumps({**out,'chain':[{k:v for k,v in x.items() if k!='header'} for x in out['chain']]}))
