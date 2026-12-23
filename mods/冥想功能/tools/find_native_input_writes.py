"""Find boundary-checked MOV stores to displacement +148 in the pinned copy.

This is a static candidate search, not proof of object type or a callable API.
Only common disp32 MOV encodings are covered; no game process is opened.
"""
import bisect
import hashlib
import json
from pathlib import Path
import re

import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]


def main():
    data = (ROOT / 'research/binary_copy/CrimsonDesert.exe').read_bytes()
    expected = json.loads((ROOT / 'research/executable_inspection.json').read_text())['sha256']
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('Pinned copy changed')
    pe = pefile.PE(data=data, fast_load=True)
    pe.parse_data_directories(directories=[3])
    base = pe.OPTIONAL_HEADER.ImageBase
    bounds = sorted((e.struct.BeginAddress, e.struct.EndAddress) for e in pe.DIRECTORY_ENTRY_EXCEPTION)
    starts = [a for a, _ in bounds]
    engine = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    engine.detail = True
    # Include SIB-addressed stores; instruction boundaries must still validate.
    pattern = re.compile(rb'[\x40-\x4f]?[\x89\xc7](?:[\x80-\x83\x85-\xbf]|\x84.)\x48\x01\x00\x00', re.S)
    cache, results = {}, []
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        raw = section.get_data()
        for match in pattern.finditer(raw):
            at = section.VirtualAddress + match.start()
            index = bisect.bisect_right(starts, at) - 1
            bound = bounds[index] if index >= 0 and at < bounds[index][1] else None
            if not bound or bound[1] - bound[0] > 65536:
                continue
            if bound not in cache:
                cache[bound] = {i.address - base: i for i in engine.disasm(pe.get_data(bound[0], bound[1]-bound[0]), base+bound[0])}
            ins = cache[bound].get(at)
            if ins is None or ins.mnemonic != 'mov' or len(ins.operands) != 2:
                continue
            dst = ins.operands[0]
            if dst.type != capstone.CS_OP_MEM or dst.mem.disp != 0x148:
                continue
            if dst.mem.base in (capstone.x86_const.X86_REG_RSP, capstone.x86_const.X86_REG_RBP, capstone.x86_const.X86_REG_RIP):
                continue
            results.append({'at': hex(at), 'segment': hex(bound[0]), 'size': dst.size,
                            'instruction': ins.mnemonic + ' ' + ins.op_str,
                            'boundary_verified': True})
    report = {'scope': __doc__, 'sha256': expected, 'candidates': results,
              'state_entry_verified': False, 'game_function_called': False}
    path = ROOT / 'research/native_input_write_candidates_92.json'
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), 'candidate_count': len(results),
                      'state_entry_verified': False}, indent=2))


if __name__ == '__main__':
    main()
