"""Classify only pointer-sized fields in the captured pet-related components."""

import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "无限生存与风雨项链零冷却/tools"))
from memory_readonly import Reader, find_game  # noqa: E402


def main():
    capture = json.loads((ROOT / "research/runtime-snapshot.json").read_text(encoding="utf-8"))
    game = find_game()
    if not game or game[0] != capture["pid"]:
        raise SystemExit("Captured game session is no longer running")
    reader = Reader(*game[:3])
    result = {"pid": game[0], "read_only": True, "candidates": []}
    try:
        names = ["player_skill_component", "player_mercenary_component", "player_docking_component"]
        names += sorted(key for key in capture["values"] if key.startswith("player_mercenary_component_child_"))
        for name in names:
            item = capture["values"][name]
            address = int(item["address"], 16)
            raw = bytes.fromhex(item["raw"])
            if reader.read(address, 8) != raw[:8]:
                continue
            for offset in range(0, len(raw), 8):
                pointer = struct.unpack_from("<Q", raw, offset)[0]
                if not 0x10000 < pointer < 0x0000800000000000:
                    continue
                try:
                    kind = reader.rtti(pointer)
                except (OSError, ValueError, UnicodeError):
                    continue
                result["candidates"].append({"source": name, "offset": hex(offset),
                                             "address": hex(pointer), "rtti": kind})
    finally:
        reader.close()
    output = ROOT / "research/pet-pointer-candidates.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Classified {len(result['candidates'])} bounded pointer candidates")


if __name__ == "__main__":
    main()
