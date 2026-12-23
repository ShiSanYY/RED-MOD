"""Read-only release/hash/hook-page audit. Never executes code inside the game."""
from pathlib import Path
import sys, json, hashlib, zipfile, ctypes as c
from collections import defaultdict
from datetime import datetime
ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'mods/无限生存与风雨项链零冷却/tools'))
from memory_readonly import K, w, ModuleEntry, snapshot, find_game, Reader
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
specs=[
 ('滑翔弓模型闪现修复','GongMoXingXiuFu',[0xa55e89,0xa55fa5]),
 ('火枪免装弹','HuoQiangMianZhuangDan',[0x2d9b650]),
 ('冥想功能','MingXiang',[0x33fc870,0x11278e0,0x8dec750,0x1f9f520,0x8de00a0,0x875d260,0x2cc8fc0,0x2d9b650,
  0x3cd4190,0xc532d0,0xc56ed0,0x3cd37e0,0x48e0a0,0x3a62231,0x3cdec42,0x3b773cd,0x452faa,
  0x2800230,0x2a2c7e0,0x26e2930,0x282a470,0x2887030,0x26b29d0]),
 ('取消收武器警惕状态','QuXiaoJingJieZhuangTai',[0x2374389]),
 ('提灯按需显示','TiDengYinCang',[0xa55e9a,0xa55edc]),
 ('体术与勇气动作','ShengJiDongHua',[0xa55ebc,0x8dec773,0x1f9f545,0x8de0262]),
 ('无限生存与风雨项链零冷却','ShengCunHeLengQue',[0xc45bacb,0x1719490,0x171f963,0x1719495,0x1704a95,0x23500e0,0x23501b0,0x171f810])]
game_dir=Path('E:/Steam/steamapps/common/Crimson Desert/bin64')
report={'time':datetime.now().isoformat(),'scope':'seven released ASIs; no game writes, injection, restart or key input','releases':[]}
for folder,name,sites in specs:
 m=ROOT/'mods'/folder
 delivery=json.loads((m/'research/pinyin-release/DELIVERY.json').read_text('utf-8-sig'))
 pkg=ROOT/delivery['package']
 with zipfile.ZipFile(pkg) as z:
  binary=z.read(name+'.asi'); valid=z.testzip() is None
 installed=game_dir/(name+'.asi')
 report['releases'].append({'mod':folder,'asi':name+'.asi','version':delivery['version'],
  'zip_valid':valid,'zip_hash_matches':sha(pkg)==delivery['sha256'],
  'binary_matches_delivery':hashlib.sha256(binary).hexdigest()==delivery['entries'][name+'.asi'],
  'installed_matches_package':installed.exists() and sha(installed)==hashlib.sha256(binary).hexdigest()})
pe=pefile.PE(str(game_dir/'CrimsonDesert.exe'),fast_load=True)
cs=Cs(CS_ARCH_X86,CS_MODE_64)
rows=[];pages=defaultdict(list)
for folder,name,sites in specs:
 for rva in sites:
  length=0
  for ins in cs.disasm(pe.get_data(rva,32),rva):
   length+=ins.size
   if length>=5:break
  row={'mod':folder,'rva':hex(rva),'page':hex(rva&~4095),'minimum_5byte_patch_span':length}
  rows.append(row);pages[rva&~4095].append(row)
report['hook_sites']=rows
report['shared_pages']={hex(p):v for p,v in pages.items() if len({r['mod'] for r in v})>1}
report['minimum_span_overlaps']=[]
for i,a in enumerate(rows):
 for b in rows[i+1:]:
  if a['mod']==b['mod']:continue
  x,y=int(a['rva'],16),int(b['rva'],16)
  if x<y+b['minimum_5byte_patch_span'] and y<x+a['minimum_5byte_patch_span']:
   report['minimum_span_overlaps'].append([a,b])
game=find_game()
if game:
 pid,base,size,path=game;assert Path(path)==game_dir/'CrimsonDesert.exe'
 reader=Reader(pid,base,size);handle=snapshot(0x18,pid);entry=ModuleEntry();entry.size=c.sizeof(entry);modules=[]
 try:
  ok=K.Module32FirstW(handle,c.byref(entry))
  while ok:
   if entry.name.lower().endswith('.asi'):
    modules.append({'name':entry.name,'base':int(entry.base),'size':entry.image_size,'path':entry.path})
   ok=K.Module32NextW(handle,c.byref(entry))
 finally:K.CloseHandle(handle)
 report['live']={'pid':pid,'modules':modules,'sites':[]}
 try:
  for row in rows:
   rva=int(row['rva'],16);raw=reader.read(base+rva,16);target=None
   if raw[0]==0xe9:target=base+rva+5+int.from_bytes(raw[1:5],'little',signed=True)
   elif raw[:2]==b'\xff\x25':
    slot=base+rva+6+int.from_bytes(raw[2:6],'little',signed=True)
    target=reader.ptr(slot)
   report['live']['sites'].append({**row,'bytes':raw.hex(),'modified':raw!=pe.get_data(rva,16),'jump_target':hex(target) if target else None})
 finally:reader.close()
 class MBI(c.Structure):
  _fields_=[('BaseAddress',c.c_void_p),('AllocationBase',c.c_void_p),('AllocationProtect',w.DWORD),('RegionSize',c.c_size_t),('State',w.DWORD),('Protect',w.DWORD),('Type',w.DWORD)]
 K.VirtualQueryEx.argtypes=[w.HANDLE,c.c_void_p,c.POINTER(MBI),c.c_size_t];K.VirtualQueryEx.restype=c.c_size_t
 h=K.OpenProcess(0x400,False,pid)
 report['live']['page_protections']={}
 if h:
  try:
   for page in pages:
    mbi=MBI()
    if K.VirtualQueryEx(h,base+page,c.byref(mbi),c.sizeof(mbi)):
     report['live']['page_protections'][hex(page)]=hex(mbi.Protect)
  finally:K.CloseHandle(h)
# Deterministic interleaving model of two separate DLL-local protection locks.
# This is a logic model, not a reproduction inside the game or SafetyHook runtime.
protect='RX';old={};trace=[]
for action in ['A.begin','B.begin','A.end','B.end']:
 name,op=action.split('.')
 if op=='begin':old[name]=protect;protect='RW'
 else:protect=old[name]
 trace.append({'action':action,'page_protection':protect})
assert protect=='RW'
report['protection_race_model']={'kind':'deterministic logical model only','trace':trace,'final_nonexecutable':True}
(OUT/'conflict-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'releases':report['releases'],'hook_count':len(rows),'shared_pages':report['shared_pages'],
 'overlaps':report['minimum_span_overlaps'],'pid':game[0] if game else None,
 'page_protections':report.get('live',{}).get('page_protections')},ensure_ascii=False,indent=2))
