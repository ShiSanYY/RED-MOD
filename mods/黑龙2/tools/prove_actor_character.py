from pathlib import Path
import pefile,struct,capstone,re,json
M=Path('E:/RED MOD/mods/黑龙2');p=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe');pe=pefile.PE(str(p),fast_load=True);s=pe.get_section_by_rva(0x389570);b=s.get_data();base=pe.OPTIONAL_HEADER.ImageBase;md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);hits=[]
for m in re.finditer(rb'\xe8....',b,re.DOTALL):
 r=s.VirtualAddress+m.start()
 if r+5+struct.unpack_from('<i',m.group(),1)[0]!=0x389570:continue
 prev=b[max(0,m.start()-14):m.start()+5];lines=[(hex(i.address-base),i.bytes.hex(),i.mnemonic+' '+i.op_str) for i in md.disasm(prev,base+r-14)]
 if any('lea rcx,' in x[2] and '+ 0x48]' in x[2] and '[rsp' not in x[2] and '[rbp' not in x[2] for x in lines):hits.append({'call':hex(r),'instructions':lines})
(M/'research/scoped-flight-0.3.6/ACTOR-CHARACTER-FIELD.json').write_text(json.dumps(hits[:12],indent=2),'utf8');print(json.dumps(hits[:3]));assert hits

