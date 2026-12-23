"""Show verified function context around direct-call candidates."""

import argparse
import bisect
import json
from pathlib import Path

import capstone
import pefile

ROOT=Path(__file__).resolve().parents[1]
EXE=Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("target",type=lambda x:int(x,0))
    args=parser.parse_args()
    callers=json.loads((ROOT/"research"/f"callers-{args.target:x}.json").read_text(encoding="utf-8"))["candidate_calls"]
    pe=pefile.PE(str(EXE),fast_load=True)
    pe.parse_data_directories(directories=[3])
    bounds=sorted((x.struct.BeginAddress,x.struct.EndAddress) for x in pe.DIRECTORY_ENTRY_EXCEPTION)
    starts=[x[0] for x in bounds]
    cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    for candidate in callers:
        at=int(candidate,16)
        idx=bisect.bisect_right(starts,at)-1
        begin,end=bounds[idx]
        if not begin<=at<end:
            print(candidate,"no bounds")
            continue
        print(f"CALL {candidate} function {begin:x}-{end:x}")
        if end-begin>0x10000:
            continue
        ins=list(cs.disasm(pe.get_data(begin,end-begin),begin))
        hits=[i for i,x in enumerate(ins) if x.address==at]
        if not hits:
            continue
        for x in ins[max(0,hits[0]-12):hits[0]+10]:
            print(f" {x.address:x} {x.mnemonic} {x.op_str}")


if __name__=="__main__":
    main()
