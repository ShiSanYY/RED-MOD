"""Read-only search for the charm in the carried player inventory bucket."""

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
CHARM_ROW = 6221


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
        table = reader.ptr(player + 0x68)
        holder = reader.ptr(table + 0xb8)
        if reader.rtti(holder)["type"] != ".?AVClientInventoryActorComponent@pa@@":
            raise ValueError("Unexpected player inventory component")
        buckets = reader.ptr(holder + 0x18)
        bucket_count = struct.unpack("<I", reader.read(holder + 0x20, 4))[0]
        if not 1 <= bucket_count <= 64:
            raise ValueError("Unexpected inventory bucket count")
        bag = reader.ptr(buckets)
        bag_type = struct.unpack("<H", reader.read(bag + 0x10, 2))[0]
        slots = reader.ptr(bag)
        slot_count = struct.unpack("<H", reader.read(bag + 8, 2))[0]
        used, capacity = struct.unpack("<HH", reader.read(bag + 0x12, 4))
        if not 0 < slot_count <= 4096 or used > slot_count or capacity > 4096:
            raise ValueError("Unexpected carried bag shape")
        scores = {}
        for stride in (0xc0, 0xc8):
            plausible = 0
            for index in range(min(slot_count, 64)):
                row = struct.unpack("<H", reader.read(slots + index * stride + 8, 2))[0]
                if row == 0xffff or row < 30000:
                    plausible += 1
            scores[stride] = plausible
        stride = 0xc8  # Verified current-build TrItemValue size, not a heuristic choice.
        if scores[stride] != min(slot_count, 64):
            raise ValueError("Current-build item layout failed its plausibility check")
        matches = []
        for index in range(slot_count):
            address = slots + index * stride
            row = struct.unpack("<H", reader.read(address + 8, 2))[0]
            if row != CHARM_ROW:
                continue
            raw = reader.read(address, min(stride, 0xc8))
            matches.append({"index": index, "address": hex(address),
                            "instance": hex(struct.unpack_from("<Q", raw)[0]),
                            "quantity": struct.unpack_from("<Q", raw, 0x10)[0],
                            "raw": raw.hex()})
        result = {"utc": datetime.now(timezone.utc).isoformat(), "pid": pid,
                  "read_only": True, "inventory": hex(holder), "bucket_count": bucket_count,
                  "bag_type": bag_type,
                  "bag_slot_count": slot_count, "bag_used": used, "bag_capacity": capacity,
                  "stride": hex(stride), "stride_scores": {hex(k): v for k, v in scores.items()},
                  "matches": matches}
    finally:
        reader.close()
    output = ROOT / "research/runtime-samples/charm-inventory.json"
    if output.exists():
        previous = json.loads(output.read_text(encoding="utf-8"))
        output.with_name(f"charm-inventory-{previous['pid']}-previous.json").write_text(
            json.dumps(previous, indent=2) + "\n", encoding="utf-8")
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    archived = output.with_name(f"charm-inventory-{pid}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json")
    archived.write_text(output.read_text(encoding="utf-8"), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "matches"} |
                     {"matches": [{k: v for k, v in m.items() if k != "raw"} for m in matches]}, indent=2))


if __name__ == "__main__":
    main()
