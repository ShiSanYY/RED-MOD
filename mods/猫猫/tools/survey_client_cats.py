"""Read-only survey of live client cat actors and their equipment components."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "无限生存与风雨项链零冷却/tools"))
from memory_readonly import Reader, find_game  # noqa: E402

EXPECTED = "bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"
CONTROL = ".?AVClientCharacterControlActorComponent@pa@@"
EQUIP = ".?AVClientEquipSlotActorComponent@pa@@"


def appearance(reader, actor):
    table = reader.ptr(actor + 0x68)
    pointers = struct.unpack("<64Q", reader.read(table, 512))
    components = {}
    for slot, pointer in enumerate(pointers):
        if pointer < 0x10000:
            continue
        try:
            kind = reader.rtti(pointer)["type"]
        except (OSError, ValueError, UnicodeError):
            continue
        if kind == CONTROL:
            components["control"] = (slot, pointer)
        elif kind == EQUIP:
            components["equipment"] = (slot, pointer)
    if "control" not in components:
        return None
    control = components["control"][1]
    holder = reader.ptr(control + 0x40)
    string = reader.ptr(holder + 0x38)
    buffer = reader.ptr(string)
    if buffer < 0x10000:
        return None
    path = reader.read(buffer, 160).split(b"\0", 1)[0].decode("ascii")
    if not path.endswith(".app_xml"):
        return None
    return {"actor": hex(actor), "appearance": path,
            "components": {name: {"slot": slot, "address": hex(ptr)}
                           for name, (slot, ptr) in components.items()},
            "identity": hex(struct.unpack("<I", reader.read(actor + 0x60, 4))[0])}


def main():
    game = find_game()
    if not game:
        raise SystemExit("Game is not running")
    pid, base, size, exe = game
    if hashlib.sha256(Path(exe).read_bytes()).hexdigest() != EXPECTED:
        raise SystemExit("Unknown executable")
    reader = Reader(pid, base, size)
    try:
        resolved = None
        for anchor in (0x6c29760, 0x6c2d9f0, 0x6c297b8):
            try:
                world = reader.ptr(base + anchor)
                manager = reader.ptr(world + 0x30)
                user = reader.ptr(manager + 0x58)
                player = reader.ptr(user + 0xd8)
                if reader.rtti(manager)["type"] == ".?AVClientActorManager@pa@@" and \
                   reader.rtti(player)["type"] == ".?AVClientChildOnlyInGameActor@pa@@":
                    resolved = (anchor, manager, user, player)
                    break
            except (OSError, ValueError, UnicodeError):
                continue
        if resolved is None:
            raise ValueError("No verified live client actor manager")
        anchor, manager, user, player = resolved
        candidates = []
        for offset in range(0, 0x401, 8):
            try:
                data, count, capacity = struct.unpack("<QII", reader.read(manager + offset, 16))
                if not 16 <= capacity <= 8192 or count > capacity:
                    continue
                if reader.ptr(data) == player:
                    candidates.append((capacity, offset, data))
            except (OSError, ValueError):
                continue
        if not candidates:
            raise ValueError("No player-first client actor array")
        capacity, offset, data = max(candidates)
        live_count = struct.unpack("<I", reader.read(manager + offset + 8, 4))[0]
        scan_count = min(live_count if live_count else capacity, 1024)
        raw = b"".join(reader.read(data + index, min(512, scan_count * 8 - index))
                       for index in range(0, scan_count * 8, 512))
        actors = struct.unpack(f"<{scan_count}Q", raw)
        cats = []
        path_examples = []
        appearance_count = 0
        types = {}
        type_by_vtable = {}
        seen = set()
        for index, actor in enumerate(actors):
            if reader.bytes_read > 45000:
                reader.close()
                reader = Reader(pid, base, size)
            if actor < 0x10000 or actor in seen:
                continue
            seen.add(actor)
            try:
                vtable = reader.ptr(actor)
                kind = type_by_vtable.get(vtable)
                if kind is None:
                    kind = reader.rtti(actor)["type"]
                    type_by_vtable[vtable] = kind
                types[kind] = types.get(kind, 0) + 1
                if kind not in (".?AVClientChildOnlyInGameActor@pa@@",
                                ".?AVClientNormalInGameActor@pa@@"):
                    continue
                entry = appearance(reader, actor)
                if entry:
                    appearance_count += 1
                    entry["array_index"] = index
                    if len(path_examples) < 12:
                        path_examples.append({"index": index, "path": entry["appearance"]})
                    if "cat" in entry["appearance"].lower():
                        cats.append(entry)
            except (OSError, ValueError, UnicodeError):
                continue
        if reader.bytes_read > 65000:
            reader.close()
            reader = Reader(pid, base, size)
        if reader.ptr(manager + offset) != data or reader.ptr(user + 0xd8) != player:
            raise ValueError("Actor list changed during capture")
        result = {"utc": datetime.now(timezone.utc).isoformat(), "pid": pid,
                  "read_only": True, "manager_anchor": hex(anchor),
                  "array_offset": hex(offset), "array_capacity": capacity,
                  "array_count_sample": live_count, "scan_count": scan_count,
                  "unique_actors": len(seen), "appearance_count": appearance_count,
                  "path_examples": path_examples, "types": types, "cats": cats}
    finally:
        reader.close()
    output = ROOT / "research/runtime-samples/client-cats.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    archival = ROOT / "research/runtime-samples" / f"client-cats-{pid}.json"
    archival.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"pid": pid, "unique_actors": len(seen),
                      "appearance_count": appearance_count,
                      "path_examples": path_examples, "types": types,
                      "cats": cats}, indent=2))


if __name__ == "__main__":
    main()
