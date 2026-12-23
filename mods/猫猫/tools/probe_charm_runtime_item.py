"""Read-only inspect runtime item-table fields used by native slot selection."""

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
ITEM_ROW = 6221


def main():
    game = find_game()
    if not game:
        raise SystemExit("Game is not running")
    pid, base, size, exe = game
    if hashlib.sha256(Path(exe).read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("Unsupported game EXE")
    reader = Reader(pid, base, size)
    try:
        table = reader.ptr(base + 0x6c2e2e8)
        count = struct.unpack("<I", reader.read(table + 8, 4))[0]
        if not ITEM_ROW < count < 100000:
            raise ValueError("Item table count changed")
        array = reader.ptr(table + 0x58)
        record = reader.ptr(array + ITEM_ROW * 8)
        if record < 0x10000:
            raise ValueError("Charm runtime row unavailable")
        fragment = reader.read(record + 0x260, 0x1e0)
        result = {"pid": pid, "read_only": True, "item_row": ITEM_ROW,
                  "table": hex(table), "record": hex(record),
                  "special_slot_pointer": hex(struct.unpack("<Q", reader.read(record + 0x270, 8))[0]),
                  "default_slot": struct.unpack("<H", reader.read(record + 0x428, 2))[0],
                  "slot_choices": list(struct.unpack("<8H", reader.read(record + 0x428, 16))),
                  "fragment_0x260_0x440": fragment.hex()}
    finally:
        reader.close()
    output = ROOT / "research/runtime-samples/charm-runtime-item.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "fragment_0x260_0x440"}, indent=2))


if __name__ == "__main__":
    main()
