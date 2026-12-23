"""Dump bounded current-build inventory code ranges from the read-only EXE."""
import argparse
import hashlib
from pathlib import Path

import capstone
import pefile

from verify_inventory_signatures import EXE, EXPECTED, ROOT


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ranges", nargs="+", help="RVA:length, e.g. 0x23507b0:0x650")
    args = parser.parse_args()
    data = EXE.read_bytes()
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise SystemExit("Unsupported game EXE")
    pe = pefile.PE(data=data, fast_load=True)
    cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    for value in args.ranges:
        start, size = (int(x, 0) for x in value.split(":"))
        section = pe.get_section_by_rva(start)
        if not 0 < size <= 0x10000 or not section or not section.Characteristics & 0x20000000:
            raise ValueError("Invalid code range")
        if start + size > section.VirtualAddress + section.SizeOfRawData:
            raise ValueError("Range extends beyond section data")
        code = list(cs.disasm(pe.get_data(start, size), start))
        output = ROOT / "research" / f"inventory-range-{start:x}.txt"
        output.write_text("\n".join(f"{i.address:08x} {i.mnemonic} {i.op_str}" for i in code) + "\n", encoding="utf-8")
        print(hex(start), "calls:", ", ".join(dict.fromkeys(i.op_str for i in code if i.mnemonic == "call" and i.op_str.startswith("0x"))))


if __name__ == "__main__":
    main()
