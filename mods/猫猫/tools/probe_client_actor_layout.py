"""Read-only structural probe for player and nearby client actors."""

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


def inspect(reader, actor):
    out = {"actor": hex(actor), "type": reader.rtti(actor)["type"],
           "prefix": reader.read(actor, 0x80).hex()}
    table = reader.ptr(actor + 0x68)
    out["component_table"] = hex(table)
    out["components"] = []
    for slot, pointer in enumerate(struct.unpack("<64Q", reader.read(table, 512))):
        if pointer < 0x10000:
            continue
        try:
            kind = reader.rtti(pointer)["type"]
            out["components"].append({"slot": slot, "address": hex(pointer), "type": kind})
            if "CharacterControlActorComponent" in kind:
                details = {"slot": slot, "control": hex(pointer)}
                try:
                    holder = reader.ptr(pointer + 0x40)
                    string = reader.ptr(holder + 0x38)
                    details.update(holder=hex(holder), string=hex(string),
                                   string_raw=reader.read(string, 32).hex())
                except (OSError, ValueError) as exc:
                    details["error"] = str(exc)
                out.setdefault("appearance_chains", []).append(details)
        except (OSError, ValueError, UnicodeError):
            continue
    return out


def main():
    game = find_game()
    if not game:
        raise SystemExit("Game is not running")
    pid, base, size, exe = game
    if hashlib.sha256(Path(exe).read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("Unsupported EXE")
    reader = Reader(pid, base, size)
    try:
        world = reader.ptr(base + 0x6c2d9f0)
        manager = reader.ptr(world + 0x30)
        user = reader.ptr(manager + 0x58)
        player = reader.ptr(user + 0xd8)
        candidates = []
        for offset in range(0, 0x401, 8):
            try:
                data, count, cap = struct.unpack("<QII", reader.read(manager + offset, 16))
                if 16 <= cap <= 8192 and count <= cap and reader.ptr(data) == player:
                    candidates.append((cap, offset, data))
            except (OSError, ValueError):
                continue
        cap, off, data = max(candidates)
        selected = [("player", player)]
        for i in range(min(cap, 64)):
            actor = reader.ptr(data + i * 8)
            if actor < 0x10000 or actor == player:
                continue
            try:
                if reader.rtti(actor)["type"] == ".?AVClientNormalInGameActor@pa@@":
                    selected.append(("normal", actor))
                    break
            except (OSError, ValueError, UnicodeError):
                continue
        result = {"pid": pid, "array_offset": hex(off), "selected": []}
        for label, actor in selected:
            reader.close()
            reader = Reader(pid, base, size)
            result["selected"].append({"label": label, **inspect(reader, actor)})
    finally:
        reader.close()
    output = ROOT / "research/runtime-samples/client-layout.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for entry in result["selected"]:
        print(json.dumps({k: entry[k] for k in ("label", "actor", "type", "appearance_chains") if k in entry}, indent=2))
    print("Saved", output)


if __name__ == "__main__":
    main()
