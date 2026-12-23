"""Locate direct x64 near-call candidates to a current-build game function."""

import argparse
import json
from pathlib import Path
import re
import struct

import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("target",type=lambda x:int(x,0))
    args=parser.parse_args()
    pe=pefile.PE(str(EXE),fast_load=True)
    cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    rows=[]
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        data=section.get_data()
        for m in re.finditer(b"\xe8",data):
            offset=m.start()
            if offset+5>len(data):
                continue
            at=section.VirtualAddress+offset
            if at+5+struct.unpack_from("<i",data,offset+1)[0] != args.target:
                continue
            instruction=list(cs.disasm(data[offset:offset+5],at))
            if len(instruction)==1 and instruction[0].mnemonic=="call":
                rows.append(hex(at))
    output=ROOT/"research"/f"callers-{args.target:x}.json"
    output.write_text(json.dumps({"target":hex(args.target),"candidate_calls":rows},indent=2)+"\n",encoding="utf-8")
    print(rows)


if __name__=="__main__":
    main()
