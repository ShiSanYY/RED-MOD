"""Read-only size survey of the current server actor registry."""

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
    try:
        manager = reader.ptr(reader.ptr(game[1] + 0x6C2DD60) + 8)
        if reader.rtti(manager)["type"] != ".?AVServerActorManager@pa@@":
            raise ValueError("Unexpected server actor manager")
        buckets, used = struct.unpack("<II", reader.read(manager + 0x98, 8))
        table = reader.ptr(manager + 0xA8)
        values = reader.ptr(manager + 0xB0)
        result = {"pid": game[0], "read_only": True, "manager": hex(manager),
                  "buckets": buckets, "used": used, "table": hex(table), "values": hex(values)}
    finally:
        reader.close()
    output = ROOT / "research/actor-manager-survey.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
