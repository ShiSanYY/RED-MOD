from pathlib import Path
import pefile,capstone
root=Path(__file__).resolve().parents[2]
pe=pefile.PE('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe',fast_load=True)
c=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
out=[]
for rva,size in [(0x2619c00,0x810),(0x2619300,0x330),(0x2618e30,0x4d0)]:
 out.append('\nFUNCTION '+hex(rva))
 out.extend(f'{i.address-pe.OPTIONAL_HEADER.ImageBase:x} {i.mnemonic} {i.op_str}' for i in c.disasm(pe.get_data(rva,size),pe.OPTIONAL_HEADER.ImageBase+rva))
(root/'tools/placement-studio/world-disasm.txt').write_text('\n'.join(out));print('\n'.join(out[:95]))
