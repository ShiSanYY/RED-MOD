"""Dump one bounded skill virtual method for offline review."""

import argparse
import bisect
import json
from pathlib import Path

import capstone
import pefile

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("slot", type=int, nargs="?")
    parser.add_argument("--rva", type=lambda x: int(x, 0))
    parser.add_argument("--bytes", type=lambda x: int(x, 0), help="Explicit bounded range for split unwind records")
    args = parser.parse_args()
    methods = json.loads((ROOT / "research/cat-skill-vtable.json").read_text(encoding="utf-8"))["functions"]
    target = args.rva if args.rva is not None else int(methods[args.slot], 16)
    pe = pefile.PE(str(EXE), fast_load=True)
    pe.parse_data_directories(directories=[3])
    bounds = sorted((x.struct.BeginAddress, x.struct.EndAddress) for x in pe.DIRECTORY_ENTRY_EXCEPTION)
    index = bisect.bisect_right([x[0] for x in bounds], target)-1
    begin,end=bounds[index]
    if args.bytes is not None:
        if args.rva is None or not 1 <= args.bytes <= 0x10000:
            raise ValueError("Explicit range requires --rva and 1..65536 bytes")
        begin, end = target, target + args.bytes
    if not begin <= target < end or end-begin > 0x10000:
        raise ValueError("Unexpected method bounds")
    cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    output=ROOT / "research" / (f"skill-function-{target:x}.txt" if args.rva is not None else f"skill-method-{args.slot}.txt")
    output.write_text("\n".join(f"{i.address:08x} {i.mnemonic} {i.op_str}" for i in cs.disasm(pe.get_data(begin,end-begin),begin))+"\n",encoding="utf-8")
    print(f"{begin:x}-{end:x} -> {output}")


if __name__=="__main__":
    main()
