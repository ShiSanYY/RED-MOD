"""Extract only the three research assets needed for the cat-shoulder mechanism."""

import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1]
GAME = Path("E:/Steam/steamapps/common/Crimson Desert").resolve()
MEDITATION = PROJECT / "mods/冥想功能"
sys.path.insert(0, str(MEDITATION / "research/third_party/crimson-desert-unpacker/python"))
sys.path.insert(0, str(MEDITATION / "tools"))
from paz_crypto import decrypt, lz4_decompress  # noqa: E402
from pamt_readonly import parse_pamt  # noqa: E402


WANTED = {
    "gamedata/binarystaticinfo__/bin/iteminfo.staticinfoheader",
    "gamedata/binarystaticinfo__/bin/iteminfo.staticinfobody",
    "gamedata/binarystaticinfo__/bin/skill.staticinfoheader",
    "gamedata/binarystaticinfo__/bin/skill.staticinfobody",
    "aiscript/bin__/aichart.pai",
}


def main():
    matches = {}
    for group in ("0008", "0013"):
        directory = GAME / group
        for entry in parse_pamt(directory / "0.pamt", directory):
            if entry.path in WANTED:
                if entry.path in matches:
                    raise ValueError(f"Ambiguous asset: {entry.path}")
                matches[entry.path] = (group, entry)
    if set(matches) != WANTED:
        raise ValueError(f"Missing assets: {sorted(WANTED - set(matches))}")

    destination = (ROOT / "research/assets").resolve()
    report = []
    for name, (group, entry) in sorted(matches.items()):
        archive = Path(entry.paz_file).resolve()
        if not archive.is_relative_to(GAME) or archive.suffix != ".paz":
            raise ValueError(f"Unexpected source: {archive}")
        offset, stored, original, flags = entry.offset, entry.comp_size, entry.orig_size, entry.flags
        if min(offset, stored, original) < 0 or max(stored, original) > 16 * 1024 * 1024:
            raise ValueError(f"Asset exceeds research limit: {name}")
        if offset + stored > archive.stat().st_size:
            raise ValueError(f"Asset outside source archive: {name}")
        with archive.open("rb") as stream:
            stream.seek(offset)
            data = stream.read(stored)
        if len(data) != stored:
            raise ValueError(f"Short source read: {name}")
        if flags >> 20 == 3:
            data = decrypt(data, Path(name).name)
        elif flags >> 20 != 0:
            raise ValueError(f"Unsupported encryption: {name}")
        if stored != original:
            if (flags >> 16) & 15 != 2:
                raise ValueError(f"Unsupported compression: {name}")
            data = lz4_decompress(data, original)
        if len(data) != original:
            raise ValueError(f"Decoded size mismatch: {name}")
        target = (destination / group / name).resolve()
        if not target.is_relative_to(destination):
            raise ValueError(f"Unsafe output: {name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        report.append({"group": group, "path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    output = ROOT / "research/EXTRACTIONS.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Extracted and verified {len(report)} assets into {destination}")


if __name__ == "__main__":
    main()
