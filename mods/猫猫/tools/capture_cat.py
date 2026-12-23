"""Capture the active cat's relevant components without writing to the game."""

import argparse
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

EXPECTED_EXE_SHA256 = "bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"
SLOTS = {7: "equipment", 8: "character_control", 30: "skill", 33: "party", 35: "mercenary", 46: "docking", 55: "hierarchy"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("label")
    parser.add_argument("--key", type=int, default=3)
    args = parser.parse_args()
    game = find_game()
    if not game:
        raise SystemExit("Game is not running")
    pid, base, size, exe = game
    if hashlib.sha256(Path(exe).read_bytes()).hexdigest() != EXPECTED_EXE_SHA256:
        raise SystemExit("Unknown game executable")
    reader = Reader(pid, base, size)
    result = {"utc": datetime.now(timezone.utc).isoformat(), "pid": pid, "label": args.label,
              "read_only": True, "actor_key": args.key, "components": {}}
    try:
        manager = reader.ptr(reader.ptr(base + 0x6c2dd60) + 8)
        bucket_count = struct.unpack("<I", reader.read(manager + 0x98, 4))[0]
        buckets = reader.ptr(manager + 0xa8)
        values = reader.ptr(manager + 0xb0)
        actor = None
        for bucket in range(bucket_count):
            table = buckets + bucket * 0x100
            count = struct.unpack("<I", reader.read(table, 4))[0]
            if count > 31:
                raise ValueError("Unexpected bucket size")
            for i in range(count):
                key, index = struct.unpack("<II", reader.read(table + 8 + 8*i, 8))
                if key != args.key:
                    continue
                node = reader.ptr(values + index*8)
                if struct.unpack("<I", reader.read(node + 4, 4))[0] != key:
                    raise ValueError("Actor registry changed during scan")
                actor = reader.ptr(node + 8)
                break
            if actor:
                break
        if not actor:
            raise ValueError(f"Actor {args.key} is absent")
        result["actor"] = hex(actor)
        result["actor_type"] = reader.rtti(actor)["type"]
        components = reader.ptr(actor + 0x68)
        pointers = struct.unpack("<64Q", reader.read(components, 512))
        control = pointers[8]
        if control < 0x10000:
            result["state"] = "cat_not_deployed"
            output = ROOT / "research/runtime-samples" / f"cat-{args.label}.json"
            output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            print(f"Cat actor shell present without character control; saved {output}")
            return
        holder = reader.ptr(control + 0x40)
        string = reader.ptr(holder + 0x38)
        string_raw = reader.read(string, 32)
        length, capacity = struct.unpack_from("<QQ", string_raw, 16)
        if 0 < length <= 159 and length <= capacity <= 1048576:
            buffer = struct.unpack_from("<Q", string_raw)[0] if capacity >= 16 else string
            encoded = reader.read(buffer, length + 1)
        else:
            buffer = struct.unpack_from("<Q", string_raw)[0]
            encoded = reader.read(buffer, 160)
        appearance = encoded.split(b"\0", 1)[0].decode("ascii")
        if "/cd_m0002_00_cat/" not in appearance or not appearance.endswith(".app_xml"):
            raise ValueError(f"Actor {args.key} is not a cat")
        result["appearance"] = appearance
        for slot, name in SLOTS.items():
            pointer = pointers[slot]
            if pointer < 0x10000:
                continue
            kind = reader.rtti(pointer)["type"]
            raw = reader.read(pointer, 0x200)
            result["components"][name] = {"slot": slot, "type": kind, "address": hex(pointer), "raw": raw.hex()}
            if name == "skill":
                entries = struct.unpack_from("<Q", raw, 0x58)[0]
                count = struct.unpack_from("<I", raw, 0x60)[0]
                if not 0 < count <= 64:
                    raise ValueError("Unexpected cat skill count")
                data = b"".join(reader.read(entries + i, min(0x100, count*0x150-i))
                                for i in range(0, count*0x150, 0x100))
                result["skill_entries"] = {"address": hex(entries), "count": count, "stride": 0x150, "raw": data.hex()}
    finally:
        reader.close()
    output = ROOT / "research/runtime-samples" / f"cat-{args.label}.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{result['actor_type']} {result['actor']} saved {output}")


if __name__ == "__main__":
    main()
