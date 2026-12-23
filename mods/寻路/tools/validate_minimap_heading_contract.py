"""Bind 2976 native minimap angle to the saved successful visual convention."""

from pathlib import Path
import hashlib
import json
import math
import re
import struct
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
decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
decoder.detail = True
begin, end = 0xe13cf0, 0xe1420d
code = {item.address: item for item in decoder.disasm(pe.get_data(begin, end - begin), begin)}
assert code[0xe13fe2].mnemonic == 'vmulss'  # radians to degrees
assert '[r14 + 0x530]' in code[0xe14018].op_str
assert '[r14 + 0x530]' in code[0xe13fea].op_str
negative = code[0xe140d6]
assert negative.mnemonic == 'vxorps' and negative.op_str.startswith('xmm6, xmm2, ')
mask_rva = negative.address + negative.size + negative.operands[2].mem.disp
assert struct.unpack('<4I', pe.get_data(mask_rva, 16)) == (0x80000000,) * 4
assert '[r8 + 0x48], xmm6' in code[0xe14103].op_str
assert '[rdx + 0x48], xmm6' in code[0xe14137].op_str
assert '[rdx + 0x48], xmm6' in code[0xe1416a].op_str
assert '[rdx + 0x48], xmm6' in code[0xe1419d].op_str

log = (MOD / 'research/release-0.1.1/XunLu-20260922-100321Z.log').read_text(
    encoding='utf-8', errors='replace')
samples = []
for line in log.splitlines():
    if '[MinimapVisualPhase]' not in line:
        continue
    layer = re.search(r'rotation_layer=\([\d.-]+,[\d.-]+,([\d.-]+)\)', line)
    heading = re.search(r'visual_animation_heading=([\d.-]+)', line)
    if not layer or not heading:
        continue
    degrees = float(layer.group(1))
    radians = float(heading.group(1))
    error = abs(degrees * math.pi / 180 + radians)
    if error > 0.0001:
        raise SystemExit('saved visual angle convention changed')
    samples.append({'rotation_layer_degrees': degrees,
                    'overlay_heading_radians': radians,
                    'inverse_error_radians': error})
if not samples:
    raise SystemExit('no successful visual phase samples')

report = {'game_exe_sha256': EXPECTED,
          'field': 'native minimap object+0x530, degrees',
          'native_ui_rotation': 'negative of +0x530',
          'overlay_heading': 'positive +0x530 converted to radians',
          'sign_mask_rva': hex(mask_rva),
          'ui_rotation_write_rvas': [hex(x) for x in
                                     (0xe14103, 0xe14137, 0xe1416a, 0xe1419d)],
          'historical_visual_samples': len(samples),
          'maximum_inverse_error_radians': max(x['inverse_error_radians'] for x in samples),
          'example': samples[0],
          'limit': 'Current 2976 overlay pixels and live heading response are not yet visually validated.'}
out = MOD / 'research/standalone-2976/MINIMAP-HEADING-CONTRACT.json'
out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps({key: report[key] for key in
                  ('historical_visual_samples', 'maximum_inverse_error_radians',
                   'overlay_heading')}))
