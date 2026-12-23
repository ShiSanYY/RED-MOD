"""Read-only, bounded equipment record capture for the verified deployed cat."""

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

EXPECTED = "bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"
CAT_PATH = "cd_m0002_00_cat_kitten_0001_00003.app_xml"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("label")
    args = parser.parse_args()
    game = find_game()
    if not game:
        raise SystemExit("Game is not running")
    pid, base, size, exe = game
    if hashlib.sha256(Path(exe).read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("Unsupported game EXE")
    survey = json.loads((ROOT / "research/runtime-samples/client-cats.json").read_text(encoding="utf-8"))
    if survey["pid"] != pid:
        raise ValueError("Client cat survey belongs to a different game process")
    matches = [c for c in survey["cats"] if c["appearance"].endswith(CAT_PATH)
               and int(c["identity"], 16) & 0xff == 3]
    if len(matches) != 1:
        raise ValueError("Expected one verified deployed cat")
    cat = matches[0]
    actor = int(cat["actor"], 16)
    equip = int(cat["components"]["equipment"]["address"], 16)
    reader = Reader(pid, base, size)
    try:
        if reader.rtti(actor)["type"] not in (
                ".?AVClientNormalInGameActor@pa@@", ".?AVClientChildOnlyInGameActor@pa@@"):
            raise ValueError("Cat actor changed")
        table = reader.ptr(actor + 0x68)
        if reader.ptr(table + 7 * 8) != equip:
            raise ValueError("Cat equipment component changed")
        if reader.rtti(equip)["type"] != ".?AVClientEquipSlotActorComponent@pa@@":
            raise ValueError("Unexpected equipment type")
        layouts = []
        for offset in (0x88, 0x90):
            for stride in (0xc8, 0xd0):
                layout = {"container_offset": hex(offset), "stride": hex(stride)}
                try:
                    container = reader.ptr(equip + offset)
                    entries = reader.ptr(container + 8)
                    count = struct.unpack("<I", reader.read(container + 0x10, 4))[0]
                    if not 0 <= count <= 32:
                        raise ValueError("Unexpected equipment count")
                    rows = []
                    for index in range(count):
                        raw = reader.read(entries + index * stride, stride)
                        rows.append({"index": index, "item_row": struct.unpack_from("<H", raw, 8)[0],
                                     "slot": struct.unpack_from("<H", raw, stride - 8)[0],
                                     "raw": raw.hex()})
                    layout.update(container=hex(container), count=count, rows=rows)
                except (OSError, ValueError) as exc:
                    layout["error"] = str(exc)
                layouts.append(layout)
        result = {"utc": datetime.now(timezone.utc).isoformat(), "pid": pid,
                  "read_only": True, "cat": cat, "equip": hex(equip), "layouts": layouts}
    finally:
        reader.close()
    output = ROOT / "research/runtime-samples" / f"client-cat-equipment-{args.label}.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"pid": pid, "cat": cat["actor"], "layouts":
                      [{k: v for k, v in l.items() if k != "rows"} |
                       {"items": [(r["item_row"], r["slot"]) for r in l.get("rows", [])]}
                       for l in layouts]}, indent=2))


if __name__ == "__main__":
    main()
