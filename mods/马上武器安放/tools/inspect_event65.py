from pathlib import Path
import hashlib,struct,pefile,capstone
M=Path(__file__).resolve().parents[1]
p=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
pe=pefile.PE(str(p),fast_load=True);md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
at=struct.unpack('<I',pe.get_data(0x4821a4+65*4,4))[0]
lines=[f'{x.address:x} {x.mnemonic} {x.op_str}' for x in md.disasm(pe.get_data(at,200),at)]
(M/'research/refinement-0.2.6/event65.txt').write_text('\n'.join(lines),encoding='utf8');print('\n'.join(lines))
base=pe.OPTIONAL_HEADER.ImageBase;vt=0x54763d0
col=struct.unpack('<Q',pe.get_data(vt-8,8))[0]-base
td=struct.unpack('<I',pe.get_data(col+12,4))[0]
name=pe.get_data(td+16,140).split(b'\0')[0].decode()
handler=struct.unpack('<Q',pe.get_data(vt+8,8))[0]-base
proof=f'vtable={vt:x} RTTI={name} handler={handler:x}\n'
proof+='\n'.join(f'{x.address:x} {x.mnemonic} {x.op_str}' for x in md.disasm(pe.get_data(handler,450),handler))
(M/'research/refinement-0.2.6/event65-handler.txt').write_text(proof,encoding='utf8');print(proof)
