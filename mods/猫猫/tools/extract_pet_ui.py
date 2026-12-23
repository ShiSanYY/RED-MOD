"""Copy selected pet/equipment UI assets from the current game into this Mod."""

import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1]
GAME = Path(r"E:\Steam\steamapps\common\Crimson Desert").resolve()
MEDITATION = PROJECT / "mods/冥想功能"
sys.path.insert(0, str(MEDITATION / "research/third_party/crimson-desert-unpacker/python"))
sys.path.insert(0, str(MEDITATION / "tools"))
from paz_crypto import decrypt, lz4_decompress  # noqa: E402
from pamt_readonly import parse_pamt  # noqa: E402

WANTED = {
    "ui/xml/gamemain/play/petview.html",
    "ui/xml/gamemain/play/petview.css",
    "ui/xml/gamemain/play/inventoryequipmentpanel.html",
    "ui/xml/gamemain/play/mercenarymanagementpanel.html",
    "ui/xml/gamemain/play/mercenarymoveitempanel.html",
    "ui/xml/gamemain/template/pet.thtml",
}


def main():
    directory = GAME / "0012"
    matches = {entry.path: entry for entry in parse_pamt(directory / "0.pamt", directory)
               if entry.path in WANTED}
    if set(matches) != WANTED:
        raise ValueError(f"Missing pet UI assets: {sorted(WANTED - set(matches))}")
    destination = (ROOT / "research/assets/0012").resolve()
    report = []
    for name, entry in sorted(matches.items()):
        archive = Path(entry.paz_file).resolve()
        if not archive.is_relative_to(GAME) or archive.suffix != ".paz":
            raise ValueError(f"Unexpected source: {archive}")
        offset, stored, original, flags = entry.offset, entry.comp_size, entry.orig_size, entry.flags
        if min(offset, stored, original) < 0 or max(stored, original) > 2 * 1024 * 1024:
            raise ValueError(f"Pet UI asset exceeds research limit: {name}")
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
        target = (destination / name).resolve()
        if not target.is_relative_to(destination):
            raise ValueError(f"Unsafe output: {name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        report.append({"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    output = ROOT / "research/PET_UI_EXTRACTIONS.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Copied {len(report)} pet UI assets into this Mod")


if __name__ == "__main__":
    main()
