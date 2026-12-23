"""Read hash-pinned game executable; write bounded disassembly to project only."""
from pathlib import Path
import argparse
import hashlib
import json
import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/speed-effects-2850'
parser = argparse.ArgumentParser()
parser.add_argument('rva', nargs='+', type=lambda s: int(s, 0))
args = parser.parse_args()
if len(args.rva) > 12:
    raise ValueError('At most twelve bounded ranges')
data = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
digest = hashlib.sha256(data).hexdigest()
if digest != 'bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e':
    raise ValueError('Game version changed')
pe = pefile.PE(data=data, fast_load=True)
pe.parse_data_directories(directories=[3])
base = pe.OPTIONAL_HEADER.ImageBase
engine = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
rows = []
for rva in args.rva:
    entry = next((e.struct for e in pe.DIRECTORY_ENTRY_EXCEPTION
                  if e.struct.BeginAddress <= rva < e.struct.EndAddress), None)
    start, end = (entry.BeginAddress, entry.EndAddress) if entry else (rva, rva + 512)
    end = min(end, start + 16384)
    text = '\n'.join(f'{i.address-base:08x} {i.bytes.hex()} {i.mnemonic} {i.op_str}'
                     for i in engine.disasm(pe.get_data(start, end-start), base+start))
    (OUT / f'code-{rva:x}.txt').write_text(text, encoding='utf8')
    rows.append({'rva': hex(rva), 'start': hex(start), 'end': hex(end), 'unwind': bool(entry)})
(OUT / 'last-code-inspection.json').write_text(json.dumps({'sha256': digest, 'ranges': rows}, indent=2), encoding='utf8')
print(json.dumps(rows))
