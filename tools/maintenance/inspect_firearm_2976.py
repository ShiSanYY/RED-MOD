"""Locate native references near saved firearm world-pointer call sites."""

from pathlib import Path
import json

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from capstone.x86 import X86_OP_MEM, X86_REG_RIP


ROOT = Path(__file__).resolve().parents[2]
GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')


def main():
    pe = pefile.PE(str(GAME), fast_load=True)
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    start = 0x361000
    raw = pe.get_data(start, 0x2000)
    rows = []
    for offset in range(len(raw) - 15):
        ins = next(md.disasm(raw[offset:offset + 15], start + offset, count=1), None)
        if not ins:
            continue
        for op in ins.operands:
            if op.type != X86_OP_MEM or op.mem.base != X86_REG_RIP:
                continue
            target = ins.address + ins.size + op.mem.disp
            if 0x6d68f00 <= target <= 0x6d69400:
                rows.append({'instruction': hex(ins.address), 'text': f'{ins.mnemonic} {ins.op_str}',
                             'target': hex(target)})
    out = ROOT / 'research/update-2976/FIREARM-NATIVE-REFERENCES.json'
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(rows, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
