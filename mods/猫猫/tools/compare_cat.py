"""Report changed bytes in two read-only cat captures from one game session."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("before")
    parser.add_argument("after")
    args = parser.parse_args()
    path = ROOT / "research/runtime-samples"
    before = json.loads((path / f"cat-{args.before}.json").read_text(encoding="utf-8"))
    after = json.loads((path / f"cat-{args.after}.json").read_text(encoding="utf-8"))
    if before["pid"] != after["pid"] or before["actor"] != after["actor"]:
        raise ValueError("Captures do not belong to the same cat in the same game session")
    result = {"pid": before["pid"], "actor": before["actor"], "before": args.before, "after": args.after, "changes": {}}
    for name, entry in before["components"].items():
        other = after["components"].get(name)
        if not other or entry["address"] != other["address"] or entry["type"] != other["type"]:
            result["changes"][name] = "component_replaced"
            continue
        old, new = bytes.fromhex(entry["raw"]), bytes.fromhex(other["raw"])
        result["changes"][name] = [
            {"offset": hex(i), "before": old[i:i+8].hex(), "after": new[i:i+8].hex()}
            for i in range(0, min(len(old), len(new)), 8) if old[i:i+8] != new[i:i+8]
        ]
    output = path / f"cat-{args.before}-to-{args.after}.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print({name: len(changes) if isinstance(changes, list) else changes for name, changes in result["changes"].items()})


if __name__ == "__main__":
    main()
