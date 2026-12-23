"""Read-only position/attachment snapshot for 0.2.0 failure; no target calls."""
from probe_mount import *
def main():
 g=find_game()
 if not g:raise RuntimeError('game not running')
 out={'pid':g[0],'read_only':True,'samples':[]}
 for tick in range(10):
  r=Reader(*g[:3]);row={}
  try:
   row=capture(r);p=int(row['actor'],16);row['player_root']=scene(r,int(row['root'],16));table=r.ptr(p+0x68);h=r.ptr(table+55*8);pid=int.from_bytes(r.read(h+0x1c,4),'little');row['mount_id']=hex(pid)
   manager=r.ptr(r.ptr(g[1]+0x6c2d9f0)+0x30);array=r.ptr(manager+0x128);cap=int.from_bytes(r.read(manager+0x134,4),'little');assert 0<cap<=4096
   if pid:
    for i in range(cap):
     r.bytes_read=0;a=r.ptr(array+i*8)
     if a<0x10000:continue
     try:
      if r.ptr(a)!=g[1]+0x54778f8 or int.from_bytes(r.read(a+0x60,4),'little')!=pid:continue
      c=r.ptr(r.ptr(a+0x68)+0x40);s=r.ptr(r.ptr(r.ptr(c+0x130))+8)-0x28;root=weak(r,r.ptr(s+0x60));row['horse']={'actor':hex(a),'slot':i,'root':scene(r,root),'root_header':r.read(root+0x100,512).hex()};break
     except (OSError,ValueError):continue
   row['player_root_header']=r.read(int(row['root'],16)+0x100,512).hex()
   for model in row['attachments']:
    if model['name'] in ['CD_TwoHandWeapon_Sword','CD_TwoHandWeapon_Sword_IN']:model['scene_header']=r.read(int(model['scene']['entity'],16)+0x100,512).hex()
  except (OSError,ValueError) as e:row['error']=str(e)
  finally:r.close()
  row['tick']=tick;out['samples'].append(row);time.sleep(.1)
 dest=MOD/'research/failure-0.2.0';dest.mkdir(exist_ok=True);path=dest/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-positions.json');path.write_text(json.dumps(out,indent=2),encoding='utf8');print(path)
if __name__=='__main__':main()
