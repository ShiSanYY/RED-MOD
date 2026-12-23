"""Bind candidate minimap angle fields to verified native 2976 instructions."""

from pathlib import Path
import hashlib
import json
import struct
import sys

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/存档装备齿轮添加/build/python-deps'))
import capstone
import pefile

GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
EXPECTED = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
assert hashlib.sha256(GAME.read_bytes()).hexdigest() == EXPECTED
pe = pefile.PE(str(GAME), fast_load=True)
decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
decoder.detail = True
start, end = 0xe13cf0, 0xe14ba3
items = {item.address: item for item in decoder.disasm(pe.get_data(start, end - start), start)}
assert items[0xe13e1a].mnemonic == 'call' and items[0xe13e1a].op_str == '0x17e9170'
assert items[0xe13fd4].mnemonic == 'call' and items[0xe13fd4].op_str == '0x4898ff2'
assert '[r14 + 0x530]' in items[0xe13fea].op_str
assert '[r14 + 0x530]' in items[0xe14018].op_str
assert '[r14 + 0x53c]' in items[0xe14039].op_str
assert '[r14 + 0x554]' in items[0xe14091].op_str
degree_instruction = items[0xe13fe2]
degree_operand = degree_instruction.operands[2]
degree_rva = degree_instruction.address + degree_instruction.size + degree_operand.mem.disp
degrees_per_radian = struct.unpack('<f', pe.get_data(degree_rva, 4))[0]
assert abs(degrees_per_radian - 180 / 3.141592653589793) < 0.00001
report = {
    'game_exe_sha256': EXPECTED,
    'native_minimap_callback_rva': hex(start),
    'player_heading_function_rva': '0x17e9170',
    'angle_function_rva': '0x4898ff2',
    'angle_degrees_field_offset': '0x530',
    'degrees_per_radian_constant_rva': hex(degree_rva),
    'degrees_per_radian': degrees_per_radian,
    'projection_scale_source_offset': '0x53c',
    'effective_scale_field_offset': '0x554',
    'sample': json.loads((MOD / 'research/standalone-2976/MINIMAP-STATE-PPU-2976.json').read_text('utf-8'))['field_floats'],
    'remaining_limit': 'The native angle field is proven angular; whether its sign and source match overlay rotation requires controlled camera motion.'
}
out = MOD / 'research/standalone-2976/MINIMAP-ANGLE-TRACE.json'
out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'degrees_per_radian': degrees_per_radian,
                  'angle_field': '0x530', 'scale_field': '0x53c'}))
