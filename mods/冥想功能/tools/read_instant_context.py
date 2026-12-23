"""Bounded VM_READ-only survey of an existing captured native server actor.

Only records RTTI/pointer leads. Does not invoke functions or mutate the game.
"""
import json
import struct
from pathlib import Path
from probe_running_game import Reader, find_game

OUT = Path(__file__).resolve().parents[1] / 'research/campfire-update'
game = find_game()
if not game:
    raise ValueError('Game unavailable')
sources = list(OUT.glob(f'native-probe-v2-{game[0]}-*.jsonl'))
if len(sources) != 1:
    raise ValueError('Expected one current diagnostic log')
rows = []
for line in sources[0].read_text().splitlines():
    try:
        row = json.loads(line)
    except json.JSONDecodeError:
        continue
    if row.get('kind') == 1:
        rows.append(row)
results = []
for row in reversed(rows[-64:]):
    r = Reader(*game[:3])
    try:
        actor = int(row['actor'], 16)
        identity = bytes.fromhex(row['actor_bytes'])[0x60:0x64]
        if r.read(actor + 0x60, 4) != identity:
            continue
        data = r.read(actor, 192)
        root_type = r.rtti(actor)
        if not root_type['type'].startswith('.?AVServer'):
            continue
        descriptor = bytes.fromhex(row['descriptor'])
        result = {'sample': row['sample'], 'actor': hex(actor), 'type': root_type,
                  'ordinal': struct.unpack_from('<H', descriptor, 0xd0)[0],
                  'creation_kind_byte': descriptor[0xa],
                  'field_4b8': hex(struct.unpack_from('<I', descriptor, 0x4b8)[0]),
                  'pointers': []}
        for offset in range(8, 192, 8):
            ptr = struct.unpack_from('<Q', data, offset)[0]
            try:
                kind = r.rtti(ptr)
                result['pointers'].append({'offset': hex(offset), 'address': hex(ptr), **kind})
            except (OSError, ValueError, UnicodeError):
                pass
        if r.read(actor + 0x60, 4) == identity:
            results.append(result)
    except (OSError, ValueError, UnicodeError):
        pass
    finally:
        r.close()
    if len(results) >= 3:
        break
(OUT / f'instant-context-{game[0]}.json').write_text(json.dumps(results, indent=2), encoding='utf8')
print(json.dumps(results))
