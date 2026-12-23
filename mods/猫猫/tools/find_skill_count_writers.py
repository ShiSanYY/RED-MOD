"""Find current-build instructions that write the cat skill list count."""

import json
from pathlib import Path

import capstone
import pefile

ROOT=Path(__file__).resolve().parents[1]
EXE=Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")


def main():
    pe=pefile.PE(str(EXE),fast_load=True)
    pe.parse_data_directories(directories=[3])
    cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    cs.detail=True
    rows=[]
    for entry in pe.DIRECTORY_ENTRY_EXCEPTION:
        begin,end=entry.struct.BeginAddress,entry.struct.EndAddress
        if not 0x2b00000<=begin<0x2b40000 or end-begin>0x20000:
            continue
        for ins in cs.disasm(pe.get_data(begin,end-begin),begin):
            if ins.mnemonic not in ("inc","dec","add","sub","mov") or not ins.operands:
                continue
            op=ins.operands[0]
            if op.type==capstone.CS_OP_MEM and op.mem.disp==0x60 and op.mem.base not in (capstone.x86.X86_REG_RSP,capstone.x86.X86_REG_RBP):
                rows.append({"function":hex(begin),"rva":hex(ins.address),"instruction":ins.mnemonic+" "+ins.op_str})
    output=ROOT/"research/skill-count-writers.json"
    output.write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8")
    print(rows)


if __name__=="__main__":
    main()
