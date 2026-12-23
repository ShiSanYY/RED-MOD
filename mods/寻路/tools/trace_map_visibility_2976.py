"""Read-only disassembly around a live-validated world-map visibility field."""

from pathlib import Path
import hashlib
import json
import sys

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/存档装备齿轮添加/build/python-deps'))
import capstone
import pefile

GAME = Path(r'E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe')
EXPECTED = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
if hashlib.sha256(GAME.read_bytes()).hexdigest() != EXPECTED:
    raise SystemExit('game build changed')
pe = pefile.PE(str(GAME), fast_load=True)
begin, end = 0xda8f60, 0xda976f
decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
instructions = list(decoder.disasm(pe.get_data(begin, end - begin), begin))
if not instructions or instructions[-1].address + instructions[-1].size != end:
    raise SystemExit('incomplete callback disassembly')
lines = [f'{item.address:#x} {item.mnemonic} {item.op_str}' for item in instructions
         if 0xda92b0 <= item.address < 0xda93d0]
report = {'game_exe_sha256': EXPECTED, 'sample_pair': 'MAP-VISIBILITY-DIFF.json',
          'function_rva': hex(begin), 'instructions': lines}
destination = MOD / 'research/standalone-2976/MAP-VISIBILITY-TRACE.json'
destination.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print('\n'.join(lines))
