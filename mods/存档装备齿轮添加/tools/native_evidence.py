"""Read-only exact-build code references. Output is evidence, not a write permit."""
from pathlib import Path
import re, json, struct, hashlib
import pefile, capstone
ROOT=Path(__file__).resolve().parents[1]
EXE=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
p=pefile.PE(str(EXE),fast_load=True)
assert hashlib.sha256(p.__data__).hexdigest()=='6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7'
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
strings=json.loads((ROOT/'research/native-strings.json').read_text())
targets={int(x['rva'],16):x['text'] for x in strings if any(s in x['text'] for s in ['_validSocketCount','_socketSaveDataList','_socketValidCount','_socketItemList','TrPushSocketItemToEquipSlotReq','TrAddSocketItemToEquipSlotReq']) and len(x['text'])<90}
refs=[]
for section in p.sections:
 if not section.Characteristics&0x20000000:continue
 b=section.get_data(); base=section.VirtualAddress
 for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]',b):
  at=m.start(); target=base+at+7+struct.unpack_from('<i',b,at+3)[0]
  if target not in targets: continue
  rva=base+at
  refs.append(dict(string=targets[target],rva=hex(rva)))
  start=max(base,rva-64)
  (ROOT/'research'/f'native-{rva:x}.txt').write_text('\n'.join(f'{i.address:x} {i.mnemonic} {i.op_str}' for i in md.disasm(p.get_data(start,600),start)))
(ROOT/'research/native-refs.json').write_text(json.dumps(refs,indent=2))
print(json.dumps(refs,indent=2))
