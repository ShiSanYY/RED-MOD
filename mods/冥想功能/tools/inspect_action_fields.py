"""Bounded static inspection of action-correlated fields; local copy only."""
import hashlib
import argparse
import json
import re
from pathlib import Path
import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
data = (ROOT/'research/binary_copy/CrimsonDesert.exe').read_bytes()
expected = json.loads((ROOT/'research/executable_inspection.json').read_text(encoding='utf-8'))['sha256']
if hashlib.sha256(data).hexdigest() != expected:
    raise ValueError('Local EXE hash mismatch')
pe = pefile.PE(data=data, fast_load=True)
pe.parse_data_directories(directories=[3])
base = pe.OPTIONAL_HEADER.ImageBase
engine = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
engine.detail = True
parser = argparse.ArgumentParser()
parser.add_argument('--rva', action='append', type=lambda value:int(value,0))
parser.add_argument('--prefix', default='action_field')
args = parser.parse_args()
if not re.fullmatch(r'[a-z0-9_]{1,48}', args.prefix): raise ValueError('Invalid output prefix')
targets = args.rva or [0x7ea5c8, 0x9e30b0, 0x12d5630, 0x9dedb0, 0x4105e7]
if len(targets)>12: raise ValueError('Maximum twelve targets')
lines = []
report = {'sha256': expected, 'scope': 'Selected unwind ranges or bounded leaf candidates; a range may be only a function fragment. No invocation.', 'functions': []}
for target in targets:
    if not any(s.Characteristics & 0x20000000 and s.VirtualAddress <= target < s.VirtualAddress+s.Misc_VirtualSize for s in pe.sections):
        raise ValueError('Target outside executable sections')
    entry = next((e.struct for e in pe.DIRECTORY_ENTRY_EXCEPTION
                 if e.struct.BeginAddress <= target < e.struct.EndAddress), None)
    start, end = (entry.BeginAddress, entry.EndAddress) if entry else (target, target+64)
    stop = min(end, start + 16384)
    item = {'target': hex(target), 'start': hex(start), 'end': hex(end),
            'truncated': stop < end, 'unwind_boundary_found': entry is not None, 'field_operands': []}
    lines.append(f'\nFUNCTION {start:#x} target={target:#x}')
    for ins in engine.disasm(pe.get_data(start, stop-start), base+start):
        row = f'{ins.address-base:08x} {ins.mnemonic} {ins.op_str}'
        lines.append(row)
        for op in ins.operands:
            if op.type == capstone.CS_OP_MEM and op.mem.disp in (0xdc, 0x178):
                item['field_operands'].append(row)
        if entry is None and ins.mnemonic in ('ret', 'jmp'): break
    report['functions'].append(item)
(ROOT/f'research/{args.prefix}_disassembly.txt').write_text('\n'.join(lines), encoding='utf-8')
(ROOT/f'research/{args.prefix}_inspection.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
