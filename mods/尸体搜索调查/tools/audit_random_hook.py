"""Read-only current-build collision and live byte audit before selecting random leaf hook."""
from pathlib import Path
import sys,json,hashlib,struct,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[3];MOD=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/maintenance'))
import live_conflict_audit as live
import pefile,capstone
exe=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe');raw=exe.read_bytes()
if hashlib.sha256(raw).hexdigest()!='57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7':raise ValueError('Wrong host')
pe=pefile.PE(data=raw,fast_load=True);rva=0x360be0;expected=pe.get_data(rva,32)
ledger=json.loads((ROOT/'research/update-2976/HOOK-OVERLAP.json').read_text('utf8'))['resolved_hooks']
extra=json.loads((ROOT/'mods/提灯按需显示/research/update-2976/socket-fix-1.0.10/VERIFICATION.json').read_text('utf8'))['new_hook']
if not any(h['rva']==extra['rva'] for h in ledger):ledger.append(extra)
for slot in (0x5670068,0x5674f18):
 ledger.append({'mod':'寻路0.2.2','rva':hex(slot),'covered_bytes':8,'type':'vtable slot'})
overlap=[h for h in ledger if int(h['rva'],16)<rva+16 and int(h['rva'],16)+h['covered_bytes']>rva]
if overlap:raise ValueError('Known hook overlap')
pid=live.process_id();modules=live.modules(pid);host=next(m for m in modules if m['name'].lower()=='crimsondesert.exe')
h=live.K.OpenProcess(0x410,False,pid)
if not h:raise OSError('Read-only process open failed')
try:
 actual=live.read(h,host['base']+rva,32)
 installed_self=None
 if actual!=expected:
  # Read-only recognition of the exact previously delivered callback. This
  # does not relax the ASI startup byte guard or permit hot replacement.
  prior=next((m for m in modules if m['name']=='FanZhao.asi'),None)
  accepted={'9960caf7cce9f17ccd0100cc243fe7f58ada296bdc713a70fd156ac6d42a3240':'0.2.0','e6f8da3a9047806169032cadf689ce3719b171aa5f4e0a719a1c4cb28ba4bc13':'0.2.1','e13190bf05598ed877ce186cb3f7bea362b9bd7b56c1b5642ae5294f91b731bf':'0.2.2','4dd39cf5e25a4b9950a8bb64d93fe25841682476af9569d3788888b294ae23f8':'0.2.3'}
  digest=hashlib.sha256(Path(prior['path']).read_bytes()).hexdigest() if prior else ''
  if digest not in accepted:raise ValueError('Unknown modified entry')
  target=live.jump_target(h,host['base']+rva,actual)
  chain=[]
  for _ in range(3):
   if target and live.owner(target,modules)=='FanZhao.asi':break
   if not target:raise ValueError('Unknown own-hook chain')
   code=live.read(h,target,16);chain.append({'address':hex(target),'bytes':code.hex()});target=live.jump_target(h,target,code)
  if not target or live.owner(target,modules)!='FanZhao.asi' or actual[5:]!=expected[5:]:raise ValueError('Own-hook callback or covered bytes mismatch')
  callback=target-prior['base'];oldpe=pefile.PE(prior['path'])
  if live.read(h,target,64)!=oldpe.get_data(callback,64):raise ValueError('Installed callback modified')
  installed_self={'version':accepted[digest],'sha256':digest,'callback_rva':hex(callback),'entry':actual.hex(),'chain':chain,'hot_replacement':False}
 rows=[]
 for old in ledger:
  addr=host['base']+int(old['rva'],16);code=live.read(h,addr,max(16,old['covered_bytes']))
  target=struct.unpack_from('<Q',code)[0] if old['type']=='vtable slot' else live.jump_target(h,addr,code)
  rows.append({**old,'live_bytes':code.hex(),'jump_target':hex(target) if target else None,'owner':live.owner(target,modules) if target else None})
 native={}
 for entry in (0x143b260,0x143b2c0,0x1439060,0x27745f0):
  assert not any(int(row['rva'],16)<entry+32 and int(row['rva'],16)+row['covered_bytes']>entry for row in ledger)
  data=live.read(h,host['base']+entry,32);assert data==pe.get_data(entry,32)
  native[hex(entry)]=data.hex()
 delivered={}
 for zpath in (ROOT/'安装包').glob('*.zip'):
  with zipfile.ZipFile(zpath) as z:
   for name in z.namelist():
    if name.lower().endswith('.asi'):delivered[Path(name).name]=hashlib.sha256(z.read(name)).hexdigest()
 diagnostics=[];md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);md.detail=True
 for module in modules:
  if not module['name'].lower().endswith('.asi'):continue
  dll=Path(module['path']);digest=hashlib.sha256(dll.read_bytes()).hexdigest();dllpe=pefile.PE(str(dll));values={}
  for export in getattr(dllpe,'DIRECTORY_ENTRY_EXPORT',type('Empty',(),{'symbols':[]})()).symbols:
   if not export.name:continue
   code=dllpe.get_data(export.address,48);ins=[]
   for instruction in md.disasm(code,export.address):
    ins.append(instruction)
    if instruction.mnemonic=='ret':break
   body=ins
   if len(ins)>=5 and [(i.mnemonic,i.op_str) for i in ins[:2]]==[('push','rbp'),('mov','rbp, rsp')] and (ins[-2].mnemonic,ins[-2].op_str)==('pop','rbp'):
    body=ins[2:-2]+ins[-1:]
   if not ins or ins[-1].mnemonic!='ret' or any(i.mnemonic not in ('mov','movzx','ret','nop') for i in body):continue
   reads=[(i.address+i.size+i.operands[1].mem.disp,i.operands[1].size) for i in ins if i.mnemonic in ('mov','movzx') and len(i.operands)==2 and i.operands[1].type==capstone.CS_OP_MEM and i.operands[1].mem.base==capstone.x86_const.X86_REG_RIP]
   if len(reads)!=1:continue
   off,n=reads[0];length=ins[-1].address+ins[-1].size-export.address
   if n not in (1,2,4,8) or not 0<off<dllpe.OPTIONAL_HEADER.SizeOfImage:continue
   assert live.read(h,module['base']+export.address,length)==code[:length]
   values[export.name.decode()]=int.from_bytes(live.read(h,module['base']+off,n),'little')
  diagnostics.append({'module':module['name'],'sha256':digest,'matches_current_delivery':delivered.get(module['name'])==digest,'readonly_getters':values})
finally:live.K.CloseHandle(h)
out={'pid':pid,'game_build':2976,'candidate_rva':hex(rva),'max_overwrite_bytes':16,'entry_hex':expected.hex(),'installed_self':installed_self,
 'known_overlap':overlap,'checked_existing_hooks':rows,'native_request_entries':native,'initialization_diagnostics':diagnostics,'loaded_asi':[{'name':m['name'],'path':m['path'],'sha256':hashlib.sha256(Path(m['path']).read_bytes()).hexdigest()} for m in modules if m['name'].lower().endswith('.asi')],
 'compatibility':'Distinct entry from alert 0x242d370; normal leaf calls must be forwarded once with seven native arguments. No shared-entry chain added. Loaded versions and read-only getter values are recorded above; gameplay acceptance is tracked separately.',
 'process_written':False}
(MOD/'research/RANDOM-HOOK-AUDIT.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'pid':pid,'checked_hooks':len(rows),'candidate_original_bytes':actual==expected,'known_installed_self':installed_self,'overlap':overlap,'diagnostics':diagnostics}))
