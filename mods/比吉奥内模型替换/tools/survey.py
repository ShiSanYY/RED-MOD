"""Verify reference signatures on the current executable, without executing game code."""
from pathlib import Path
import re, json, hashlib, struct
import pefile, capstone
ROOT=Path(__file__).resolve().parents[1]
REF=ROOT.parent/'冥想功能/research/third_party/CrimsonDesertTools/CrimsonDesertLiveTransmog/src'
GAME=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
pe=pefile.PE(str(GAME),fast_load=True); raw=pe.__data__;digest=hashlib.sha256(raw).hexdigest()
assert digest=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
code=next(s for s in pe.sections if s.VirtualAddress==0x1000 and s.Characteristics&0x20000000);data=code.get_data();start=code.VirtualAddress
cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);cs.detail=True
source=(REF/'aob_resolver.hpp').read_text();out={'sha256':digest,'patterns':[]};dis=[]
for match in re.finditer(r'\{"((?:LoaderRegistry|SubTranslator|StringInfoRegistry|DyeCopier|DyeCopy|StructCopy|PrefabWrapperSwap_StructCopy|PartListMerge|NaturalPipeline)[^"]*)",\s*((?:"[^"]*"\s*)+),\s*ResolveMode::(\w+),\s*(-?(?:0x[0-9A-Fa-f]+|\d+)),\s*(\d+)\}',source):
    name,parts,mode,a,b=match.groups();tokens=' '.join(re.findall(r'"([^"]*)"',parts)).split()
    expr=b''.join(b'.' if '?' in t else re.escape(bytes([int(t,16)])) for t in tokens)
    hits=[m.start()+start for m in re.finditer(expr,data,re.S)]
    row={'name':name,'mode':mode,'hits':[hex(x) for x in hits]}
    if len(hits)==1:
        rva=hits[0]
        dest=rva+int(b)+struct.unpack('<i',pe.get_data(rva+int(a,0),4))[0] if mode=='RipRelative' else rva+int(a,0)
        row['target']=hex(dest)
        if mode=='Direct':
            dis.append('\n'+name+' '+hex(dest))
            dis.extend(f'{x.address:x}: {x.mnemonic} {x.op_str}' for x in cs.disasm(pe.get_data(dest,0x300),dest))
    out['patterns'].append(row)
(ROOT/'research/signatures.json').write_text(json.dumps(out,indent=2))
(ROOT/'research/signatures-disassembly.txt').write_text('\n'.join(dis))
print(json.dumps(out,indent=2))

