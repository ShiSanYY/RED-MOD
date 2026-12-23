"""Read-only cross-check of descriptor+0xd0 against live client component+0x48."""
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
    raise ValueError('Expected current-process log')
rows = []
for line in sources[0].read_text().splitlines():
    try:
        row = json.loads(line)
    except json.JSONDecodeError:
        continue
    if 'sample' in row:
        rows.append(row)
clients = {bytes.fromhex(r['actor_bytes'])[0x60:0x64]: r for r in rows if r.get('kind', 0) == 0}
checks = []
seen = set()
for row in reversed(rows):
    if row.get('kind') != 1:
        continue
    ordinal = struct.unpack_from('<H', bytes.fromhex(row['descriptor']), 0xd0)[0]
    if ordinal in seen:
        continue
    entity = bytes.fromhex(row['actor_bytes'])[0x60:0x64]
    client = clients.get(entity)
    if not client:
        continue
    reader = Reader(*game[:3])
    try:
        actor = int(client['actor'], 16)
        if reader.read(actor + 0x60, 4) != entity:
            continue
        if reader.rtti(actor)['vtable_rva'] != '0x5477468':
            continue
        table = reader.ptr(actor + 0x68)
        component = reader.ptr(table + 0x30)
        if reader.rtti(component)['type'] != '.?AVClientGimmickActorComponent@pa@@':
            continue
        live = struct.unpack('<H', reader.read(component + 0x48, 2))[0]
        if reader.read(actor + 0x60, 4) != entity or reader.ptr(table + 0x30) != component:
            continue
        checks.append({'sample': row['sample'], 'client_sample': client['sample'],
                       'descriptor_ordinal': ordinal, 'live_ordinal': live,
                       'matches': live == ordinal})
        seen.add(ordinal)
    except (OSError, ValueError, UnicodeError):
        pass  # Expired objects are not evidence.
    finally:
        reader.close()
    if len(checks) >= 12:
        break
result = {'pid': game[0], 'checks': checks, 'all_match': bool(checks) and all(c['matches'] for c in checks)}
(OUT / f'instant-live-ordinal-check-{game[0]}.json').write_text(json.dumps(result, indent=2), encoding='utf8')
print(json.dumps(result))
