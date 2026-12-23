"""Read-only RTTI survey of one enumerated server actor."""

import argparse
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "无限生存与风雨项链零冷却/tools"))
from memory_readonly import Reader, find_game  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("key", type=int)
    args = parser.parse_args()
    registry = json.loads((ROOT / "research/actor-registry.json").read_text(encoding="utf-8"))
    matches = [row for row in registry["rows"] if row["key"] == args.key]
    if len(matches) != 1:
        raise ValueError("Actor key is not unique in the captured registry")
    game = find_game()
    if not game or game[0] != registry["pid"]:
        raise SystemExit("Captured game session is not running")
    reader = Reader(*game[:3])
    actor = int(matches[0]["actor"], 16)
    result = {"pid": game[0], "key": args.key, "actor": hex(actor), "read_only": True, "components": []}
    try:
        if reader.rtti(actor)["type"] != matches[0]["type"]:
            raise ValueError("Actor type changed")
        table = reader.ptr(actor + 0x68)
        pointers = struct.unpack("<64Q", reader.read(table, 512))
        for slot, pointer in enumerate(pointers):
            if pointer < 0x10000:
                continue
            try:
                kind = reader.rtti(pointer)
            except (OSError, ValueError, UnicodeError):
                continue
            result["components"].append({"slot": slot, "address": hex(pointer), "type": kind["type"]})
    finally:
        reader.close()
    output = ROOT / f"research/server-actor-{args.key}.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print([(c["slot"], c["type"]) for c in result["components"]])


if __name__ == "__main__":
    main()
