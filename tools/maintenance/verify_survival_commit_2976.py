"""Independently verify the survival resource commit hook in current native code."""
from pathlib import Path
import json

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

ROOT = Path(__file__).resolve().parents[2]
GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
OUT = ROOT / 'mods/无限生存与风雨项链零冷却/research/update-2976'


def main():
    pe = pefile.PE(str(GAME), fast_load=True)
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    hook = 0xc7efdeb
    prologue = bytes.fromhex('5355565741564883ec404c8d7118')
    assert pe.get_data(hook, len(prologue)) == prologue
    assert pe.get_data(hook - 11, 11) == bytes.fromhex('6644894c24204889542410')
    hits = []
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        data = section.get_data()
        offset = data.find(prologue)
        while offset >= 0:
            hits.append(section.VirtualAddress + offset)
            offset = data.find(prologue, offset + 1)
    assert hits == [hook]
    calls = []
    for rva in (0xc7efe75, 0xc7efec3):
        ins = next(md.disasm(pe.get_data(rva, 8), rva, count=1))
        assert ins.mnemonic == 'call' and ins.op_str == '0x17b4040'
        calls.append(hex(rva))
    body = list(md.disasm(pe.get_data(hook, 36), hook))
    assert any(ins.mnemonic == 'mov' and ins.op_str == 'rbx, r8' for ins in body)
    assert any(ins.mnemonic == 'lea' and ins.op_str == 'r14, [rcx + 0x18]' for ins in body)
    result = {'game_build': '1.0.0.2976', 'old_hook': '0xc7443ab',
              'new_hook': hex(hook), 'protected_six_bytes': prologue[:6].hex(),
              'full_prologue_unique_hits': list(map(hex, hits)),
              'entry_prefix': 'stores r9 and rdx; leaves rcx and r8 unchanged before hook',
              'resource_record': 'rcx+0x18, request in r8',
              'native_evaluation_calls': calls, 'evaluation_target': '0x17b4040',
              'scope': 'entry role and call path; runtime effect still needs game verification'}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'COMMIT-NATIVE.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
