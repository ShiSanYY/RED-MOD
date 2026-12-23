"""Read pinned EXE unwind segments in the bounded playback region; no game access.

Memory-call offsets are candidates, not proof of receiver type or virtual dispatch.
"""
import hashlib
import json
from pathlib import Path
import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
data = (ROOT/'research/binary_copy/CrimsonDesert.exe').read_bytes()
expected = json.loads((ROOT/'research/executable_inspection.json').read_text())['sha256']
if hashlib.sha256(data).hexdigest() != expected:
    raise ValueError('Pinned EXE differs')
pe = pefile.PE(data=data, fast_load=True)
pe.parse_data_directories(directories=[3])
engine = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
engine.detail = True
matches = []
for entry in pe.DIRECTORY_ENTRY_EXCEPTION:
    start, end = entry.struct.BeginAddress, entry.struct.EndAddress
    if not 0x2d90000 <= start < end <= 0x2dc0000:
        continue
    instructions = list(engine.disasm(pe.get_data(start, end-start), start))
    for i, ins in enumerate(instructions):
        if ins.mnemonic not in ('call', 'jmp') or not ins.operands:
            continue
        operand = ins.operands[0]
        if operand.type != capstone.CS_OP_MEM or operand.mem.disp not in (0x90, 0x98):
            continue
        matches.append({'at': hex(ins.address), 'unwind_segment': hex(start),
                        'operand': ins.op_str,
                        'context': [f'{v.address:08x} {v.mnemonic} {v.op_str}'
                                    for v in instructions[max(0, i-12):i+4]]})
report = {'sha256': expected, 'scope': __doc__, 'matches': matches}
output = ROOT/'research/playback_virtual_call_candidates.json'
output.write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
