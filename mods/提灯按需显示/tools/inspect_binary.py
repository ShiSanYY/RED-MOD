"""Read pinned game bytes; save bounded native mesh setter evidence locally."""
from pathlib import Path
import hashlib, json, struct
import pefile, capstone
ROOT = Path(__file__).resolve().parents[1]
GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
EXPECTED = 'bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e'
raw = GAME.read_bytes()
if hashlib.sha256(raw).hexdigest() != EXPECTED: raise SystemExit('Unsupported game')
pe = pefile.PE(data=raw,fast_load=True)
md = capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
entries = {'component_enable':(0x3f6980,0x121), 'mesh_opacity':(0x2cbb2d0,0x160),
           'frame_callsite':(0xa55e89,0x97)}
for label,offset in [('mesh_on',0x2e8),('mesh_off',0x2f0)]:
    rva = struct.unpack('<Q',pe.get_data(0x5a33e40+offset,8))[0]-pe.OPTIONAL_HEADER.ImageBase
    entries[label] = (rva,0x200)
out = ROOT/'research'; out.mkdir(exist_ok=True)
report = {'game_sha256':EXPECTED,'entries':{}}
for label,(rva,size) in entries.items():
    instructions = []
    for i in md.disasm(pe.get_data(rva,size),rva):
        instructions.append(f'{i.address:x} {i.mnemonic} {i.op_str}')
        if i.mnemonic == 'ret' and label != 'component_enable': break
    report['entries'][label] = {'rva':hex(rva),'instructions':instructions}
(out/'native-mesh-evidence.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps(report,indent=2))
