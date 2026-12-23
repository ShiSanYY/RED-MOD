"""Compare two read-only captures from the same game session and player actor."""

import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("player_skill_component", "player_mercenary_component", "player_docking_component")


def load(path):
    path = Path(path).resolve()
    if not path.is_relative_to((ROOT / "research").resolve()):
        raise ValueError("Capture must be inside this Mod's research directory")
    capture = json.loads(path.read_text(encoding="utf-8"))
    if not capture.get("read_only"):
        raise ValueError("Capture is not marked read-only")
    return capture


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("before")
    parser.add_argument("after")
    args = parser.parse_args()
    before, after = load(args.before), load(args.after)
    if before["pid"] != after["pid"] or before["values"]["pointer_chain"]["actor"] != after["values"]["pointer_chain"]["actor"]:
        raise ValueError("Captures are from different game sessions or player actors")
    changes = {}
    for name in FIELDS:
        left, right = before["values"][name], after["values"][name]
        if left["address"] != right["address"]:
            raise ValueError(f"Component was replaced between captures: {name}")
        old, new = bytes.fromhex(left["raw"]), bytes.fromhex(right["raw"])
        if len(old) != len(new):
            raise ValueError(f"Component size mismatch: {name}")
        changes[name] = [{"offset": hex(offset), "before": old[offset:offset+8].hex(),
                          "after": new[offset:offset+8].hex()}
                         for offset in range(0, len(old), 8) if old[offset:offset+8] != new[offset:offset+8]]
    report = {"pid": before["pid"], "actor": before["values"]["pointer_chain"]["actor"],
              "before_utc": before["utc"], "after_utc": after["utc"], "changed_qwords": changes,
              "interpretation": "raw differences only; no field semantics inferred"}
    output = ROOT / "research/runtime-comparison.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print({name: len(rows) for name, rows in changes.items()})


if __name__ == "__main__":
    main()
