"""Bounded, read-only snapshot before the user exits the game."""

import hashlib
import json
from pathlib import Path
import sys
from datetime import datetime, timezone

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "无限生存与风雨项链零冷却/tools"))
from memory_readonly import Reader, find_game, inspect_actor  # noqa: E402


EXPECTED_EXE_SHA256 = "bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"


def main():
    game = find_game()
    if not game:
        raise SystemExit("Game is not running")
    pid, base, size, executable = game
    if hashlib.sha256(Path(executable).read_bytes()).hexdigest() != EXPECTED_EXE_SHA256:
        raise SystemExit("Unrecognized game executable; no memory read attempted")
    reader = Reader(pid, base, size)
    result = {"utc": datetime.now(timezone.utc).isoformat(), "pid": pid, "exe_sha256": EXPECTED_EXE_SHA256,
              "read_only": True, "values": {}}

    def record(name, address, size):
        chunks = []
        for offset in range(0, size, 0x100):
            chunks.append(reader.read(address + offset, min(0x100, size - offset)))
        result["values"][name] = {"address": hex(address), "raw": b"".join(chunks).hex()}

    try:
        world = reader.ptr(base + 0x6C2D9F0)
        manager = reader.ptr(world + 0x30)
        user = reader.ptr(manager + 0x58)
        actor = reader.ptr(user + 0xD8)
        components = reader.ptr(actor + 0x68)
        skill_table = reader.ptr(base + 0x6C2E330)
        skill_array = reader.ptr(skill_table + 0x58)
        skill = reader.ptr(skill_array + 1831 * 8)
        if int.from_bytes(reader.read(skill, 4), "little") != 9136:
            raise ValueError("Runtime skill table does not match the researched build")
        result["values"]["pointer_chain"] = {"world": hex(world), "manager": hex(manager),
                                               "user": hex(user), "actor": hex(actor),
                                               "components": hex(components), "skill_table": hex(skill_table),
                                               "skill_9136": hex(skill)}
        result["values"]["actor_survey"] = inspect_actor(reader, user, actor)
        component_types = {entry["slot"]: entry for entry in result["values"]["actor_survey"]["components"]}
        for slot, name in ((30, "player_skill_component"), (34, "player_mercenary_component"),
                           (46, "player_docking_component")):
            if slot in component_types:
                record(name, int(component_types[slot]["address"], 16), 0x200)
        for owner, offsets in (("player_skill_component", (0x18, 0x20, 0x28, 0x30, 0x58, 0x80)),
                               ("player_mercenary_component", (0x18, 0x38, 0x40, 0x58, 0x60, 0xf8))):
            if owner not in result["values"]:
                continue
            raw = bytes.fromhex(result["values"][owner]["raw"])
            for offset in offsets:
                target = int.from_bytes(raw[offset:offset + 8], "little")
                if not 0x10000 < target < 0x0000800000000000:
                    continue
                try:
                    record(f"{owner}_child_{offset:x}", target, 0x100)
                except (OSError, ValueError):
                    pass
        for name, address, size in (("user", user, 0x300), ("actor", actor, 0x180),
                                    ("components", components, 0x200), ("skill_9136", skill, 0x120)):
            record(name, address, size)
    finally:
        reader.close()

    payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    samples = ROOT / "research/runtime-samples"
    samples.mkdir(parents=True, exist_ok=True)
    sample = samples / (result["utc"].replace(":", "").replace("-", "").replace("+0000", "Z") + ".json")
    sample.write_text(payload, encoding="utf-8")
    latest = ROOT / "research/runtime-snapshot.json"
    latest.write_text(payload, encoding="utf-8")
    print(f"Read-only runtime snapshot saved: {sample}")


if __name__ == "__main__":
    main()
