"""Bounded read-only survey of actors in the current 2850 server registry."""

import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "无限生存与风雨项链零冷却/tools"))
from memory_readonly import Reader, find_game  # noqa: E402


def main():
    game = find_game()
    if not game:
        raise SystemExit("Game is not running")
    reader = Reader(*game[:3])
    rows = []
    types = {}
    try:
        manager = reader.ptr(reader.ptr(game[1] + 0x6C2DD60) + 8)
        if reader.rtti(manager)["type"] != ".?AVServerActorManager@pa@@":
            raise ValueError("Unexpected server actor manager")
        buckets, used = struct.unpack("<II", reader.read(manager + 0x98, 8))
        if not 0 < buckets <= 1000 or not 0 < used <= 5000:
            raise ValueError("Actor registry exceeds research bounds")
        table = reader.ptr(manager + 0xA8)
        values = reader.ptr(manager + 0xB0)
        for number in range(buckets):
            address = table + number * 0x100
            count = struct.unpack("<I", reader.read(address, 4))[0]
            if count > 31:
                raise ValueError("Invalid bucket count")
            for offset in range(count):
                key, index = struct.unpack("<II", reader.read(address + 8 + offset * 8, 8))
                if index >= 100000:
                    raise ValueError("Unexpected value index")
                node = reader.ptr(values + index * 8)
                if struct.unpack("<I", reader.read(node + 4, 4))[0] != key:
                    raise ValueError("Actor registry changed during survey")
                actor = reader.ptr(node + 8)
                vtable = reader.ptr(actor)
                if vtable not in types:
                    try:
                        types[vtable] = reader.rtti(actor)["type"]
                    except (OSError, ValueError, UnicodeError):
                        types[vtable] = "unresolved"
                rows.append({"key": key, "actor": hex(actor), "vtable_rva": hex(vtable - game[1]),
                             "type": types[vtable]})
        if reader.ptr(manager + 0xA8) != table or reader.ptr(manager + 0xB0) != values:
            raise ValueError("Registry replaced during survey")
    finally:
        reader.close()
    result = {"pid": game[0], "read_only": True, "buckets": buckets,
              "reported_used": used, "enumerated": len(rows), "rows": rows}
    output = ROOT / "research/actor-registry.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Enumerated {len(rows)} actors across {len(types)} runtime types")


if __name__ == "__main__":
    main()
