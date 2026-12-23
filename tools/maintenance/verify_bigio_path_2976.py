"""Verify the changed prefab-path entry from two independent native callers."""
from pathlib import Path
import json

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64


ROOT = Path(__file__).resolve().parents[2]
GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
OUT = ROOT / 'mods/比吉奥内模型替换/research/update-2976'


def destination(pe, md, rva, mnemonic):
    instruction = next(md.disasm(pe.get_data(rva, 16), rva, count=1))
    assert instruction.mnemonic == mnemonic
    return instruction, int(instruction.op_str, 16)


def main():
    pe = pefile.PE(str(GAME), fast_load=True)
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    expected = 0x109a8ba0
    rows = []
    for return_rva in (0xa5cdea, 0x6c481a):
        call, bridge = destination(pe, md, return_rva - 5, 'call')
        assert call.size == 5 and bridge == 0x2c9ede0
        jump, target = destination(pe, md, bridge, 'jmp')
        assert jump.size == 5 and target == expected
        rows.append({'return_rva': hex(return_rva), 'call_rva': hex(call.address),
                     'bridge_rva': hex(bridge), 'target_rva': hex(target)})
    assert pe.get_data(expected, 15) == bytes.fromhex('48895c2410555657415641574881ec')
    result = {'game_build': '1.0.0.2976', 'previous_entry': '0x107dade0',
              'current_entry': hex(expected), 'independent_callers': rows,
              'prologue_15_bytes': pe.get_data(expected, 15).hex(),
              'scope': 'entry and calling path verified; complete function semantics and game effect pending'}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'PREFAB-PATH.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
