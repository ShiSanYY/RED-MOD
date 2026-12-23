"""Read-only snapshot of the player's native pet/mercenary records."""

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
CLAN = ".?AVClientMercenaryClanActorComponent@pa@@"


def main():
    game = find_game()
    if not game:
        raise SystemExit("Game is not running")
    pid, base, size, exe = game
    if hashlib.sha256(Path(exe).read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("Unsupported game EXE")
    reader = Reader(pid, base, size)
    try:
        world = reader.ptr(base + 0x6c2d9f0)
        manager = reader.ptr(world + 0x30)
        user = reader.ptr(manager + 0x58)
        player = reader.ptr(user + 0xd8)
        if reader.rtti(player)["type"] != ".?AVClientChildOnlyInGameActor@pa@@":
            raise ValueError("Player actor changed")
        table = reader.ptr(player + 0x68)
        clan = reader.ptr(table + 0x110)
        if reader.rtti(clan)["type"] != CLAN:
            raise ValueError("Slot 34 is not mercenary clan")
        header = reader.read(clan, 0x80)
        array = struct.unpack_from("<Q", header, 0x18)[0]
        count = struct.unpack_from("<I", header, 0x20)[0]
        if count > 128:
            raise ValueError("Unexpected pet record count")
        rows = []
        for index in range(count):
            pointer = reader.ptr(array + index * 8)
            if pointer < 0x10000:
                continue
            try:
                raw = reader.read(pointer, 0x180)
                try:
                    kind = reader.rtti(pointer)["type"]
                except (OSError, ValueError, UnicodeError):
                    kind = "no_verified_rtti"
                rows.append({"index": index, "address": hex(pointer),
                             "type": kind,
                             "item_id_at_0x20": struct.unpack_from("<H", raw, 0x20)[0],
                             "instance_at_0x28": hex(struct.unpack_from("<Q", raw, 0x28)[0]),
                             "state_at_0x50": struct.unpack_from("<I", raw, 0x50)[0],
                             "slot_at_0x148": struct.unpack_from("<H", raw, 0x148)[0],
                             "prefix": raw[:0x60].hex()})
                rows[-1]["actor_identity"] = hex(struct.unpack_from("<I", raw, 0x50)[0])
                gear, gear_count = struct.unpack_from("<QH", raw, 0x150)
                rows[-1]["equipment_header_raw"] = raw[0x140:0x180].hex()
                rows[-1]["equipment_count"] = gear_count
                if 0 <= gear_count <= 64 and (gear_count == 0 or gear >= 0x10000):
                    equipment = []
                    for slot in range(gear_count):
                        item = reader.read(gear + slot * 0xc8, 24)
                        if struct.unpack_from("<H", item, 8)[0] == 0xffff:
                            continue
                        equipment.append({"slot": slot,
                                          "instance": hex(struct.unpack_from("<Q", item)[0]),
                                          "item_row": struct.unpack_from("<H", item, 8)[0],
                                          "quantity": struct.unpack_from("<Q", item, 0x10)[0]})
                    rows[-1]["equipment"] = equipment
            except (OSError, ValueError, UnicodeError):
                continue
        if reader.ptr(table + 0x110) != clan or reader.ptr(clan + 0x18) != array:
            raise ValueError("Pet component changed during capture")
        result = {"utc": datetime.now(timezone.utc).isoformat(), "pid": pid,
                  "read_only": True, "player": hex(player), "clan": hex(clan),
                  "count": count, "rows": rows}
    finally:
        reader.close()
    output = ROOT / "research/runtime-samples/pet-clan.json"
    if output.exists():
        previous = json.loads(output.read_text(encoding="utf-8"))
        output.with_name(f"pet-clan-{previous['pid']}-previous.json").write_text(
            json.dumps(previous, indent=2) + "\n", encoding="utf-8")
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    output.with_name(f"pet-clan-{pid}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "rows"} |
                     {"rows": [{k: v for k, v in row.items() if k != "prefix"} for row in rows]},
                     indent=2))


if __name__ == "__main__":
    main()
