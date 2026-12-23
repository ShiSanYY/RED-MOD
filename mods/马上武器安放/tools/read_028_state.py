from probe_mount import *
import pefile,struct
sys.path.insert(0,str(ROOT/'tools/maintenance'));import live_conflict_audit as audit
O=MOD/'research/fade-failure-0.2.8';O.mkdir(exist_ok=True)
g=find_game();r=Reader(*g[:3]);e=capture(r,False)
try:
 c=int(e['control'],16);sub=r.ptr(r.ptr(r.ptr(c+0x130))+8);recv=weak(r,r.ptr(sub+0x50));player=r.ptr(recv+0x200);holder=r.ptr(r.ptr(player+0x1c8)+8)
 e['holder']={'address':hex(holder),'vt':hex(r.ptr(holder)-g[1]),'raw':r.read(holder,0xc0).hex(),'branches':[]}
 for attachment in e['attachments']:
  if attachment.get('component'):
   mesh=int(attachment['component'],16);attachment['flags_1a']=r.read(mesh+0x1a,1)[0];attachment['mesh_200']=r.read(mesh,512).hex()
 for off in (0x38,0x40):
  try:
   child=r.ptr(holder+off);leaf=r.ptr(child+0x98) if r.ptr(child)==g[1]+0x5a49de0 else child
   resource=r.ptr(leaf+0x68);wrapper=r.ptr(resource+0x18);chars=r.ptr(wrapper)
   e['holder']['branches'].append({'offset':hex(off),'child_vt':hex(r.ptr(child)-g[1]),'leaf_vt':hex(r.ptr(leaf)-g[1]),'name':r.read(chars,192).split(b'\0')[0].decode(),'raw':r.read(leaf+0x50,0xc2).hex()})
  except (OSError,ValueError) as err:e['holder']['branches'].append({'offset':hex(off),'error':str(err)})
 p=MOD/'build/0.2.7/MaShangWuQiAnFang.asi';pe=pefile.PE(str(p),fast_load=True);data=p.read_bytes()
 ptr=pe.FILE_HEADER.PointerToSymbolTable;n=pe.FILE_HEADER.NumberOfSymbols;syms=[];i=0
 loaded=next(x for x in audit.modules(g[0]) if x['name']=='MaShangWuQiAnFang.asi')
 while ptr and i<n:
  at=ptr+i*18;name,value,section,typ,storage,aux=struct.unpack_from('<8sIhHBB',data,at)
  if name[:4]==b'\0'*4:
   offset=struct.unpack_from('<I',name,4)[0];name=data[ptr+n*18+offset:].split(b'\0')[0]
  else:name=name.rstrip(b'\0')
  if any(x in name for x in (b'draw_fade',b'fade_fault',b'observed_models')) and section>0:
   address=loaded['base']+pe.sections[section-1].VirtualAddress+value
   syms.append({'name':name.decode(),'rva':hex(address-loaded['base']),'raw':r.read(address,512).hex()})
  i+=1+aux
 for symbol in json.loads((O/'PDB-SYMBOLS.json').read_text()):
  address=loaded['base']+pe.sections[symbol['section']-1].VirtualAddress+symbol['offset']
  syms.append({**symbol,'address':hex(address),'raw':r.read(address,512).hex()})
 e['symbols']=syms;e['pid']=g[0];e['module']=loaded
finally:r.close()
(O/'LIVE-STATE.json').write_text(json.dumps(e,indent=2),encoding='utf8')
print(json.dumps({'sword':[a for a in e['attachments'] if a['name']=='CD_TwoHandWeapon_Sword'],'holder':e['holder'],'symbols':syms},indent=2))
