"""Static reference map for original marker-reader labels; research only."""

from pathlib import Path
import hashlib
import json
import sys

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/存档装备齿轮添加/build/python-deps'))
import capstone
import pefile

latest = len(sys.argv) == 2 and sys.argv[1] == 'latest'
SOURCE = MOD / ('research/original-8.1.2/CrimsonRoute.asi' if latest else
                'original/CrimsonRoute.asi')
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == (
    '4502838be362537d37e0b6b6991dad636d221204dd76290eab373e6810a9b7ce'
    if latest else
    '7f1d2e5ea6de5607b10041855feb6193d7fb78a24cfd1b86182fd1598675c2d7')
data = SOURCE.read_bytes()
pe = pefile.PE(str(SOURCE), fast_load=True)
names = ['tracked_marker_reader', 'tracked_marker_reader_2_1',
         'MapMarkers', 'manual_pin', 'game_target', 'map_destination',
         'TargetUpdate', 'type=quest', 'native_target_changed',
         'target_unavailable']
positions = {}
for name in names:
    pos = data.find(name.encode())
    if pos >= 0:
        positions[name] = pe.get_rva_from_offset(pos)
section = next(s for s in pe.sections if s.Name.rstrip(b'\0') == b'.text')
decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
decoder.detail = True
references = {name: [] for name in positions}
for ins in decoder.disasm(section.get_data(), section.VirtualAddress):
    for operand in ins.operands:
        if operand.type != capstone.x86.X86_OP_MEM or operand.mem.base != capstone.x86.X86_REG_RIP:
            continue
        referred = ins.address + ins.size + operand.mem.disp
        for name, rva in positions.items():
            if referred == rva:
                references[name].append({'rva': hex(ins.address),
                                         'instruction': f'{ins.mnemonic} {ins.op_str}'})
result = {'original_sha256': hashlib.sha256(data).hexdigest(),
          'static_research_only': True,
          'string_rvas': {key: hex(value) for key, value in positions.items()},
          'references': references}
(MOD / 'research/standalone-2976' /
 ('LATEST-MARKER-READER-LEADS.json' if latest else 'ORIGINAL-MARKER-READER-LEADS.json')).write_text(
    json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps({key: len(value) for key, value in references.items()}))
