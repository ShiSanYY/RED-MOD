"""Find RTTI-slot-shaped indirect calls in a bounded project EXE code range.

Reports a matching displacement, not proof of receiver class or method identity.
Unwind segments establish instruction alignment, not necessarily full functions.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
import capstone
from capstone.x86_const import X86_OP_MEM
import pefile

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--slot', required=True, type=lambda x: int(x, 0))
parser.add_argument('--start', required=True, type=lambda x: int(x, 0))
parser.add_argument('--end', required=True, type=lambda x: int(x, 0))
parser.add_argument('--prefix', required=True)
args = parser.parse_args()
if not 0 < args.end - args.start <= 0x400000 or not 0 <= args.slot <= 0x800 or args.slot % 8 or not re.fullmatch('[a-z0-9_]{1,48}', args.prefix):
    raise ValueError('Invalid search bounds')
data = (ROOT / 'research/binary_copy/CrimsonDesert.exe').read_bytes()
expected = json.loads((ROOT / 'research/executable_inspection.json').read_text())['sha256']
if hashlib.sha256(data).hexdigest() != expected:
    raise ValueError('Pinned EXE changed')
pe = pefile.PE(data=data, fast_load=True)
pe.parse_data_directories(directories=[3])
engine = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
engine.detail = True
found, skipped = [], []
for entry in pe.DIRECTORY_ENTRY_EXCEPTION:
    begin, end = entry.struct.BeginAddress, entry.struct.EndAddress
    if end <= args.start or begin >= args.end:
        continue
    if end - begin > 32768:
        skipped.append(hex(begin))
        continue
    for instruction in engine.disasm(pe.get_data(begin, end - begin), begin):
        if not args.start <= instruction.address < args.end or instruction.mnemonic not in ('call', 'jmp'):
            continue
        if len(instruction.operands) == 1 and instruction.operands[0].type == X86_OP_MEM and instruction.operands[0].mem.disp == args.slot:
            found.append({'at': hex(instruction.address), 'unwind_segment': hex(begin),
                          'instruction': instruction.mnemonic + ' ' + instruction.op_str})
report = {'sha256': expected, 'scope': __doc__, 'range': [hex(args.start), hex(args.end)],
          'slot': hex(args.slot), 'references': found, 'oversize_segments_skipped': skipped}
path = ROOT / 'research' / (args.prefix + '.json')
path.write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps({'output': str(path), **report}, indent=2))
