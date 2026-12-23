"""Bounded read-only scan for skill-entry stride references in live game code."""

import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/"无限生存与风雨项链零冷却/tools"))
from memory_readonly import Reader,find_game  # noqa: E402
import capstone  # noqa: E402
import pefile  # noqa: E402

EXPECTED="bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"
START=0x10200000
LENGTH=0x80000


def main():
    game=find_game()
    if not game or hashlib.sha256(Path(game[3]).read_bytes()).hexdigest()!=EXPECTED:
        raise SystemExit("Current game build unavailable")
    pid,base,size,_=game
    data=bytearray()
    unreadable=[]
    for chunk in range(0,LENGTH,0x10000):
        reader=Reader(pid,base,size)
        try:
            for offset in range(chunk,chunk+0x10000,0x100):
                try:
                    data+=reader.read(base+START+offset,0x100)
                except OSError:
                    data+=b"\0"*0x100
                    unreadable.append(hex(START+offset))
        finally:
            reader.close()
    cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    cs.detail=True
    needle=struct.pack("<I",0x150)
    rows=[]
    pos=0
    while (pos:=data.find(needle,pos))>=0:
        instruction=None
        for begin in range(max(0,pos-12),pos+1):
            candidate=list(cs.disasm(data[begin:pos+6],START+begin))
            for ins in candidate:
                if ins.address<=START+pos<ins.address+ins.size and ins.mnemonic=="imul" and any(op.type==capstone.CS_OP_IMM and op.imm==0x150 for op in ins.operands):
                    instruction=ins
                    break
            if instruction:
                break
        if instruction:
            rows.append({"rva":hex(instruction.address),"instruction":instruction.mnemonic+" "+instruction.op_str,
                         "near_raw":data[max(0,pos-64):pos+96].hex()})
        pos+=1
    pe=pefile.PE(game[3],fast_load=True)
    pe.parse_data_directories(directories=[3])
    functions=[]
    for entry in pe.DIRECTORY_ENTRY_EXCEPTION:
        begin,end=entry.struct.BeginAddress,entry.struct.EndAddress
        if not START<=begin<end<=START+LENGTH or end-begin>0x10000:
            continue
        instructions=list(cs.disasm(data[begin-START:end-START],begin))
        writes=[]
        for ins in instructions:
            if ins.mnemonic not in ("mov","inc","dec","add","sub") or not ins.operands:
                continue
            op=ins.operands[0]
            if op.type==capstone.CS_OP_MEM and op.mem.disp==0x60 and op.mem.base not in (capstone.x86.X86_REG_RSP,capstone.x86.X86_REG_RBP):
                writes.append(f"{ins.address:x} {ins.mnemonic} {ins.op_str}")
        stride=[f"{ins.address:x} {ins.mnemonic} {ins.op_str}" for ins in instructions
                if ins.mnemonic=="imul" and any(op.type==capstone.CS_OP_IMM and op.imm==0x150 for op in ins.operands)]
        if writes or stride:
            functions.append({"begin":hex(begin),"end":hex(end),"writes_0x60":writes,"stride_0x150":stride})
    result={"pid":pid,"start_rva":hex(START),"length":LENGTH,"read_only":True,"unreadable_pages":unreadable,"imul_0x150":rows,"functions":functions}
    output=ROOT/"research/live-skill-code-scan.json"
    output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print("stride",len(rows),"functions",len(functions))
    for function in functions:
        print(function)


if __name__=="__main__":
    main()
