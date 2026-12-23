"""VM_READ-only: validate captured ServerField by current player sector membership.

Requires a fresh read_server_user_context.py report. Diagnostic contexts are optional.
Never calls a game function or treats a captured pointer as sufficient identity.
"""
import json
import struct
from pathlib import Path
from probe_running_game import Reader, find_game

OUT = Path(__file__).resolve().parents[1] / 'research/campfire-update'
game = find_game()
if not game:
    raise ValueError('Game unavailable')
user = json.loads((OUT / f'server-user-context-{game[0]}.json').read_text())
context_path = OUT / f'spawn-context-argument-{game[0]}.json'
contexts = json.loads(context_path.read_text()) if context_path.exists() else {
    'pid': game[0], 'contexts': []}
if user['pid'] != game[0] or contexts['pid'] != game[0]:
    raise ValueError('Reports belong to another process')
if not user['stable'] or len(user['matches']) != 1:
    raise ValueError('Ambiguous player lookup')
player = int(user['matches'][0]['player']['address'], 16)
r = Reader(*game[:3])
try:
    if r.rtti(player)['type'] != '.?AVServerChildOnlyInGameActor@pa@@':
        raise ValueError('Player identity changed')
    transform = r.ptr(r.ptr(player + 0x68) + 0x1a0)
    # 28330b0 -> 2af1640 reads its candidate at transform+4d8+10.
    # Read the pointer only: do not imitate its native reference/lock operations.
    direct_field = r.ptr(transform + 0x4e8)
    contexts['contexts'].insert(0, {'address': hex(direct_field),
                                   'source': 'player_transform_4e8'})
    sector = r.ptr(transform + 0x528)
    if r.rtti(sector)['type'] != '.?AVServerFieldSector@pa@@':
        raise ValueError('Sector identity changed')
    result = {'pid': game[0], 'sector': hex(sector), 'fields': []}
    seen = set()
    for context in contexts['contexts']:
        field = int(context['address'], 16)
        if field in seen:
            continue
        seen.add(field)
        try:
            if r.rtti(field)['type'] != '.?AVServerField@pa@@':
                continue
            if r.ptr(r.ptr(field) + 0x88) != game[1] + 0x2a2c7e0:
                raise ValueError('Creation method changed')
            grid = r.read(field + 0x250, 0x30)
            start, count = struct.unpack_from('<QI', grid)
            width, height = struct.unpack_from('<II', grid, 0x10)
            if not 0 < count <= 1000000 or width * height != count:
                raise ValueError('Invalid sector grid dimensions')
            delta = sector - start
            contains = 0 <= delta < count * 0x78 and delta % 0x78 == 0
            if r.read(field + 0x250, 0x30) != grid:
                raise ValueError('Grid changed during read')
            result['fields'].append({'address': hex(field), 'grid_start': hex(start),
                                     'count': count, 'width': width, 'height': height,
                                     'contains_player_sector': contains})
        except (OSError, ValueError, UnicodeError) as exc:
            result['fields'].append({'address': hex(field), 'error': str(exc)})
    result['stable'] = (r.ptr(transform + 0x528) == sector and
                        r.ptr(transform + 0x4e8) == direct_field)
    result['unique_match'] = result['stable'] and sum(
        item.get('contains_player_sector', False) for item in result['fields']) == 1
finally:
    r.close()
(OUT / f'player-spawn-field-{game[0]}.json').write_text(
    json.dumps(result, indent=2), encoding='utf8')
print(json.dumps(result))
