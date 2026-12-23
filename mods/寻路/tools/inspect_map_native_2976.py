"""Read-only comparison of 2976 map callback code with saved 2949 evidence."""

from pathlib import Path
import hashlib
import json
import sys

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
sys.path.insert(0, str(ROOT / 'mods/存档装备齿轮添加/build/python-deps'))
import capstone
import pefile

GAME = Path(r'E:\Steam\steamapps\common\Crimson Desert\bin64\CrimsonDesert.exe')
OUT = MOD / 'research/standalone-2976/MAP-NATIVE-2976.json'
EXPECTED = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'


def inspect(pe, rva):
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXCEPTION']])
    function = next((entry for entry in pe.DIRECTORY_ENTRY_EXCEPTION
                     if entry.struct.BeginAddress == rva), None)
    if function is None or not rva < function.struct.EndAddress <= rva + 0x10000:
        raise RuntimeError(f'no bounded function for {rva:#x}')
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    decoder.detail = True
    instructions = list(decoder.disasm(
        pe.get_data(rva, function.struct.EndAddress - rva), rva))
    if not instructions or instructions[-1].address + instructions[-1].size != function.struct.EndAddress:
        raise RuntimeError(f'incomplete function disassembly for {rva:#x}')
    fields = {}
    for item in instructions:
        for operand in item.operands:
            if operand.type != capstone.x86.X86_OP_MEM:
                continue
            displacement = operand.mem.disp
            if 0x400 <= displacement <= 0xc00:
                key = hex(displacement)
                fields.setdefault(key, []).append(hex(item.address))
    return {
        'rva': hex(rva),
        'end_rva': hex(function.struct.EndAddress),
        'first_instructions': [f'{item.address:#x} {item.mnemonic} {item.op_str}'
                               for item in instructions[:14]],
        'field_references': fields,
    }


def main():
    actual = hashlib.sha256(GAME.read_bytes()).hexdigest()
    if actual != EXPECTED:
        raise RuntimeError(f'unexpected game hash: {actual}')
    pe = pefile.PE(str(GAME), fast_load=True)
    report = {
        'game_exe_sha256': actual,
        'source_read_only': str(GAME),
        'world': inspect(pe, 0xda8f60),
        'minimap': inspect(pe, 0xe13cf0),
        'caution': 'Instruction references alone do not establish UI field semantics.',
    }
    OUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({name: {'rva': report[name]['rva'],
                             'fields': len(report[name]['field_references'])}
                      for name in ('world', 'minimap')}))


if __name__ == '__main__':
    main()
