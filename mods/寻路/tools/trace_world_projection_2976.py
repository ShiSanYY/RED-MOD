"""Read-only native context around the 2976 world-map center and scale."""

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
START, END = 0xda8f60, 0xda976f
FOCUS = {0xa58, 0xa68, 0xa98, 0xabc}
OUT = MOD / 'research/standalone-2976/WORLD-PROJECTION-TRACE.json'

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
        hits.setdefault(hex(field), []).append({
            'at': hex(item.address),
            'context': [f'{part.address:#x} {part.mnemonic} {part.op_str}'
                        for part in items[max(0, i - 12):min(len(items), i + 18)]]})
report = {'game_exe_sha256': EXPECTED, 'function_rva': hex(START),
          'function_end_rva': hex(END), 'fields': hits,
          'caution': 'Partial instruction context; game UI projection is not yet fully specified.'}
OUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps({field: len(rows) for field, rows in hits.items()}))
