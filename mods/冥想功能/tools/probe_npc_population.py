"""Bounded, VM_READ-only actor metadata and appearance survey. No native calls."""
import json
import struct
from datetime import datetime, timezone
from probe_playback_clock import open_session
from probe_running_game import Reader, ROOT

game, anchor = open_session()
r = Reader(*game[:3])
try:
    world = r.ptr(game[1] + anchor)
    manager = r.ptr(world + 0x30)
    user = r.ptr(manager + 0x58)
    player = r.ptr(user + 0xd8)
    array = r.ptr(manager + 0x128)
    count, cap = struct.unpack('<II', r.read(manager + 0x130, 8))
    if not 0 <= count <= cap <= 4096 or r.ptr(array) != player:
        raise ValueError('Actor array descriptor not verified')
    entries = []
    for start in range(0, cap, 64):
        entries.extend(struct.unpack('<' + 'Q'*min(64, cap-start), r.read(array + start*8, min(64, cap-start)*8)))
finally:
    r.close()

rows = []
# One bounded population snapshot, not an unbounded process scan.
for actor in list(dict.fromkeys(a for a in entries if a >= 0x10000))[:96]:
    r = Reader(*game[:3])
    row = {'actor': hex(actor), 'player': actor == player}
    try:
        row['type'] = r.rtti(actor)
        metadata = r.ptr(actor + 0x88)
        row['metadata'] = r.read(metadata, 16).hex()
        row['category'] = r.read(metadata + 1, 1)[0]
        table = r.ptr(actor + 0x68)
        control = r.ptr(table + 0x40)
        row['control'] = r.rtti(control)
        holder = r.ptr(control + 0x40)
        string = r.ptr(holder + 0x38)
        raw = r.read(string, 32)
        length, capacity = struct.unpack_from('<QQ', raw, 16)
        chars = r.ptr(string) if capacity >= 16 or not 0 < length <= capacity < 1048576 else string
        row['appearance'] = r.read(chars, 160).split(b'\0', 1)[0].decode('ascii')
        row['user_owner'] = hex(r.ptr(actor + 0xa0))
        row['stable'] = r.ptr(actor + 0x68) == table and r.ptr(table + 0x40) == control
    except (OSError, ValueError, UnicodeError) as exc:
        row['error'] = str(exc)
    finally:
        r.close()
    rows.append(row)
result = {'pid': game[0], 'at': datetime.now(timezone.utc).isoformat(), 'capacity': cap,
          'nonzero': sum(a >= 0x10000 for a in entries), 'actors': rows}
(ROOT/'research/npc_population_116.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result, indent=2))
