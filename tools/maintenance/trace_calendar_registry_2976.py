"""Inspect original and current native users of the meditation calendar registry."""

from pathlib import Path
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from capstone.x86 import X86_OP_MEM, X86_REG_RIP


ROOT = Path(__file__).resolve().parents[2]
FILES = {
    "2944": ROOT / "archive/retired-mods/劲法颜色调整/research/binary/CrimsonDesert.exe",
    "2976": Path("E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe"),
}
TARGETS = {0x6D6E410, 0x6D6E440}


def inspect(path):
    pe = pefile.PE(str(path), fast_load=True)
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    found = []
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        data = section.get_data()
        for at in range(len(data) - 7):
            if data[at] not in (0x48, 0x4C) or data[at + 1] not in (0x8B, 0x8D):
                continue
            if data[at + 2] not in (5, 13, 21, 29, 37, 45, 53, 61):
                continue
            rva = section.VirtualAddress + at
            if rva + 7 + struct.unpack_from("<i", data, at + 3)[0] not in TARGETS:
                continue
            ins = next(md.disasm(data[at:at + 15], rva, count=1), None)
            if ins is None or not any(op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP
                                      and ins.address + ins.size + op.mem.disp in TARGETS for op in ins.operands):
                continue
            window = pe.get_data(rva, 120)
            found.append({"instruction": hex(rva), "target": hex(rva + 7 + struct.unpack_from("<i", data, at + 3)[0]),
                          "context": [f"{i.address:x} {i.mnemonic} {i.op_str}" for i in md.disasm(window, rva)][:20]})
    return found


def main():
    report = {version: inspect(path) for version, path in FILES.items()}
    output = ROOT / "mods/冥想功能/research/update-2976/CALENDAR-NATIVE-REFS.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
