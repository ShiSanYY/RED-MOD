from pathlib import Path
import pefile,capstone,hashlib
ROOT=Path(__file__).resolve().parents[1]
data=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
assert hashlib.sha256(data).hexdigest()=='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
p=pefile.PE(data=data);md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
out=[]
for entry in p.DIRECTORY_ENTRY_EXCEPTION:
    a,b=entry.struct.BeginAddress,entry.struct.EndAddress
    if not 0x2d93000<=a<0x2da4000:continue
    ins=list(md.disasm(p.get_data(a,b-a),a))
    if not any('[r' in i.op_str and '+ 0x120]' in i.op_str for i in ins):continue
    out.append(f'FUNCTION {a:x}-{b:x}')
    for n,i in enumerate(ins):
        if '+ 0x120]' in i.op_str:
            out.extend(f'{x.address:x} {x.mnemonic} {x.op_str}' for x in ins[max(n-7,0):n+8])
(ROOT/'research/animation-source-0.1.2.txt').write_text('\n'.join(out),encoding='utf8');print('\n'.join(out))
