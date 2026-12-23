"""Read-only disassembly of the exact supported executable; research output only."""
from pathlib import Path
import argparse, hashlib, json
import pefile,capstone
MOD=Path(__file__).resolve().parents[1]
GAME=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
p=argparse.ArgumentParser();p.add_argument('rva',nargs='+');p.add_argument('--size',type=int,default=400);a=p.parse_args()
expected='bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
if hashlib.file_digest(GAME.open('rb'),'sha256').hexdigest()!=expected:raise RuntimeError('EXE hash mismatch')
pe=pefile.PE(str(GAME),fast_load=True);md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
dest=MOD/'research/native';dest.mkdir(exist_ok=True)
for text in a.rva:
    at=int(text,16);data=pe.get_data(at,a.size)
    lines=[f'{x.address:09x} {x.bytes.hex():30} {x.mnemonic} {x.op_str}' for x in md.disasm(data,at)]
    (dest/(text+'.txt')).write_text('\n'.join(lines),encoding='utf8')
    print('\n'.join(lines[:65]))
