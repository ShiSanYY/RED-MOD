"""Verify source literal guards against the current EXE and audit hook ranges."""
from audit_2944 import *
def main():
 pe=pefile.PE(str(NEW),fast_load=True);mapping=json.loads((OUT/'relocation-evidence.json').read_text('utf8'))
 checks=[];errors=[]
 def check(mod,p,rva,data):
  ok=pe.get_data(rva,len(data))==data
  checks.append({'mod':mod,'source':str(p.relative_to(ROOT)),'rva':hex(rva),'bytes':data.hex(),'pass':ok})
  if not ok:errors.append(checks[-1])
 for mod in SPECS:
  for p in (ROOT/'mods'/mod/'src/game-2944').rglob('*'):
   if p.suffix not in ('.cpp','.hpp','.h','.inl'):continue
   s=p.read_text('utf8')
   for r,h in re.findall(r'\bcode\(0x([0-9a-f]+),\s*"([0-9a-f]+)"\)',s):check(mod,p,int(r,16),bytes.fromhex(h))
   for name,h in re.findall(r'\bcode\(([a-zA-Z_]\w*),\s*"([0-9a-f]+)"\)',s):
    values=re.findall(r'\b'+re.escape(name)+r'\s*=\s*0x([0-9a-f]+)\s*;',s)
    assert len(set(values))==1,(p,name,'unresolved code guard')
    check(mod,p,int(values[0],16),bytes.fromhex(h))
   arrays={n:bytes(int(x,16) for x in re.findall(r'0x([0-9a-f]+)',b)) for n,b in re.findall(r'(?:unsigned char|std::uint8_t)\s+(\w+)\[\]\s*=\s*\{([^}]+)\}',s)}
   for r,n,count in re.findall(r'prepare_exact[^;]+?\(reinterpret_cast<void\*>\((?:base|image_base)\+0x([0-9a-f]+)\),(\w+),(\d+),',s):
    if n in arrays:
     assert len(arrays[n])==int(count);check(mod,p,int(r,16),arrays[n])
   if p.name=='protection_sites.hpp':
    for r,n,b in re.findall(r'\{0x([0-9a-f]+),(\d+),\{([^}]+)\}',s):
     data=bytes(int(x,16) for x in re.findall(r'0x([0-9a-f]+)',b));assert len(data)==int(n);check(mod,p,int(r,16),data)
   if mod=='比吉奥内模型替换' and p.name=='runtime.cpp':
    for r,n in [(0x6c43b0,'hl'),(0x10fa6ea0,'pr'),(0x475a50,'cp'),(0x2c85d10,'mg'),(0x2c7db80,'un'),(0x47b6e0,'as'),(0x2c7ec20,'at')]:check(mod,p,r,arrays[n])
 p=ROOT/'mods/冥想功能/build/game-2944/entity_guards.hpp'
 for r,b in re.findall(r'\{0x([0-9a-f]+),\s*\{([^}]+)\}',p.read_text('utf8')):check('冥想功能',p,int(r,16),bytes(int(x,16) for x in re.findall(r'0x([0-9a-f]+)',b)))
 hooks=json.loads((OUT/'HOOK-CANDIDATES.json').read_text('utf8'))['hooks'];rows=[]
 for h in hooks:
  r=int(mapping[h['rva']]['new'],16)
  if h['mod']=='取消收武器警惕状态' and 'on_evaluate' in (ROOT/'mods/取消收武器警惕状态/src/game-2944/sheathed_alert.cpp').read_text('utf8'):
   r=0x242d310
   assert pe.get_data(r,10)==bytes.fromhex('48895c240844884c2420')
  rows.append({'mod':h['mod'],'rva':hex(r),'audit_bytes':16,'native_bytes':pe.get_data(r,16).hex(),'type':h['hook_type'],'build':'1.0.0.2944'})
 for r,n in [(0xad25ce,9),(0xad2752,7),(0x6c3af8,10),(0x6c4376,6)]:
  rows.append({'mod':'马上武器安放','rva':hex(r),'audit_bytes':16,'covered_bytes':n,'native_bytes':pe.get_data(r,16).hex(),'type':'SafetyHook MidHook exact span','build':'1.0.0.2944'})
 overlaps=[]
 for i,a in enumerate(rows):
  for b in rows[:i]:
   if a['mod']!=b['mod'] and abs(int(a['rva'],16)-int(b['rva'],16))<16:overlaps.append([a,b])
 assert not overlaps
 slot=0x5b62658;assert struct.unpack('<Q',pe.get_data(slot,8))[0]==pe.OPTIONAL_HEADER.ImageBase+0x2e6da20
 save(OUT/'GUARD-CHECKS.json',{'checks':checks,'errors':errors,'scope':'literal code guards, exact frame guards, protection guards, entity guards; not a complete startup or ABI test'})
 save(OUT/'HOOK-RANGES.json',{'hooks':rows,'overlaps':overlaps,'meditation_clock_vtable':hex(slot),'firearm_entry':'0x2e6da20','combination':'both load orders tested in local vtable fixture; gameplay pending','loaded_ASIs_at_last_snapshot':[]})
 print('guards',len(checks),'errors',errors,'hooks',len(rows),'overlap',len(overlaps));assert not errors
if __name__=='__main__':main()
