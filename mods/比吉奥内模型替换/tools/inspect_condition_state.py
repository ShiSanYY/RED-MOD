"""Read-only bounded condition loader header inspection."""
import sys,struct,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game
g=find_game();assert g;r=Reader(*g[:3]);out={}
try:
 out['evaluate_code']=r.read(g[1]+0x2bce2d0,512).hex();p=r.ptr(g[1]+0x6b53058);out['root']=hex(p);b=r.read(p,512);out['header']=b.hex()
 out['tables']={}
 for off in [0xb0,0xd0]:
  count=struct.unpack('<I',r.read(p+off+4,4))[0];arr=r.ptr(p+off+0x18);assert count<256;rows=[]
  for i in range(count):
   entry=r.ptr(arr+8*i)
   if not entry:continue
   raw=r.read(entry,80);k=struct.unpack_from('<Q',raw,8)[0]
   try:name=r.read(k+0x18,96).split(b'\0')[0].decode('ascii')
   except (ValueError,OSError,UnicodeError):continue
   if name.startswith('BJAN') or 'bjan' in name or '0354' in name:
    value=struct.unpack_from('<Q',raw,16)[0];row=dict(name=name,entry=hex(entry),raw=raw.hex(),value=hex(value))
    try:row['value_raw']=r.read(value,192).hex()
    except (ValueError,OSError):pass
    if name.startswith('BJAN'):
     ap=struct.unpack_from('<Q',raw,0x28)[0];row['members']=[]
     for bi in range(8):
      slot=r.read(ap+32*bi,32);sp=struct.unpack_from('<Q',slot,24)[0]
      if sp<0x10000:continue
      try:row['members'].append(r.read(r.ptr(r.ptr(sp)),96).split(b'\0')[0].decode('ascii'))
      except (ValueError,OSError,UnicodeError):pass
    if name=='bjan_player_marker':
     arr2=r.ptr(value+0x20);count2=struct.unpack('<I',r.read(value+0x28,4))[0];row['branches']=[]
     for j in range(min(count2,3)):
      q=r.ptr(arr2+j*8);bb=r.read(q,128);row['branches'].append(dict(ptr=hex(q),raw=bb.hex(),vtable=r.read(struct.unpack_from('<Q',bb)[0],64).hex()))
    rows.append(row)
  out['tables'][hex(off)]=rows
 print(json.dumps(out))
finally:r.close()
folder=ROOT/'research/no-change-0.2.3';folder.mkdir(exist_ok=True);(folder/'condition-header.json').write_text(json.dumps(out))
