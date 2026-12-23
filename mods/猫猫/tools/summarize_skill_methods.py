"""Summarize captured cat skill virtual methods in the unchanged EXE."""

import bisect
import hashlib
import json
from pathlib import Path

import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")
EXPECTED = "bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"


def main():
    data = EXE.read_bytes()
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise SystemExit("Unrecognized game executable")
    pe = pefile.PE(data=data, fast_load=True)
    pe.parse_data_directories(directories=[3])
    bounds = sorted((x.struct.BeginAddress, x.struct.EndAddress) for x in pe.DIRECTORY_ENTRY_EXCEPTION)
    starts = [x[0] for x in bounds]
    methods = json.loads((ROOT / "research/cat-skill-vtable.json").read_text(encoding="utf-8"))["functions"]
    cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    cs.detail = True
    rows = []
    for slot, value in enumerate(methods):
        if not value:
            continue
        rva = int(value, 16)
        index = bisect.bisect_right(starts, rva)-1
        if index < 0 or not bounds[index][0] <= rva < bounds[index][1]:
            continue
        begin, end = bounds[index]
        if end-begin > 0x4000:
            continue
        instructions = list(cs.disasm(pe.get_data(begin, end-begin), begin))
        calls = [hex(i.operands[0].imm) for i in instructions if i.mnemonic == "call" and i.operands and i.operands[0].type == capstone.CS_OP_IMM]
        accesses = []
        for i in instructions:
            for op in i.operands:
                if op.type == capstone.CS_OP_MEM and 0x50 <= op.mem.disp <= 0x90:
                    accesses.append(f"{i.mnemonic} {i.op_str}")
        rows.append({"slot": slot, "rva": value, "begin": hex(begin), "end": hex(end), "size": end-begin,
                     "calls": calls, "component_offsets": accesses})
    output = ROOT / "research/cat-skill-methods.json"
    output.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    for row in rows:
        print(row["slot"], row["rva"], row["size"], len(row["calls"]), row["component_offsets"][:4])


if __name__ == "__main__":
    main()
