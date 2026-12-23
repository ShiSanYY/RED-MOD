from probe_mount import *
g=find_game();r=Reader(*g[:3]);out={'pid':g[0],'read_only':True,'tables':[]}
try:
 manager=r.ptr(r.ptr(g[1]+0x6c2d9f0)+0x30);player=r.ptr(r.ptr(manager+0x58)+0xd8);h=r.ptr(r.ptr(player+0x68)+55*8);pid=int.from_bytes(r.read(h+0x1c,4),'little');array=r.ptr(manager+0x128);cap=int.from_bytes(r.read(manager+0x134,4),'little');assert 0<cap<=4096
 horse=next(a for i in range(cap) if (a:=r.ptr(array+i*8))>0x10000 and r.ptr(a)==g[1]+0x54778f8 and int.from_bytes(r.read(a+0x60,4),'little')==pid)
 control=r.ptr(r.ptr(horse+0x68)+0x40);state=r.ptr(r.ptr(r.ptr(control+0x130))+8)-0x28;root=weak(r,r.ptr(state+0x60));cache=r.ptr(root+0x110);tables=r.ptr(cache+0x20);count=int.from_bytes(r.read(cache+0x28,4),'little');assert 0<count<=64
 out.update(horse=hex(horse),state=hex(state),root=scene(r,root),cache=hex(cache),cache_header=r.read(cache,64).hex())
 for i in range(count):
  table=r.ptr(tables+i*8);rows=r.ptr(table);n=int.from_bytes(r.read(table+8,4),'little');assert n<=4096
  entries=[]
  for j in range(n):
   r.bytes_read=0;bone,owner=struct.unpack('<QQ',r.read(rows+j*16,16));key=int.from_bytes(r.read(owner+0x28,4),'little')
   entry={'owner':hex(owner),'bone':hex(bone),'key':key,'name':name(r,key),'bone_header':r.read(bone,128).hex()}
   if j==0:entry.update(owner_vtable=hex(r.ptr(owner)-g[1]),callback=hex(r.ptr(r.ptr(owner)+0x2b0)-g[1]),owner_header=r.read(owner,512).hex())
   entries.append(entry)
  out['tables'].append({'table':hex(table),'rows':hex(rows),'entries':entries})
finally:r.close()
p=MOD/'research/bone-follow-0.2.4/BONE-TABLES.json';p.write_text(json.dumps(out,indent=2));print(json.dumps({'path':str(p),'tables':[[x['name'] for x in t['entries']] for t in out['tables']]}))
