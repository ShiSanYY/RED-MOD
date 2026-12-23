"""Find code references to equipment-request vtables without executing game code."""

import bisect
import json
from pathlib import Path
import struct

import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")


def main():
    packets = json.loads((ROOT / "research/equip-packet-rtti.json").read_text(encoding="utf-8"))
    targets = {int(row["vtable_rva"], 16): row["name"] for row in packets["rows"]}
    pe = pefile.PE(str(EXE), fast_load=True)
    pe.parse_data_directories(directories=[3])
    bounds = sorted((x.struct.BeginAddress, x.struct.EndAddress)
                    for x in pe.DIRECTORY_ENTRY_EXCEPTION)
    starts = [x[0] for x in bounds]
    cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    rows = []
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        data = section.get_data()
        for offset in range(len(data) - 7):
            if data[offset:offset + 2] != b"\x48\x8d" or data[offset + 2] not in (5, 13, 21, 29, 37, 45, 53, 61):
                continue
            rva = section.VirtualAddress + offset
            target = rva + 7 + struct.unpack_from("<i", data, offset + 3)[0]
            if target not in targets:
                continue
            instruction = list(cs.disasm(data[offset:offset + 7], rva))
            if len(instruction) != 1 or instruction[0].mnemonic != "lea":
                continue
            index = bisect.bisect_right(starts, rva) - 1
            function = hex(bounds[index][0]) if index >= 0 and bounds[index][0] <= rva < bounds[index][1] else None
            rows.append({"packet": targets[target], "site": hex(rva), "function": function,
                         "instruction": f"{instruction[0].mnemonic} {instruction[0].op_str}"})
    output = ROOT / "research/equip-packet-code-refs.json"
    output.write_text(json.dumps({"read_only": True, "refs": rows}, indent=2) + "\n", encoding="utf-8")
    print(rows[:60], "count", len(rows))


if __name__ == "__main__":
    main()
