"""Read-only search for skill 9136 in the active cat's skill-owned buffers."""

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


def main():
    sample = json.loads((ROOT / "research/runtime-samples/cat-equipped.json").read_text(encoding="utf-8"))
    game = find_game()
    if not game or game[0] != sample["pid"] or hashlib.sha256(Path(game[3]).read_bytes()).hexdigest() != EXPECTED:
        raise SystemExit("Captured game session is unavailable or executable changed")
    reader = Reader(*game[:3])
    result = {"pid": game[0], "actor": sample["actor"], "read_only": True, "buffers": []}
    try:
        actor = int(sample["actor"], 16)
        skill = reader.ptr(reader.ptr(actor + 0x68) + 30*8)
        if skill != int(sample["components"]["skill"]["address"], 16):
            raise ValueError("Cat skill component changed")
        raw = reader.read(skill, 0x100)
        for offset in (0x18, 0x20, 0x28, 0x30, 0x58, 0x80):
            ptr = struct.unpack_from("<Q", raw, offset)[0]
            if ptr < 0x10000:
                continue
            try:
                buffer = b"".join(reader.read(ptr + i, 0x100) for i in range(0, 0x3000, 0x100))
            except (OSError, ValueError):
                continue
            needle = struct.pack("<I", 9136)
            matches = [i for i in range(0, len(buffer)-3) if buffer[i:i+4] == needle]
            result["buffers"].append({"offset": hex(offset), "address": hex(ptr), "matches_9136": [hex(i) for i in matches],
                                      "start": buffer[:0x100].hex(),
                                      "contexts": [{"offset": hex(i), "raw": buffer[max(0,i-0x20):i+0x40].hex()} for i in matches[:8]]})
    finally:
        reader.close()
    output = ROOT / "research/cat-skill-buffers.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print([(b["offset"], b["matches_9136"]) for b in result["buffers"]])


if __name__ == "__main__":
    main()
