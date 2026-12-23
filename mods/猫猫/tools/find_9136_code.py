"""Classify literal 9136 references in a read-only copy of the current EXE."""

from pathlib import Path
import sys

import capstone
import pefile

EXE = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")
data = EXE.read_bytes()
pe = pefile.PE(data=data, fast_load=True)
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
cs.detail = True
needle = (9136).to_bytes(4, "little")
rows = []
for section in pe.sections:
    if not (section.Characteristics & 0x20000000):
        continue
    start, end = section.PointerToRawData, section.PointerToRawData + section.SizeOfRawData
    offset = start
    while (offset := data.find(needle, offset, end)) >= 0:
        matches = []
        for begin in range(max(start, offset - 15), offset + 1):
            rva = section.VirtualAddress + begin - start
            instructions = list(cs.disasm(data[begin:offset+12], pe.OPTIONAL_HEADER.ImageBase+rva))
            for instruction in instructions:
                if instruction.address <= pe.OPTIONAL_HEADER.ImageBase + section.VirtualAddress + offset - start < instruction.address + instruction.size:
                    if any(op.type == capstone.x86.X86_OP_IMM and op.imm == 9136 for op in instruction.operands):
                        matches.append(f"{instruction.mnemonic} {instruction.op_str}")
        rows.append({"file_offset": hex(offset), "rva": hex(section.VirtualAddress + offset - start),
                     "section": section.Name.decode(errors="replace").rstrip("\0"), "instructions": sorted(set(matches))})
        offset += 1
print(rows)
