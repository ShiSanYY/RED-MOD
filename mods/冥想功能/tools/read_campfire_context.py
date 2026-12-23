"""Bounded VM_READ-only player/world survey; no game calls, input or injection."""
import json
import struct
import math
from pathlib import Path
from probe_running_game import Reader, find_game

ROOT = Path(__file__).resolve().parents[1]


def main():
    game = find_game()
    if not game:
        raise RuntimeError('Game is not running')
    r = Reader(*game[:3])
    report = {'pid': game[0], 'mode': 'VM_READ only', 'components': [], 'systems': []}
    def survey(address, length):
        rows = []
        for start in range(0, length, 512):
            data = r.read(address + start, min(512, length - start))
            for i in range(0, len(data), 8):
                ptr = struct.unpack_from('<Q', data, i)[0]
                if not 0x10000 <= ptr < 0x800000000000:
                    continue
                try:
                    rows.append({'offset': hex(start + i), 'address': hex(ptr), **r.rtti(ptr)})
                except (OSError, ValueError, UnicodeError):
                    pass
        return rows
    try:
        world = r.ptr(game[1] + 0x6c2d9f0)
        manager = r.ptr(world + 0x30)
        user = r.ptr(manager + 0x58)
        actor = r.ptr(user + 0xd8)
        report['player_type'] = r.rtti(actor)
        if report['player_type']['type'] != '.?AVClientChildOnlyInGameActor@pa@@':
            raise ValueError('Unexpected player type')
        table = r.ptr(actor + 0x68)
        report['components'] = survey(table, 512)
        report['systems'] = survey(world, 512)
        # Layout leads: preserved master-looter/signatures.h. Revalidate live;
        # old offsets alone are not evidence for a new native call contract.
        report['actor_lists'] = []
        # CrimsonDesertTools controlled_char.cpp records pointer/count/cap;
        # the earlier count/cap/pointer lead only found player-only lists.
        for off in range(0x100, 0x3f1, 8):
            ptr, count, cap = struct.unpack('<QII', r.read(manager + off, 16))
            if 0 < count <= cap <= 65536 and ptr >= 0x10000:
                report['actor_lists'].append({'offset': hex(off), 'count': count, 'capacity': cap, 'pointer': hex(ptr)})
        tf = r.ptr(table + 0x1a0)
        def position(tf):
            raw = r.read(tf + 0x98, 44)
            x, y, z, tx, tz = struct.unpack_from('<3f2h', raw, 28)
            return [x + tx * 1000, y, z + tz * 1000]
        player_pos = position(tf)
        report['player_position'] = player_pos
        report['nearby'] = []
        candidates = sorted(report['actor_lists'], key=lambda row: -row['count'])
        for listing in candidates:
            ptr = int(listing['pointer'], 16)
            for i in range(min(listing['count'], 400)):
                if r.bytes_read > 48000:
                    report['scan_truncated'] = True
                    break
                try:
                    obj = r.ptr(ptr + i * 8)
                    slots = r.ptr(obj + 0x68)
                    pos = position(r.ptr(slots + 0x1a0))
                    distance = math.dist(pos, player_pos)
                    if not math.isfinite(distance) or distance > 8:
                        continue
                    item = {'actor': hex(obj), 'position': pos, 'distance': distance, **r.rtti(obj)}
                    item['components'] = survey(slots, 128)
                    for comp in item['components']:
                        if 'GimmickActorComponent' not in comp['type']:
                            continue
                        address = int(comp['address'], 16)
                        for a, b in ((0x18, 0x38), (0x58, 0x18)):
                            try:
                                string = r.ptr(r.ptr(r.ptr(address + a) + b))
                                comp['prefab'] = r.read(string, 240).split(b'\0', 1)[0].decode('ascii')
                                break
                            except (OSError, ValueError, UnicodeError):
                                pass
                    report['nearby'].append(item)
                except (OSError, ValueError, UnicodeError):
                    continue
        report['interaction_fields'] = []
        for row in report['components']:
            if 'Interaction' in row['type'] or 'Gimmick' in row['type']:
                report['interaction_fields'].append({'component': row, 'fields': survey(int(row['address'], 16), 512)})
        report['stable'] = r.ptr(user + 0xd8) == actor and r.ptr(game[1] + 0x6c2d9f0) == world
        report['bytes_read'] = r.bytes_read
    finally:
        r.close()
    out = ROOT / 'research/campfire-update'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'live-context.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps({k: report[k] for k in ('pid', 'actor_lists', 'nearby', 'stable', 'bytes_read')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
