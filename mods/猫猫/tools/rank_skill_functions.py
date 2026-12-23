"""Rank current-build functions that manipulate 0x150-byte skill entries."""

import json
from pathlib import Path

import capstone
import pefile

ROOT=Path(__file__).resolve().parents[1]
EXE=Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")


def main():
    pe=pefile.PE(str(EXE),fast_load=True)
    pe.parse_data_directories(directories=[3])
    bounds={x.struct.BeginAddress:x.struct.EndAddress for x in pe.DIRECTORY_ENTRY_EXCEPTION}
    candidates=sorted({int(x["function"],16) for x in json.loads((ROOT/"research/skill-stride-exe.json").read_text(encoding="utf-8"))})
    cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    cs.detail=True
    rows=[]
    for begin in candidates:
        end=bounds.get(begin)
        if not end or end-begin>0x20000:
            continue
        ins=list(cs.disasm(pe.get_data(begin,end-begin),begin))
        calls=[x.operands[0].imm for x in ins if x.mnemonic=="call" and x.operands and x.operands[0].type==capstone.CS_OP_IMM]
        interesting={hex(x):calls.count(x) for x in (0x5fcb90,0x5e9dc0,0x1e32f80,0x1e32680,0x2137890,0x2137220) if x in calls}
        writes=[f"{x.address:x} {x.mnemonic} {x.op_str}" for x in ins if x.mnemonic in ("mov","inc","dec","add","sub") and x.operands and x.operands[0].type==capstone.CS_OP_MEM and x.operands[0].mem.disp==0x60]
        if interesting or writes:
            rows.append({"function":hex(begin),"size":end-begin,"interesting_calls":interesting,"writes_0x60":writes[:8]})
    output=ROOT/"research/ranked-skill-functions.json"
    output.write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8")
    for x in rows:
        print(x)


if __name__=="__main__":
    main()
