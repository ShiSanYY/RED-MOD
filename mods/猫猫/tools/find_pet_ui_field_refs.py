"""Find native references to pet-view selected-item fields in the current EXE."""

import json
from pathlib import Path

import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")


def main():
    pe = pefile.PE(str(EXE), fast_load=True)
    cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    found = []
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        data = section.get_data()
        start = section.VirtualAddress
        for displacement in (0x8fa, 0x838):
            pattern = displacement.to_bytes(4, "little")
            position = -1
            while True:
                position = data.find(pattern, position + 1)
                if position < 0:
                    break
                begin = max(position - 10, 0)
                snippet = list(cs.disasm(data[begin:position + 8], start + begin))
                matches = [i for i in snippet if i.address <= start + position < i.address + i.size
                           and f"0x{displacement:x}" in i.op_str]
                if matches:
                    i = matches[-1]
                    found.append({"field": hex(displacement), "site": hex(i.address),
                                  "instruction": f"{i.mnemonic} {i.op_str}"})
    output = ROOT / "research/pet-ui-field-refs.json"
    output.write_text(json.dumps(found, indent=2) + "\n", encoding="utf-8")
    print(f"{len(found)} references -> {output}")
    for row in found:
        if row["field"] == "0x8fa":
            print(row)


if __name__ == "__main__":
    main()
