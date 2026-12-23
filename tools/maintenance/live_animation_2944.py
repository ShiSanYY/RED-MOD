"""Read-only animation links and loaded ASI inventory; never executes game code."""
from live_2944 import *
import ctypes
from memory_readonly import snapshot, ModuleEntry, K

def main():
 game=find_game()
 if not game: raise RuntimeError('Game not running')
 pid,base,size,path=game
 assert Path(path).resolve()==NEW.resolve()
 assert sha(NEW.read_bytes())=='6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7'
 m=Reader(pid,base,size);report={'pid':pid,'access':'PROCESS_VM_READ only','modules':[],'chains':{}}
 handle=snapshot(0x18,pid);entry=ModuleEntry();entry.size=ctypes.sizeof(entry)
 try:
  ok=K.Module32FirstW(handle,ctypes.byref(entry))
  while ok:
   if entry.name.lower().endswith('.asi'):
    report['modules'].append({'name':entry.name,'path':entry.path,'base':hex(entry.base),'sha256':sha(Path(entry.path).read_bytes())})
   ok=K.Module32NextW(handle,ctypes.byref(entry))
 finally:K.CloseHandle(handle)
 try:
  world=m.ptr(base+0x6d691b0);manager=m.ptr(world+0x30);user=m.ptr(manager+0x58);actor=m.ptr(user+0xd8)
  assert m.rtti(actor)['type']=='.?AVClientChildOnlyInGameActor@pa@@'
  components=m.ptr(actor+0x68);controller=m.ptr(components+0x40)
  assert m.rtti(controller)['type']=='.?AVClientCharacterControlActorComponent@pa@@'
  def chain(name,start,offsets):
   rows=[];p=start
   try:
    for offset in offsets:
     parent=p;p=m.ptr(p+offset);rows.append({'parent':hex(parent),'offset':hex(offset),'value':hex(p)})
    report['chains'][name]={'steps':rows,'status':'read'}
    return p
   except (OSError,ValueError) as e:
    report['chains'][name]={'steps':rows,'error':str(e)}
    return None
  slot=chain('upper_slot',controller,[0xe8,0x88,0x88])
  if slot:
   for label,offset in [('base_chart',0),('mounted_chart',8)]:
    chars=chain(label,slot,[offset,0x18,0])
    if chars:
     try:report['chains'][label]['name']=m.read(chars,192).split(b'\0',1)[0].decode('ascii')
     except (OSError,ValueError,UnicodeError) as e:report['chains'][label]['error']=str(e)
   state=chain('upper_state',slot,[0x18])
   if state:
    context=chain('upper_context',state,[0x18]);config=chain('upper_config',state,[0x38])
    if context:report['state_index']=struct.unpack('<I',m.read(context+0x54,4))[0]
    if config:report['animation_pair']=struct.unpack('<HH',m.read(config+0x90,4))
  sub=chain('active_object',controller,[0x130,0,8,0x50,8])
  if sub:
   report['active_object_flag']=m.read(sub+0x15,1).hex()
   leaf=chain('upper_leaf',sub-0x28,[0x200,0x1c8,8,0x38])
   if leaf:
    report['leaf_update_target_rva']=hex(m.ptr(m.ptr(leaf)+0x38)-base)
    try:
     report['leaf_type']=m.rtti(leaf)
    except (OSError,ValueError) as e:report['leaf_error']=str(e)
  report['actor_stable']=m.ptr(user+0xd8)==actor
 finally:report['bytes_read']=m.bytes_read;m.close()
 save(OUT/'LIVE-ANIMATION.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
