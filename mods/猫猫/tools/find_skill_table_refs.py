"""Locate instruction-verified references to the current build's skill table global."""

import bisect
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

sys.dont_write_bytecode = True
import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path("E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe")
EXPECTED = "bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"
TARGET = 0x6C2E330


def main():
    data = EXE.read_bytes()
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise ValueError("Unrecognized game executable")
    pe = pefile.PE(data=data, fast_load=True)
    pe.parse_data_directories(directories=[3])
    base = pe.OPTIONAL_HEADER.ImageBase
    bounds = sorted((x.struct.BeginAddress, x.struct.EndAddress) for x in pe.DIRECTORY_ENTRY_EXCEPTION)
    starts = [x[0] for x in bounds]
    engine = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    engine.detail = True
    candidates = set()
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        for match in re.finditer(rb"(?=[\x05\x0d\x15\x1d\x25\x2d\x35\x3d](....))", section.get_data(), re.S):
            at = section.VirtualAddress + match.start()
            pointed = at + 5 + struct.unpack("<i", match.group(1))[0]
            if not TARGET - 4 <= pointed <= TARGET + 4:
                continue
            index = bisect.bisect_right(starts, at) - 1
            if index >= 0 and bounds[index][0] <= at < bounds[index][1]:
                candidates.add(bounds[index])
    found = []
    for begin, end in sorted(candidates):
        if end - begin > 65536:
            continue
        for instruction in engine.disasm(pe.get_data(begin, end - begin), base + begin):
            for operand in instruction.operands:
                if operand.type == capstone.CS_OP_MEM and operand.mem.base == capstone.x86_const.X86_REG_RIP:
                    rva = instruction.address + instruction.size + operand.mem.disp - base
                    if rva == TARGET:
                        found.append({"function_rva": hex(begin), "instruction_rva": hex(instruction.address - base),
                                      "instruction": instruction.mnemonic + " " + instruction.op_str})
    output = ROOT / "research/SKILL_TABLE_REFS.json"
    output.write_text(json.dumps(found, indent=2) + "\n", encoding="utf-8")
    print(f"Confirmed {len(found)} skill-table references in {len(candidates)} candidate functions")


if __name__ == "__main__":
    main()
