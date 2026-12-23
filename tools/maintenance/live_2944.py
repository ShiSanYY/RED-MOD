"""Bounded read-only current-build actor layout survey, with no game calls or writes."""
from audit_2944 import *
sys.path.insert(0,str(ROOT/'mods/无限生存与风雨项链零冷却/tools'))
from memory_readonly import find_game,Reader
def main():
 game=find_game()
 if not game:
  save(OUT/'LIVE-STATE.json',{'status':'game not running','access':'PROCESS_VM_READ only'});print('Game not running');return
 pid,base,size,path=game
 assert Path(path).resolve()==NEW.resolve() and sha(NEW.read_bytes())=='6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7'
 data=json.loads((OUT/'data-map.json').read_text('utf8'));worldrva=int(data['0x6c2d9f0']['candidates'][0],16)
 m=Reader(pid,base,size);report={'pid':pid,'base':hex(base),'access':'PROCESS_VM_READ only','world_rva':hex(worldrva),'components':[]}
 try:
  world=m.ptr(base+worldrva);report['world']=hex(world)
  manager=m.ptr(world+0x30);report['manager']=hex(manager);report['manager_type']=m.rtti(manager)
  user=m.ptr(manager+0x58);report['user']=hex(user);report['user_type']=m.rtti(user)
  candidates=[]
  for offset in range(0x80,0x180,8):
   try:
    p=m.ptr(user+offset)
    if p<0x10000:continue
    kind=m.rtti(p)
    candidates.append({'offset':hex(offset),'address':hex(p),'rtti':kind})
   except (ValueError,OSError,UnicodeError):pass
  report['user_pointers']=candidates
  actors=[r for r in candidates if r['rtti']['type']=='.?AVClientChildOnlyInGameActor@pa@@']
  if len({r['address'] for r in actors})!=1:raise ValueError('Expected one controlled-actor identity; scene/layout not yet verified')
  selected=next((r for r in actors if r['offset']=='0xd8'),actors[0])
  actor_offset=int(selected['offset'],16);actor=int(selected['address'],16)
  report['actor_offset']=hex(actor_offset);report['actor']=hex(actor);report['actor_type']=m.rtti(actor)
  tables=[]
  for offset in (0x60,0x68):
   try:
    table=m.ptr(actor+offset);components=[]
    for slot,ptr in enumerate(struct.unpack('<64Q',m.read(table,512))):
     if ptr<0x10000:continue
     try:
      kind=m.rtti(ptr);owner=m.ptr(ptr+8)
      components.append({'slot':slot,'offset':hex(slot*8),'address':hex(ptr),'owner_matches':owner==actor,'rtti':kind})
     except (ValueError,OSError,UnicodeError):pass
    tables.append({'actor_offset':hex(offset),'table':hex(table),'components':components})
   except (ValueError,OSError) as e:tables.append({'actor_offset':hex(offset),'error':str(e)})
  report['tables']=tables;report['actor_stable']=m.ptr(user+actor_offset)==actor;report['status']='survey completed; offsets require review'
 except (ValueError,OSError,UnicodeError) as e:report['status']='scene or pointer chain unavailable';report['error']=str(e)
 finally:report['bytes_read']=m.bytes_read;m.close()
 save(OUT/'LIVE-STATE.json',report);save(OUT/f'LIVE-{pid}.json',report)
 print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
