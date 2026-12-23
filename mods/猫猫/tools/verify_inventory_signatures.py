"""Check published inventory entry signatures against the current EXE, read-only."""

import hashlib
import json
from pathlib import Path
import re

import pefile


ROOT = Path(__file__).resolve().parents[1]
EXE = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")
EXPECTED = "bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"

# Source: XeTrinityz/Trinity, src/game/offsets.h (read 2026-09-15).
# These are research candidates, not addresses used by a runnable Mod.
PATTERNS = {
    "holder_insert": "48 89 5C 24 ? 4C 89 44 24 ? 48 89 54 24 ? 48 89 4C 24 ? 55 56 57 41 54 41 55 41 56 41 57 48 8D AC 24 ? ? ? ? 48 81 EC F0 02 00 00",
    "inventory_commit": "4C 89 44 24 ? 48 89 54 24 ? 48 89 4C 24 ? 55 53 56 57 41 54 41 55 41 56 41 57 48 8D 6C 24 ? 48 81 EC 48 01 00 00 4D 8B D0 48 8B D1",
    "item_value_ctor": "48 89 5C 24 ? 48 89 4C 24 ? 55 56 57 41 54 41 55 41 56 41 57 48 8B EC 48 83 EC 60 4C 8B EA",
    "commit_placement": "48 89 5C 24 ? 4C 89 44 24 ? 55 56 57 48 83 EC 30 41 0F B7 59",
    "free_placements": "48 89 5C 24 ? 57 48 83 EC 20 48 89 CB 48 8B 09 48 85 C9 74 ? 31 FF 39 7B ? 76 ? 0F 1F 40 ? 89 F8 48 69 C8 D8 00 00 00",
    "item_value_dtor": "48 89 5C 24 ? 48 89 74 24 ? 48 89 4C 24 ? 57 48 83 EC 20 48 89 CB 48 8B 89 ? ? ? ? BF 03 02 00 00 31 F6",
}


def compile_signature(pattern):
    return re.compile(b"".join(b"." if token == "?" else re.escape(bytes.fromhex(token))
                               for token in pattern.split()), re.DOTALL)


def main():
    digest = hashlib.sha256(EXE.read_bytes()).hexdigest()
    if digest != EXPECTED:
        raise SystemExit(f"Unsupported EXE: {digest}")
    pe = pefile.PE(str(EXE), fast_load=True)
    result = {"exe_sha256": digest, "source": "https://github.com/XeTrinityz/Trinity/blob/master/src/game/offsets.h", "matches": {}}
    for name, pattern in PATTERNS.items():
        regex = compile_signature(pattern)
        hits = []
        for section in pe.sections:
            if not section.Characteristics & 0x20000000:
                continue
            for match in regex.finditer(section.get_data()):
                hits.append(hex(section.VirtualAddress + match.start()))
        result["matches"][name] = hits
    output = ROOT / "research/inventory-signatures-2850.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
