"""Locate bounded code that accesses skill-entry fields in this build."""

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
            for op in ins.operands:
                if op.type==capstone.CS_OP_MEM and op.mem.disp in (0x130,0x140):
                    rows.append({"function":hex(begin),"rva":hex(ins.address),"instruction":ins.mnemonic+" "+ins.op_str})
    output=ROOT/"research/skill-key-access.json"
    output.write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8")
    print(rows[:100],len(rows))


if __name__=="__main__":
    main()
