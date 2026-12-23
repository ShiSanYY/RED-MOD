"""Inspect the captured cat skill vtable in the unchanged game executable."""

import hashlib
import json
from pathlib import Path
import struct

import pefile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")
EXPECTED = "bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"


def main():
    data = EXE.read_bytes()
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise SystemExit("Unrecognized game executable")
    sample = json.loads((ROOT / "research/runtime-samples/cat-equipped.json").read_text(encoding="utf-8"))
    component = sample["components"]["skill"]
    vtable = struct.unpack_from("<Q", bytes.fromhex(component["raw"]))[0]
    pe = pefile.PE(data=data, fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    functions = [hex(value-base) if base <= value < base+pe.OPTIONAL_HEADER.SizeOfImage else None
                 for value in struct.unpack("<64Q", pe.get_data(vtable-base, 512))]
    refs = json.loads((ROOT / "research/SKILL_TABLE_REFS.json").read_text(encoding="utf-8"))
    ref_functions = {entry["function_rva"] for entry in refs}
    result = {"vtable_rva": hex(vtable-base), "functions": functions,
              "direct_skill_table_refs": [{"index": i, "rva": rva} for i, rva in enumerate(functions) if rva in ref_functions],
              "read_only": True, "exe_sha256": EXPECTED}
    output = ROOT / "research/cat-skill-vtable.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(result["direct_skill_table_refs"])


if __name__ == "__main__":
    main()
