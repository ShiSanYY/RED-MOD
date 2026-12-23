"""Read-only current-player, clock and registry preflight for meditation."""

from pathlib import Path
import hashlib
import json
import struct
import sys
import time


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
    report = {'pid': pid, 'game_sha256': SHA, 'access': 'PROCESS_VM_READ only', 'samples': []}
    try:
        for _ in range(2):
            sample = {}
            report['samples'].append(sample)
            try:
                world = reader.ptr(base + 0x6d69190)
                region = reader.ptr(reader.ptr(world + 0xc8))
                manager = reader.ptr(world + 0x30)
                actor = reader.ptr(reader.ptr(manager + 0x58) + 0xd8)
                table = reader.ptr(actor + 0x68)
                clock = reader.ptr(table + 0x1a0)
                region_key = struct.unpack('<H', reader.read(region + 0x2b2, 2))[0]
                registry = reader.ptr(base + 0x6d6e440)
                count = struct.unpack('<I', reader.read(registry + 8, 4))[0]
                entry = reader.ptr(reader.ptr(registry + 0x58) + region_key * 8)
                stamp = struct.unpack('<5IBBHQ', reader.read(base + 0x6a6d218, 32))
                us = struct.unpack('<Q', reader.read(base + 0x6c8cd70, 8))[0]
                origin = struct.unpack('<Q', reader.read(base + 0x6c8cd68, 8))[0]
                offset = struct.unpack('<q', reader.read(base + 0x6d69438, 8))[0]
                now = us // 1000 + origin + offset
                sample.update({'world': hex(world), 'actor': hex(actor),
                               'region_type': reader.rtti(region), 'clock_type': reader.rtti(clock),
                               'clock_owner_matches': reader.ptr(clock + 8) == actor,
                               'region_frozen': reader.read(region + 0x17c, 1)[0],
                               'region_key': region_key, 'registry_count': count,
                               'registry_override': reader.read(entry + 0x69, 1)[0],
                               'stamp': list(stamp), 'elapsed_ms': now - stamp[-1],
                               'actor_stable': reader.ptr(reader.ptr(manager + 0x58) + 0xd8) == actor,
                               'world_stable': reader.ptr(base + 0x6d69190) == world})
                sample['pass'] = (sample['region_type']['vtable_rva'] == '0x55bcea0'
                                  and sample['clock_type']['vtable_rva'] == '0x55bf248'
                                  and sample['clock_owner_matches'] and not sample['region_frozen']
                                  and 0 <= region_key < count <= 65536
                                  and not sample['registry_override']
                                  and 0 <= sample['elapsed_ms'] <= 86400000
                                  and sample['actor_stable'] and sample['world_stable'])
            except (OSError, ValueError, struct.error) as error:
                sample['error'] = str(error)
                sample['pass'] = False
            time.sleep(0.2)
        report['bytes_read'] = reader.bytes_read
    finally:
        reader.close()
    output = ROOT / 'mods/冥想功能/research/update-2976/LIVE-READONLY.json'
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'pid': pid, 'passes': [x['pass'] for x in report['samples']],
                      'errors': [x.get('error') for x in report['samples']]}, ensure_ascii=False))
    assert all(x['pass'] for x in report['samples'])


if __name__ == '__main__':
    main()
