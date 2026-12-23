"""Read-only check of the relocated XunLu map callback slots."""

from pathlib import Path
import hashlib
import json
import struct
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'mods/无限生存与风雨项链零冷却/tools'))
from memory_readonly import find_game, Reader

GAME = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')
SHA = '57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'


def main():
    assert hashlib.sha256(GAME.read_bytes()).hexdigest() == SHA
    pid, base, size, path = find_game()
    assert Path(path).resolve() == GAME.resolve()
    reader = Reader(pid, base, size)
    rows = []
    try:
        for name, slot, target in [('world', 0x5670068, 0xda8f60),
                                   ('minimap', 0x5674f18, 0xe13cf0)]:
            first = reader.ptr(base + slot)
            second = reader.ptr(base + slot)
            rows.append({'name': name, 'slot_rva': hex(slot), 'target_rva': hex(target),
                         'observed_rva': hex(first - base),
                         'stable': first == second, 'original': first == base + target})
        total = reader.bytes_read
    finally:
        reader.close()
    report = {'pid': pid, 'game_sha256': SHA, 'access': 'PROCESS_VM_READ only',
              'rows': rows, 'bytes_read': total, 'process_written': False}
    out = ROOT / 'mods/寻路/research/update-2976/LIVE-SLOTS.json'
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))
    assert all(x['stable'] and x['original'] for x in rows)


if __name__ == '__main__':
    main()
