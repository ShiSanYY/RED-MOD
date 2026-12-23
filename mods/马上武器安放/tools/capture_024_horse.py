from probe_mount import *

def details(r,root):
 r.bytes_read=0;u=lambda a,n:int.from_bytes(r.read(a,n),'little')
 cache=r.ptr(root+0x110);table=r.ptr(r.ptr(cache+0x20));rows=r.ptr(table);count=u(table+8,4);assert 0<count<=512
 result={}
 for j in range(count):
  r.bytes_read=0;mesh,desc=struct.unpack('<QQ',r.read(rows+j*16,16))
  if r.ptr(desc)!=r.base+0x5a2a530 or u(desc+0x58,4)!=46:continue
  if name(r,u(desc+0x28,4))!='Bip01 Spine3':continue
  anim=r.ptr(mesh+0xa8);active=u(anim+0x28,1);assert active<2
  buf=r.ptr(anim+0x18+active*8);skel=r.ptr(buf+0x68);lod=u(r.ptr(r.ptr(anim+0x178)+0x1c0)+0xec,1);assert lod<8
  mapped=u(r.ptr(skel+0x68+lod*8)+92,2);assert mapped<512
  matrix=r.ptr(r.ptr(anim+0x90))+mapped*64
  result={'mesh':hex(mesh),'descriptor':hex(desc),'lod':lod,'flags':u(mesh+0x190,1),'index':46,'mapped':mapped,'matrix':struct.unpack('<16f',r.read(matrix,64))};break
 parents=[];current=root;seen=set()
 for depth in range(8):
  r.bytes_read=0
  if current in seen:break
  seen.add(current);ref=r.ptr(current+0x80)
  if not ref:break
  current=weak(r,ref);parents.append(scene(r,current))
 result['parents']=parents;return result

g=find_game();folder=MOD/'research/bone-follow-0.2.4/capture';path=folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-horse.jsonl');start=time.monotonic()
with path.open('x',encoding='utf8') as f:
 while time.monotonic()-start<45:
  row={'utc':datetime.now(timezone.utc).isoformat(),'pid':g[0]};r=Reader(*g[:3])
  try:
   m=r.ptr(r.ptr(g[1]+0x6c2d9f0)+0x30);p=r.ptr(r.ptr(m+0x58)+0xd8);h=r.ptr(r.ptr(p+0x68)+55*8);id=int.from_bytes(r.read(h+0x1c,4),'little');row['parent_id']=hex(id)
   if id:
    a=r.ptr(m+0x128);cap=int.from_bytes(r.read(m+0x134,4),'little')
    if not 0<cap<=4096:raise ValueError('capacity')
    for i in range(cap):
     r.bytes_read=0;c=r.ptr(a+i*8)
     if c<0x10000:continue
     try:
      if r.ptr(c)!=g[1]+0x54778f8 or int.from_bytes(r.read(c+0x60,4),'little')!=id:continue
      control=r.ptr(r.ptr(c+0x68)+0x40);state=r.ptr(r.ptr(r.ptr(control+0x130))+8)-0x28;root=weak(r,r.ptr(state+0x60))
      row.update(horse=hex(c),slot=i,root=scene(r,root),appearance=r.read(r.ptr(r.ptr(r.ptr(control+0x40)+0x38)),160).split(b'\0')[0].decode('ascii'));row['bone_and_parents']=details(r,root);break
     except OSError:continue
  except (OSError,ValueError) as e:row['error']=str(e)
  finally:r.close()
  f.write(json.dumps(row)+'\n');f.flush();time.sleep(.05)
print('HORSE_CAPTURE_COMPLETE',path,flush=True)
