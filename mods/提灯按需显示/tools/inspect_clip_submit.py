from pathlib import Path
import hashlib,json,pefile,capstone
ROOT=Path(__file__).resolve().parents[1]
data=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
assert hashlib.sha256(data).hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
p=pefile.PE(data=data,fast_load=True);md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
out=[]
for rva,size in [(0x2cc8fc0,0x100),(0x2daded0,0x70)]:
    out.extend(f'{i.address:x} {i.mnemonic} {i.op_str}' for i in md.disasm(p.get_data(rva,size),rva))
(ROOT/'research/clip-submit-0.1.1.txt').write_text('\n'.join(out),encoding='utf8')
print('\n'.join(out))
