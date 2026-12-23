"""Locate equipment-request RTTI and vtables in the unchanged game EXE."""

import hashlib
import json
from pathlib import Path
import struct

import pefile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")
EXPECTED = "bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"
NAMES = (
    "TrocTrEquipItemReq",
    "TrocTrUnequipItemReq",
    "TrocTrMercenaryEquipItemReq",
    "TrocTrMercenaryUnequipItemReq",
    "TrocTrAutoEquipItemReq",
    "TrocTrChangeMercenaryDecoEquipmentReq",
    "TrocTrAttachDockingChildActorReq",
    "TrocTrDetachFromDockingParentActorReq",
    "TrocTrUnSetMainPetAndUnSpawnReq",
    "TrocTrAddMinusItemReq",
    "TrocTrCreateItemFromTrItemValueCheatReq",
    "TrocTrDeleteItemCheatReq",
    "TrocTrDiscardItemReq",
    "TrocTrRemoveItemToInventoryReq",
)


def positions(data, needle):
    at = 0
    while (at := data.find(needle, at)) >= 0:
        yield at
        at += 1


def main():
    data = EXE.read_bytes()
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise SystemExit("Unknown game EXE")
    pe = pefile.PE(data=data, fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    end = base + pe.OPTIONAL_HEADER.SizeOfImage
    rows = []
    for name in NAMES:
        prefix = f".?AV{name}@pa@@".encode("ascii")
        for pos in positions(data, prefix):
            descriptor_rva = pe.get_rva_from_offset(pos - 16)
            for ref in positions(data, struct.pack("<I", descriptor_rva)):
                col_pos = ref - 12
                if col_pos < 0 or col_pos + 24 > len(data):
                    continue
                signature, _, _, type_rva, _, self_rva = struct.unpack_from("<6I", data, col_pos)
                if signature != 1 or type_rva != descriptor_rva or self_rva != pe.get_rva_from_offset(col_pos):
                    continue
                col_rva = self_rva
                for pointer in positions(data, struct.pack("<Q", base + col_rva)):
                    try:
                        vtable_rva = pe.get_rva_from_offset(pointer + 8)
                        funcs = struct.unpack("<12Q", pe.get_data(vtable_rva, 96))
                    except (ValueError, struct.error):
                        continue
                    if not all(base <= x < end for x in funcs[:3]):
                        continue
                    rows.append({"name": name, "type_descriptor_rva": hex(descriptor_rva),
                                 "col_rva": hex(col_rva), "vtable_rva": hex(vtable_rva),
                                 "methods": [hex(x - base) if base <= x < end else None for x in funcs]})
    output = ROOT / "research/equip-packet-rtti.json"
    output.write_text(json.dumps({"read_only": True, "game_exe_sha256": EXPECTED,
                                  "rows": rows}, indent=2) + "\n", encoding="utf-8")
    print([(row["name"], row["vtable_rva"]) for row in rows])


if __name__ == "__main__":
    main()
