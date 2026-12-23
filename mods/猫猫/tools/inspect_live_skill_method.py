"""Read-only disassembly of a bounded live skill-method jump target."""

import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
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
    reader=Reader(pid,base,size)
    result={"pid":pid,"exe_sha256":EXPECTED,"read_only":True,"sites":[]}
    cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    cs.detail=True
    try:
        for rva in (0x2b25510,0x10254c40):
            raw=b"".join(reader.read(base+rva+i,0x100) for i in range(0,0x400,0x100))
            ins=list(cs.disasm(raw,base+rva))
            result["sites"].append({"rva":hex(rva),"raw_start":raw[:64].hex(),"instructions":[f"{x.address-base:x} {x.mnemonic} {x.op_str}" for x in ins[:50]]})
    finally:
        reader.close()
    output=ROOT/"research/live-skill-method.json"
    output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    for site in result["sites"]:
        print(site["rva"],site["instructions"][:5])


if __name__=="__main__":
    main()
