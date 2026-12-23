"""Bounded PROCESS_VM_READ observation; no injection or process/file writes to game."""
from audit_update import ROOT,NEW
from prepare_simple_updates import NEW_HASH
from pathlib import Path
import sys,json,hashlib,struct,time
sys.path.insert(0,str(ROOT/'mods/无限生存与风雨项链零冷却/tools'))
from memory_readonly import find_game,Reader
def main():
 game=find_game()
 if not game:raise SystemExit('Game not running')
 pid,base,size,path=game
 assert Path(path).resolve()==NEW.resolve() and hashlib.sha256(NEW.read_bytes()).hexdigest()==NEW_HASH
 m=Reader(pid,base,size);mod=ROOT/'mods/冥想功能';out=mod/'research/update-2850'
 d=json.loads((out/'data-map.json').read_text('utf8'));mapping={int(k,16):int(v['candidates'][0],16) for k,v in d.items() if len(v['candidates'])==1}
 report={'pid':pid,'base':hex(base),'game_sha256':NEW_HASH,'access':'PROCESS_VM_READ only','samples':[]}
 try:
  for _ in range(3):
   s={};report['samples'].append(s)
   try:
    world=m.ptr(base+mapping[0x6c29760]);manager=m.ptr(world+0x30);user=m.ptr(manager+0x58);actor=m.ptr(user+0xd8);table=m.ptr(actor+0x68)
    s['actor']=hex(actor);s['actor_type']=m.rtti(actor);s['user_type']=m.rtti(user)
    s['equipment_type']=m.rtti(m.ptr(table+0x38));s['control_type']=m.rtti(m.ptr(table+0x40));s['status_type']=m.rtti(m.ptr(table+0x20))
    region=m.ptr(m.ptr(world+0xc8));s['region_type']=m.rtti(region);s['frozen']=m.read(region+0x17c,1)[0]
    key=struct.unpack('<H',m.read(region+0x2b2,2))[0];s['region_key']=key
    component=m.ptr(table+0x1a0);s['clock_component_type']=m.rtti(component);s['clock_owner_matches']=m.ptr(component+8)==actor
    registry=m.ptr(base+0x6c328b0);s['registry']=hex(registry)
    if registry:
     s['registry_count']=struct.unpack('<I',m.read(registry+8,4))[0]
     if key<s['registry_count']<=65536:
      entry=m.ptr(m.ptr(registry+0x58)+key*8);s['registry_entry']=hex(entry);s['registry_record_prefix']=m.read(entry,32).hex();s['clock_override']=m.read(entry+0x69,1)[0]
    raw=m.read(base+mapping[0x6931d48],32);s['clock_stamp']=list(struct.unpack('<5IBBHQ',raw))
    root=m.ptr(base+mapping[0x6c297b8]);service=m.ptr(root+0xb0)
    other=m.ptr(m.ptr(base+mapping[0x6c297b0])+0x28);s['menu_service_matches']=other==service
    s['menu_candidates']=[]
    for offset in range(0x890,0x921,8):
     try:
      event=m.ptr(service+offset)
      if m.ptr(event)!=base+mapping[0x5499c08]:continue
      count=struct.unpack('<I',m.read(event+0x48,4))[0]
      candidate={'offset':hex(offset),'event':hex(event),'count':count};s['menu_candidates'].append(candidate)
      if count==1:
       listeners=m.ptr(event+0x40);candidate['owner_type']=m.rtti(m.ptr(listeners));candidate['listener_rva']=hex(m.ptr(listeners+8)-base)
     except (ValueError,OSError):continue
    s['actor_stable']=m.ptr(user+0xd8)==actor;s['world_stable']=m.ptr(base+mapping[0x6c29760])==world
   except (ValueError,OSError,struct.error) as e:s['error']=str(e)
   time.sleep(.3)
  report['bytes_read']=m.bytes_read
 finally:m.close()
 (out/'live-state.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
