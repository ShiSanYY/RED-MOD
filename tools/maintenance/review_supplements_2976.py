"""Verify shared 2976 material setter and world global from native code."""

from pathlib import Path
import json

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from capstone.x86 import X86_OP_MEM, X86_REG_RIP

from compare_flow import compare


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'research/update-2976'


def main():
    old = pefile.PE(str(ROOT / 'archive/retired-mods/劲法颜色调整/research/binary/CrimsonDesert.exe'), fast_load=True)
    new = pefile.PE('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe', fast_load=True)
    historical = json.loads((ROOT / 'research/update-2949/FLOW.json').read_text('utf-8'))['0x2d8c000']
    setter = compare(old, new, 0x2d8c000, 0x2d8c080)
    assert not historical['differences'] and not historical['limited']
    assert not setter['differences'] and not setter['limited'] and setter['instructions'] == historical['instructions'] == 62
    assert new.get_data(0x2d8c080, 32) == bytes.fromhex('48895c24084889742410574883ec30488bf9488db1f4000000c5fa1002c5f82e')
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    refs = []
    for address in (0x36190b, 0x3619e6, 0x361b87):
        ins = next(md.disasm(new.get_data(address, 15), address, count=1))
        targets = [ins.address + ins.size + operand.mem.disp for operand in ins.operands
                   if operand.type == X86_OP_MEM and operand.mem.base == X86_REG_RIP]
        assert targets == [0x6d69190]
        refs.append({'instruction': hex(address), 'target': hex(targets[0]),
                     'text': ins.mnemonic + ' ' + ins.op_str})
    mappings = {'0x2d8c010': {'new': '0x2d8c080', 'evidence': '62-instruction native flow + exact 32-byte entry'},
                '0x6d691b0': {'new': '0x6d69190', 'evidence': 'three independent native RIP references + read-only process chain'}}
    (OUT / 'REVIEWED-SUPPLEMENTS.json').write_text(json.dumps({'mappings': mappings,
                         'setter_flow': setter, 'world_references': refs}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(mappings))


if __name__ == '__main__':
    main()
