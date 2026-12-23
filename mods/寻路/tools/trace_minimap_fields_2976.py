"""Read-only disassembly around native 2976 minimap fields used by its callback."""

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
OUT = MOD / 'research/standalone-2976/MINIMAP-FIELD-TRACE.json'
START, END = 0xe13cf0, 0xe14ba3
FOCUS = {0x400, 0x410, 0x4b0, 0x4b4, 0x4b8, 0x530, 0x534,
         0x538, 0x53c, 0x540, 0x554}

if hashlib.sha256(GAME.read_bytes()).hexdigest() != EXPECTED:
    raise RuntimeError('game build changed')
pe = pefile.PE(str(GAME), fast_load=True)
decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
decoder.detail = True
items = list(decoder.disasm(pe.get_data(START, END - START), START))
if not items or items[-1].address + items[-1].size != END:
    raise RuntimeError('native callback did not disassemble fully')
hits = {}
for i, item in enumerate(items):
    fields = [operand.mem.disp for operand in item.operands
              if operand.type == capstone.x86.X86_OP_MEM
              and operand.mem.disp in FOCUS]
    for field in fields:
        lines = [f'{part.address:#x} {part.mnemonic} {part.op_str}'
                 for part in items[max(0, i - 5):min(len(items), i + 7)]]
        hits.setdefault(hex(field), []).append({'at': hex(item.address), 'context': lines})
report = {'game_exe_sha256': EXPECTED, 'function_rva': hex(START),
          'function_end_rva': hex(END), 'fields': hits,
          'caution': 'Disassembly context is evidence, not a complete projection formula.'}
OUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps({key: len(value) for key, value in hits.items()}))
