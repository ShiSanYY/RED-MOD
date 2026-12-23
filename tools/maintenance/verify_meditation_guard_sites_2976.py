"""Compare the three overlooked meditation guard sites with native code."""

from pathlib import Path
import hashlib
import json

import capstone
import pefile


ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / 'archive/retired-mods/劲法颜色调整/research/binary/CrimsonDesert.exe'
NEW = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
OUT = ROOT / 'mods/冥想功能/research/update-2976/GUARD-SITE-NATIVE.json'
SITES = [
    ('environment third addition', 0x3c6194d, 0x3c619ad),
    ('weather script tick', 0xcd8ec0, 0xcd8e40),
    ('leaf filter', 0x4c448a, 0x4c448a),
]
ALLOWED_OPERAND_CHANGES = {
    'environment third addition': {0},
    'weather script tick': {9, 43},
    'leaf filter': {22},
}


def instructions(pe, address):
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    return [{'offset': x.address - address, 'size': x.size, 'mnemonic': x.mnemonic,
             'operand': x.op_str, 'bytes': x.bytes.hex()}
            for x in decoder.disasm(pe.get_data(address, 96), address) if x.address < address + 64]


def main():
    assert hashlib.sha256(OLD.read_bytes()).hexdigest() == '6d348be9d52f81bd35cf7c55e73a5dbfc96cc8268438387c91f7f62c82381fa7'
    assert hashlib.sha256(NEW.read_bytes()).hexdigest() == '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
    old, new = pefile.PE(str(OLD), fast_load=True), pefile.PE(str(NEW), fast_load=True)
    records = []
    for name, old_address, new_address in SITES:
        a, b = instructions(old, old_address), instructions(new, new_address)
        assert [(x['offset'], x['size'], x['mnemonic']) for x in a] == [
            (x['offset'], x['size'], x['mnemonic']) for x in b], name
        differences = {x['offset'] for x, y in zip(a, b) if x['operand'] != y['operand']}
        assert differences == ALLOWED_OPERAND_CHANGES[name], (name, differences)
        records.append({'name': name, 'old_rva': hex(old_address), 'new_rva': hex(new_address),
                        'old_first32': old.get_data(old_address, 32).hex(),
                        'new_first32': new.get_data(new_address, 32).hex(),
                        'old': a, 'new': b, 'instruction_shape_same': True,
                        'operand_change_offsets': sorted(differences)})
    OUT.write_text(json.dumps({'old_game_sha256': hashlib.sha256(OLD.read_bytes()).hexdigest(),
                               'new_game_sha256': hashlib.sha256(NEW.read_bytes()).hexdigest(),
                               'sites': records}, indent=2) + '\n', encoding='utf-8')
    for row in records:
        print(row['name'], row['old_rva'], row['new_rva'], 'instruction shape preserved')
        print('old:', [(x['mnemonic'], x['operand']) for x in row['old'][:8]])
        print('new:', [(x['mnemonic'], x['operand']) for x in row['new'][:8]])


if __name__ == '__main__':
    main()
