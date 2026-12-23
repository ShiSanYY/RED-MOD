"""Read-only bounded capture of native bone matrix inputs; never calls target code."""
from probe_mount import *
g=find_game();r=Reader(*g[:3]);u=lambda a,n:int.from_bytes(r.read(a,n),'little')
catalog=json.loads((MOD/'research/bone-follow-0.2.4/BONE-TABLES.json').read_text())
assert g[0]==catalog['pid']
entries=[e for e in catalog['tables'][0]['entries'] if e['name'] in ('Bip01 Spine2','Bip01 Spine3','Bip01 L Shoulder')]
out={'pid':g[0],'read_only':True,'samples':[]}
try:
 for tick in range(60):
  sample=[]
  for e in entries:
   r.bytes_read=0;mesh=int(e['bone'],16);desc=int(e['owner'],16);index=u(desc+0x58,4)
   anim=r.ptr(mesh+0xa8);active=u(anim+0x28,1);assert active<2
   buf=r.ptr(anim+0x18+active*8);skeleton=r.ptr(buf+0x68)
   lod=u(r.ptr(r.ptr(anim+0x178)+0x1c0)+0xec,1);assert lod<8
   mapping=r.ptr(skeleton+0x68+lod*8);mapped=u(mapping+index*2,2)
   matrices=r.ptr(r.ptr(anim+0x90));mat=struct.unpack('<16f',r.read(matrices+mapped*64,64))
   sample.append({'name':e['name'],'index':index,'mesh_entity':hex(weak(r,r.ptr(mesh+0x60))),
    'flags':u(mesh+0x190,1),'lod':lod,'mapped':mapped,'matrix':mat,
    'mesh_local':struct.unpack('<10f',r.read(mesh+0x80,40))})
  out['samples'].append(sample);time.sleep(.1)
finally:r.close()
p=MOD/'research/bone-follow-0.2.4/MOTION.json';p.write_text(json.dumps(out,indent=2))
print(json.dumps({'first':out['samples'][0],'last':out['samples'][-1],'path':str(p)}))
