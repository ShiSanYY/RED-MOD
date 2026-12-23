"""Disassemble bounded functions containing verified literal skill 9136 uses."""

import bisect
from pathlib import Path

import capstone
import pefile

EXE = Path(r"E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe")
pe = pefile.PE(str(EXE), fast_load=True)
pe.parse_data_directories(directories=[3])
bounds = sorted((x.struct.BeginAddress, x.struct.EndAddress) for x in pe.DIRECTORY_ENTRY_EXCEPTION)
starts = [x[0] for x in bounds]
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
for target in (0x2b1f5b0, 0x2b20000):
    index = bisect.bisect_right(starts, target) - 1
    begin, end = bounds[index]
    print(f"TARGET {target:x} FUNCTION {begin:x}-{end:x}")
    if not begin <= target < end or end - begin > 0x4000:
        continue
    for instruction in cs.disasm(pe.get_data(begin, end - begin), begin):
        if target <= instruction.address <= target + 0x180:
            print(f"{instruction.address:x}: {instruction.mnemonic} {instruction.op_str}")
