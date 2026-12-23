from probe_mount import *
g=find_game();folder=MOD/'research/placement-0.2.2/capture';path=folder/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-horse.jsonl');start=time.monotonic()
with path.open('x',encoding='utf8') as f:
 while time.monotonic()-start<90:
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
      row.update(horse=hex(c),slot=i,root=scene(r,root),appearance=r.read(r.ptr(r.ptr(r.ptr(control+0x40)+0x38)),160).split(b'\0')[0].decode('ascii'));break
     except OSError:continue
  except (OSError,ValueError) as e:row['error']=str(e)
  finally:r.close()
  f.write(json.dumps(row)+'\n');f.flush();time.sleep(.05)
print('HORSE_CAPTURE_COMPLETE',path,flush=True)
