"""Correlate archived XunLu callsites with the supplied 8.1.2 ASI.

Read-only research. Output requires manual review before any binary change.
"""

from difflib import SequenceMatcher
from pathlib import Path
import json
import sys

import pefile

MOD = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MOD.parents[1] / "mods/存档装备齿轮添加/build/python-deps"))
from capstone import Cs, CS_ARCH_X86, CS_MODE_64  # noqa: E402

OLD = pefile.PE(str(MOD / "original/CrimsonRoute.asi"))
NEW = pefile.PE(str(MOD / "research/original-8.1.2/CrimsonRoute.asi"))
DECODER = Cs(CS_ARCH_X86, CS_MODE_64)
FUNCTIONS = {
    0x34C560: 0x28A700,
    0x44A6C0: 0x380F40,
    0x187810: 0x115C10,
}
SITES = {
    0x34D456: 0x2F49C0,
    0x34D732: 0x2F49C0,
    0x44A919: 0x2F49C0,
    0x188BE7: 0x111710,
    0x18B276: 0x112360,
}
NEW_TARGETS = {0x2F49C0: 0x234980, 0x111710: 0xCBAD0,
               0x112360: 0xCC720}


def decode(pe, start):
    entry = next(e.struct for e in pe.DIRECTORY_ENTRY_EXCEPTION
                 if e.struct.BeginAddress == start)
    return list(DECODER.disasm(pe.get_data(start, entry.EndAddress - start),
                               start))


def call_target(instruction):
    if instruction.mnemonic != "call" or not instruction.op_str.startswith("0x"):
        return None
    return int(instruction.op_str, 16)


def main():
    result = {}
    for old_start, new_start in FUNCTIONS.items():
        before = decode(OLD, old_start)
        after = decode(NEW, new_start)
        calls = []
        for site, target in SITES.items():
            if site < old_start or site >= before[-1].address + before[-1].size:
                continue
            old_index = next(index for index, instruction in enumerate(before)
                             if instruction.address == site)
            new_target = NEW_TARGETS[target]
            direct = [instruction for instruction in after
                      if call_target(instruction) == new_target]
            matcher = SequenceMatcher(a=[i.mnemonic for i in before],
                                      b=[i.mnemonic for i in after],
                                      autojunk=False)
            aligned = []
            for a, b, count in matcher.get_matching_blocks():
                if a <= old_index < a + count:
                    aligned.append(after[b + old_index - a])
            calls.append(dict(old_site=hex(site), old_index=old_index,
                              expected_target=hex(new_target),
                              aligned=[dict(site=hex(i.address),
                                            target=hex(call_target(i) or 0))
                                       for i in aligned],
                              direct_candidates=[hex(i.address) for i in direct]))
        result[hex(old_start)] = dict(new_start=hex(new_start),
                                      old_instructions=len(before),
                                      new_instructions=len(after),
                                      callsites=calls)
    path = MOD / "research/original-8.1.2/CALLSITE-CORRELATION.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
