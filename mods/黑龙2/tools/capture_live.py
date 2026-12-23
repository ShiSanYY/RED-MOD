"""Bounded VM_READ capture. Does not execute functions in the game."""
from pathlib import Path
import sys,struct,json,hashlib,datetime
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(MOD/'tools/dependencies'))
import process_readonly as live
import pefile
OUT=MOD/'research/live-2976';OUT.mkdir(parents=True,exist_ok=True)
pid=live.process_id();modules=live.modules(pid);game=next(m for m in modules if m['name'].lower()=='crimsondesert.exe')
raw=Path(game['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()=='57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
pe=pefile.PE(data=raw,fast_load=True);base=game['base'];handle=live.K.OpenProcess(0x10,False,pid)
assert handle
report={'pid':pid,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'game_sha256':hashlib.sha256(raw).hexdigest(),'access':'PROCESS_VM_READ only','asi':[]}
def read(a,n):return live.read(handle,a,n)
def u64(a):return struct.unpack('<Q',read(a,8))[0]
def u32(a):return struct.unpack('<I',read(a,4))[0]
def typ(a):
 try:
  vt=u64(a);col=u64(vt-8);rva=u32(col+12)
  return read(base+rva+16,96).split(b'\0')[0].decode('ascii','replace')
 except Exception:return None
def describe(a):return {'address':hex(a),'type':typ(a)}
try:
 for m in modules:
  if m['name'].lower().endswith('.asi'):report['asi'].append({**m,'sha256':hashlib.sha256(Path(m['path']).read_bytes()).hexdigest()})
 world=u64(base+0x6d69190);manager=u64(world+0x30);user=u64(manager+0x58);player=u64(user+0xd8)
 assert typ(manager)=='.?AVClientActorManager@pa@@' and typ(player)=='.?AVClientChildOnlyInGameActor@pa@@'
 table=u64(player+0x68);clan=u64(table+0x110);assert typ(clan)=='.?AVClientMercenaryClanActorComponent@pa@@' and u64(clan+8)==player
 report['player']=describe(player);report['clan']=describe(clan);components=[]
 for i in range(80):
  a=u64(table+8*i)
  if a>0x10000:components.append({'slot':i,**describe(a)})
 report['components']=components
 records=u64(clan+0x18);count=u32(clan+0x20);assert count<=128
 report['mercenaries']=[]
 for i in range(count):
  a=u64(records+8*i);blob=read(a,0x168);(OUT/f'{pid}-mercenary-{i}.bin').write_bytes(blob)
  report['mercenaries'].append({'index':i,**describe(a),'field20':blob[0x20:0x28].hex(),'instance':struct.unpack_from('<Q',blob,0x28)[0],'actor_id':struct.unpack_from('<I',blob,0x50)[0],'deployed_slot':struct.unpack_from('<H',blob,0x148)[0],'sha256':hashlib.sha256(blob).hexdigest()})
 assert u64(user+0xd8)==player and u64(clan+0x18)==records and u32(clan+0x20)==count
 report['world']=describe(world);report['user']=describe(user)
 char_table=u64(base+0x6d69a48);char_defs=u64(char_table+0x58);assert u32(char_table+8)<=10000
 report['character_table']={'address':hex(char_table),'count':u32(char_table+8),'records':[]}
 for row in report['mercenaries']:
  idx=int.from_bytes(bytes.fromhex(row['field20'])[:2],'little');a=u64(char_defs+8*idx)
  if a:
   key=u32(a);namep=u64(u64(a+8));name=read(namep,100).split(b'\0')[0].decode('utf8','replace')
   row['character_key']=key;row['character_name']=name
 for address,label in ((world,'world'),(user,'user'),(player,'player')):
  found=[]
  for off in range(0,0x400,8):
   try:
    obj=u64(address+off)
    if 0x10000<=obj<0x800000000000:
     name=typ(obj)
     if name and name.startswith('.?AV'):found.append({'offset':hex(off),**describe(obj)})
   except Exception:pass
  report[label+'_pointers']=found
 report['protected_functions']=[]
 for rva in (0x214e7a0,0x2b9a390,0x2b979f0,0x2b98d10,0x2b98830,0x1982930,0x1982a10,0x19830d0,0x18b4680,0x1a63b60,0x1a63990):
  blob=read(base+rva,256);target=live.jump_target(handle,base+rva,blob)
  row={'rva':hex(rva),'target':hex(target-base) if target else None,'disk_sha256':hashlib.sha256(pe.get_data(rva,256)).hexdigest(),'live_sha256':hashlib.sha256(blob).hexdigest()}
  (OUT/f'{pid}-code-{rva:x}.bin').write_bytes(blob)
  if target and live.owner(target,modules)=='CrimsonDesert.exe':
   code=read(target,16384);(OUT/f'{pid}-code-target-{rva:x}.bin').write_bytes(code);row['target_size']=len(code);row['target_sha256']=hashlib.sha256(code).hexdigest()
  report['protected_functions'].append(row)
 static=json.loads(Path('research/update-2976/HOOK-OVERLAP.json').read_text('utf8'))['resolved_hooks']
 static.extend([{'mod':'提灯回腰','rva':'0xfecf83f','audit_bytes':16},{'mod':'FanZhao','rva':'0x360be0','audit_bytes':16}])
 report['hooks']=[]
 for row in static:
  rva=int(row['rva'],16);n=row.get('audit_bytes',row.get('covered_bytes',16));blob=read(base+rva,max(16,n));original=pe.get_data(rva,max(16,n));target=live.jump_target(handle,base+rva,blob)
  report['hooks'].append({**row,'modified':blob[:n]!=original[:n],'live':blob.hex(),'original':original.hex(),'jump_owner':live.owner(target,modules) if target else None})
except Exception as e:report['capture_error']=repr(e)
finally:live.K.CloseHandle(handle)
(OUT/f'{pid}-SNAPSHOT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({k:v for k,v in report.items() if k not in ('components','hooks')},ensure_ascii=False))
