"""Find instruction-verified 0x150 skill-entry strides in the current EXE."""

import bisect
import hashlib
import json
from pathlib import Path

import capstone
import pefile

ROOT=Path(__file__).resolve().parents[1]
EXE=Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")
EXPECTED="bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e"


def main():
    blob=EXE.read_bytes()
    if hashlib.sha256(blob).hexdigest()!=EXPECTED:
        raise SystemExit("Unrecognized game executable")
    pe=pefile.PE(data=blob,fast_load=True)
    pe.parse_data_directories(directories=[3])
    bounds=sorted((x.struct.BeginAddress,x.struct.EndAddress) for x in pe.DIRECTORY_ENTRY_EXCEPTION)
    starts=[x[0] for x in bounds]
    cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    cs.detail=True
    needle=(0x150).to_bytes(4,"little")
    rows=[]
    for section in pe.sections:
        if not section.Characteristics&0x20000000:
            continue
        data=section.get_data()
        pos=0
        while (pos:=data.find(needle,pos))>=0:
            at=section.VirtualAddress+pos
            index=bisect.bisect_right(starts,at)-1
            if index>=0 and bounds[index][0]<=at<bounds[index][1]:
                for begin in range(max(0,pos-10),pos):
                    if data[begin] not in range(0x40,0x50) and data[begin]!=0x69:
                        continue
                    instructions=list(cs.disasm(data[begin:pos+4],section.VirtualAddress+begin))
                    if len(instructions)!=1:
                        continue
                    ins=instructions[0]
                    if ins.mnemonic=="imul" and any(op.type==capstone.CS_OP_IMM and op.imm==0x150 for op in ins.operands):
                        rows.append({"function":hex(bounds[index][0]),"rva":hex(ins.address),"instruction":ins.mnemonic+" "+ins.op_str})
                        break
            pos+=1
    output=ROOT/"research/skill-stride-exe.json"
    output.write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8")
    print(len(rows),"instructions in",len({x['function'] for x in rows}),"functions")
    print(rows[:80])


if __name__=="__main__":
    main()
