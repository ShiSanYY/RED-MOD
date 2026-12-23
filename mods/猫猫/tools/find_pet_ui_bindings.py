"""Locate code that binds the original pet equip/unequip UI selectors."""

import bisect
import json
from pathlib import Path
import struct

import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")
SELECTORS = (b"selector-pet-equip\0", b"selector-pet-unequip\0")


def main():
    pe = pefile.PE(str(EXE), fast_load=True)
    pe.parse_data_directories(directories=[3])
    data = pe.__data__
    targets = {}
    for selector in SELECTORS:
        start = 0
        while (start := data.find(selector, start)) >= 0:
            targets[pe.get_rva_from_offset(start)] = selector[:-1].decode()
            start += 1
    bounds = sorted((x.struct.BeginAddress, x.struct.EndAddress) for x in pe.DIRECTORY_ENTRY_EXCEPTION)
    starts = [x[0] for x in bounds]
    cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    found = []
    selector_globals = {}
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        code = section.get_data()
        for offset in range(len(code) - 7):
            if code[offset] not in (0x48, 0x4C) or code[offset + 1] != 0x8D:
                continue
            if code[offset + 2] & 0xC7 != 0x05:
                continue
            site = section.VirtualAddress + offset
            target = site + 7 + struct.unpack_from("<i", code, offset + 3)[0]
            if target not in targets:
                continue
            instruction = list(cs.disasm(code[offset:offset + 7], site))
            if len(instruction) != 1 or instruction[0].size != 7:
                continue
            index = bisect.bisect_right(starts, site) - 1
            function = (hex(bounds[index][0]) if index >= 0 and bounds[index][0] <= site < bounds[index][1]
                        else None)
            found.append({"selector": targets[target], "string": hex(target), "site": hex(site),
                          "function": function, "instruction": f"{instruction[0].mnemonic} {instruction[0].op_str}"})
            registration = pe.get_data(site + 13, 7)
            if registration[:3] != b"\x48\x8d\x0d":
                raise ValueError("Unexpected pet selector registration")
            global_rva = site + 20 + struct.unpack_from("<i", registration, 3)[0]
            selector_globals[global_rva] = targets[target]
            found[-1]["global"] = hex(global_rva)
    global_refs = []
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        code = section.get_data()
        for offset in range(len(code) - 7):
            if code[offset] not in (0x48, 0x4C) or code[offset + 1] not in (0x8B, 0x8D, 0x89):
                continue
            if code[offset + 2] & 0xC7 != 0x05:
                continue
            site = section.VirtualAddress + offset
            target = site + 7 + struct.unpack_from("<i", code, offset + 3)[0]
            if target not in selector_globals:
                continue
            instruction = list(cs.disasm(code[offset:offset + 7], site))
            if len(instruction) != 1 or instruction[0].size != 7:
                continue
            index = bisect.bisect_right(starts, site) - 1
            function = (hex(bounds[index][0]) if index >= 0 and bounds[index][0] <= site < bounds[index][1]
                        else None)
            global_refs.append({"selector": selector_globals[target], "site": hex(site),
                                "function": function,
                                "instruction": f"{instruction[0].mnemonic} {instruction[0].op_str}"})
    output = ROOT / "research/pet-ui-bindings.json"
    output.write_text(json.dumps({"read_only": True, "refs": found, "global_refs": global_refs}, indent=2)
                      + "\n", encoding="utf-8")
    print(f"Found {len(found)} registrations and {len(global_refs)} global references")


if __name__ == "__main__":
    main()
