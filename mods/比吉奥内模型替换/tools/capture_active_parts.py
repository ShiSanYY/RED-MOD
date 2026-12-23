"""Bounded VM_READ-only active actor attachment census. No game writes."""
import sys,json,struct,hashlib
from pathlib import Path
from datetime import datetime
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'无限生存与风雨项链零冷却/tools'))
from memory_readonly import Reader,find_game

def main():
 g=find_game();assert g,'Game is not running'
 assert hashlib.sha256(Path(g[3]).read_bytes()).hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
 r=Reader(*g[:3]);out=dict(pid=g[0],read_only=True,parts=[])
 try:
  world=r.ptr(g[1]+0x6c2d9f0);user=r.ptr(r.ptr(world+0x30)+0x58);actor=r.ptr(user+0xd8)
  control=r.ptr(r.ptr(actor+0x68)+0x40)
  assert r.rtti(control)['type']=='.?AVClientCharacterControlActorComponent@pa@@'
  state=r.ptr(r.ptr(r.ptr(control+0x130))+8)-0x28;node=r.ptr(state+0xa0)
  w=r.ptr(node+0x18);p,n=struct.unpack('<QI',r.read(w,12));assert 0<n<512
  out['appearance']=r.read(p,n).decode('ascii')
  data,count=struct.unpack('<QI',r.read(node+0x58,12));assert count<=96
  for i in range(count):
   key,owner=struct.unpack('<Q Q',r.read(data+16*i,16));entry=dict(key=hex(key),owner=hex(owner))
   try:
    wrapper=r.ptr(owner+0x40);p,n=struct.unpack('<QI',r.read(wrapper,12));assert 0<n<160
    entry['name']=r.read(p,n).decode('ascii');entry['wrapper']=hex(wrapper)
    entry['inline_name']=r.read(wrapper+0x18,96).split(b'\0',1)[0].decode('ascii',errors='replace')
    if '_hel_' in entry['name']:entry['wrapper_raw']=r.read(wrapper,96).hex()
    entry['merge_flags']=r.read(owner+0x88,3).hex()
   except (OSError,ValueError,AssertionError,UnicodeError) as e:entry['error']=str(e)
   out['parts'].append(entry)
  out['stable']=r.ptr(user+0xd8)==actor and r.ptr(state+0xa0)==node
  out['read_bytes']=r.bytes_read
 finally:r.close()
 folder=ROOT/'research/no-change-0.2.2';folder.mkdir(parents=True,exist_ok=True)
 (folder/('active-'+datetime.now().strftime('%H%M%S')+'.json')).write_text(json.dumps(out,indent=2),encoding='utf-8')
 print(json.dumps(out))
if __name__=='__main__':main()
