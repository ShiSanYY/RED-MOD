"""Find the original pet-screen controller vtable in the unchanged EXE."""

import hashlib
import json
from pathlib import Path
import struct

import pefile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")
EXPECTED = "bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"
NAME = b".?AVUIGamePlayControlRootPet@uiCommonScript@pa@@\0"


def positions(data, needle):
    at = 0
    while (at := data.find(needle, at)) >= 0:
        yield at
        at += 1


def main():
    data = EXE.read_bytes()
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise ValueError("Unknown game EXE")
    pe = pefile.PE(data=data, fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    end = base + pe.OPTIONAL_HEADER.SizeOfImage
    rows = []
    for name_at in positions(data, NAME):
        descriptor = pe.get_rva_from_offset(name_at - 16)
        for ref in positions(data, struct.pack("<I", descriptor)):
            col_at = ref - 12
            if col_at < 0 or col_at + 24 > len(data):
                continue
            sig, _, _, type_rva, _, self_rva = struct.unpack_from("<6I", data, col_at)
            if sig != 1 or type_rva != descriptor or self_rva != pe.get_rva_from_offset(col_at):
                continue
            for pointer in positions(data, struct.pack("<Q", base + self_rva)):
                try:
                    vtable = pe.get_rva_from_offset(pointer + 8)
                    methods = struct.unpack("<96Q", pe.get_data(vtable, 96 * 8))
                except (ValueError, struct.error):
                    continue
                if not all(base <= x < end for x in methods[:3]):
                    continue
                rows.append({"type_descriptor_rva": hex(descriptor), "col_rva": hex(self_rva),
                             "vtable_rva": hex(vtable),
                             "methods": [hex(x - base) if base <= x < end else None for x in methods]})
    output = ROOT / "research/pet-ui-rtti.json"
    output.write_text(json.dumps({"read_only": True, "rows": rows}, indent=2) + "\n", encoding="utf-8")
    print([(x["vtable_rva"], len(x["methods"])) for x in rows])


if __name__ == "__main__":
    main()
