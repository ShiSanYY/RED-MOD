"""List current-game asset paths that might define the pet equipment UI."""

import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
GAME = Path(r"E:\Steam\steamapps\common\Crimson Desert")
sys.path.insert(0, str(ROOT.parent / "冥想功能/tools"))
from pamt_readonly import parse_pamt  # noqa: E402


def main():
    rows = []
    for directory in sorted(GAME.iterdir()):
        if not directory.is_dir() or not directory.name.isdigit():
            continue
        index = directory / "0.pamt"
        if not index.is_file():
            continue
        for entry in parse_pamt(index, directory):
            path = entry.path.lower()
            if any(word in path for word in ("pet", "mercenary", "equip")) and any(
                word in path for word in ("ui", "script", "pascript")
            ):
                rows.append({"group": directory.name, "path": entry.path})
    output = ROOT / "research/pet-ui-assets.json"
    output.write_text(json.dumps({"read_only": True, "rows": rows}, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    print(f"Found {len(rows)} candidate asset paths")


if __name__ == "__main__":
    main()
