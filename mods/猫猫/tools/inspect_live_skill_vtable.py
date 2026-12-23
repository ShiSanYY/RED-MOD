"""Read-only first instructions of cat skill vtable methods in the running build."""

import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/"无限生存与风雨项链零冷却/tools"))
from memory_readonly import Reader,find_game  # noqa: E402
import capstone  # noqa: E402

EXPECTED="bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"


def main():
    game=find_game()
    if not game or hashlib.sha256(Path(game[3]).read_bytes()).hexdigest()!=EXPECTED:
        raise SystemExit("Current game build unavailable")
    pid,base,size,_=game
    methods=json.loads((ROOT/"research/cat-skill-vtable.json").read_text(encoding="utf-8"))["functions"]
    cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    cs.detail=True
    reader=Reader(pid,base,size)
    rows=[]
    try:
        for slot in range(64):
            if not methods[slot]:
                continue
            rva=int(methods[slot],16)
            start=reader.read(base+rva,0x20)
            first=list(cs.disasm(start,base+rva))
            if not first:
                continue
            target=first[0].address
            if first[0].mnemonic=="jmp" and first[0].operands[0].type==capstone.CS_OP_IMM:
                target=first[0].operands[0].imm
            if not base<=target<base+size:
                continue
            raw=b"".join(reader.read(target+i,0x100) for i in range(0,0x300,0x100))
            ins=list(cs.disasm(raw,target))
            rows.append({"slot":slot,"vtable_rva":hex(rva),"body_rva":hex(target-base),
                         "instructions":[f"{x.address-base:x} {x.mnemonic} {x.op_str}" for x in ins[:80]]})
    finally:
        reader.close()
    output=ROOT/"research/live-skill-vtable.json"
    output.write_text(json.dumps({"pid":pid,"exe_sha256":EXPECTED,"read_only":True,"methods":rows},indent=2)+"\n",encoding="utf-8")
    for row in rows:
        print(row["slot"],row["vtable_rva"],row["body_rva"])


if __name__=="__main__":
    main()
