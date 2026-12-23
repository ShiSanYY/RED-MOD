"""Locate original ASI target-event log references for research only."""

from pathlib import Path
import hashlib
import json
import sys

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/存档装备齿轮添加/build/python-deps'))
import capstone
import pefile

ASI = MOD / 'original/CrimsonRoute.asi'
EXPECTED = '7f1d2e5ea6de5607b10041855feb6193d7fb78a24cfd1b86182fd1598675c2d7'
OUT = MOD / 'research/standalone-2976/ORIGINAL-TARGET-EVENT-LEADS.json'
if hashlib.sha256(ASI.read_bytes()).hexdigest() != EXPECTED:
    raise RuntimeError('original research binary changed')
pe = pefile.PE(str(ASI), fast_load=True)
strings = {
    'TargetUpdate': b'TargetUpdate\0',
    'map_destination': b'type=map_destination; position=',
    'quest_target': b'type=quest; position=',
}
locations = {}
for label, needle in strings.items():
    file_offset = ASI.read_bytes().find(needle)
    if file_offset < 0:
        raise RuntimeError(f'missing reference string: {label}')
    locations[label] = pe.get_rva_from_offset(file_offset)
code = next(section for section in pe.sections if section.Name.rstrip(b'\0') == b'.text')
decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
decoder.detail = True
xrefs = {label: [] for label in strings}
for item in decoder.disasm(code.get_data(), code.VirtualAddress):
    for operand in item.operands:
        if operand.type != capstone.x86.X86_OP_MEM or operand.mem.base != capstone.x86.X86_REG_RIP:
            continue
        address = item.address + item.size + operand.mem.disp
        for label, target in locations.items():
            if address == target:
                xrefs[label].append({'instruction_rva': hex(item.address),
                                     'instruction': f'{item.mnemonic} {item.op_str}'})
report = {'original_asi_sha256': EXPECTED,
          'purpose': 'static research; no code or private resource copied into standalone build',
          'string_rvas': {key: hex(value) for key, value in locations.items()},
          'xrefs': xrefs}
OUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps({key: len(value) for key, value in xrefs.items()}))
