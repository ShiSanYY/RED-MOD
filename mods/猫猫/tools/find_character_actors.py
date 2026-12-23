"""Find live actors with character-control components without changing game state."""

import collections
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "无限生存与风雨项链零冷却/tools"))
from memory_readonly import Reader, find_game  # noqa: E402


def main():
    registry = json.loads((ROOT / "research/actor-registry.json").read_text(encoding="utf-8"))
    game = find_game()
    if not game or game[0] != registry["pid"]:
        raise SystemExit("Captured game session is not running")
    reader = Reader(*game[:3])
    characters = []
    try:
        for row in registry["rows"]:
            actor = int(row["actor"], 16)
            try:
                table = reader.ptr(actor + 0x68)
                control = reader.ptr(table + 8 * 8)
                if control < 0x10000:
                    continue
                kind = reader.rtti(control)["type"]
            except (OSError, ValueError, UnicodeError):
                continue
            if "CharacterControlActorComponent" in kind:
                entry = {"key": row["key"], "actor": row["actor"],
                         "actor_type": row["type"], "control": hex(control), "control_type": kind}
                try:
                    holder = reader.ptr(control + 0x40)
                    string = reader.ptr(holder + 0x38)
                    raw = reader.read(string, 32)
                    length, capacity = struct.unpack_from("<QQ", raw, 16)
                    if 0 < length <= 159 and length <= capacity <= 1048576:
                        buffer = struct.unpack_from("<Q", raw)[0] if capacity >= 16 else string
                        encoded = reader.read(buffer, length + 1)
                    else:
                        buffer = struct.unpack_from("<Q", raw)[0]
                        encoded = reader.read(buffer, 160)
                    path = encoded.split(b"\0", 1)[0].decode("ascii")
                    if not path.startswith("character/appearance/") or not path.endswith(".app_xml"):
                        raise ValueError("Unexpected appearance path")
                    entry["appearance"] = path
                except (OSError, ValueError, UnicodeError):
                    pass
                characters.append(entry)
    finally:
        reader.close()
    output = ROOT / "research/character-actors.json"
    output.write_text(json.dumps({"pid": game[0], "read_only": True, "characters": characters}, indent=2) + "\n", encoding="utf-8")
    print(len(characters), collections.Counter(x["control_type"] for x in characters))


if __name__ == "__main__":
    main()
