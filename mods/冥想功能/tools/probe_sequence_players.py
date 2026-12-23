"""Read-only sequence-player inventory from the statically recovered query path.

33FC900 queries +38/+48/+58 vectors and +B8 records (stride 0x18).
33FAA00 writes the path name at player+100; 12968430 writes ID at +1D8.
The inventory does not call either function, retain objects, or prove playback.
"""
import json
import struct
from datetime import datetime, timezone
from probe_playback_clock import open_session
from probe_running_game import ROOT, Reader
from match_action_name_hashes import name_hash
from read_sequence_stage_context import read_stage_context


def observe_sequences(game, details_for=()):
    if len(details_for) > 32 or any(len(n) > 239 for n in details_for):
        raise ValueError('Detail name filter outside bounds')
    reader = Reader(*game[:3])
    checks = []

    def read(address, size):
        value = reader.read(address, size)
        checks.append((address, value))
        return value

    def ptr(address):
        return struct.unpack('<Q', read(address, 8))[0]

    def kind(address):
        try:
            return reader.rtti(address)
        except (OSError, ValueError, UnicodeError) as exc:
            return {'unresolved': str(exc)}

    def name(field):
        wrapper = ptr(field)
        chars, length, cached = struct.unpack('<QII', read(wrapper, 16))
        if cached != 0xffffffff and length > 239:
            raise ValueError('Name length outside limit')
        raw = reader.read(chars, 240 if cached == 0xffffffff else length + 1)
        if b'\0' not in raw:
            raise ValueError('Unterminated name')
        raw = raw.split(b'\0', 1)[0]
        if not all(32 <= v < 127 for v in raw):
            raise ValueError('Non-ASCII name')
        checks.append((chars, raw + b'\0'))
        key = name_hash(raw)
        if cached != 0xffffffff and (length != len(raw) or cached != key):
            raise ValueError('Cached name mismatch')
        return {'text': raw.decode('ascii'), 'hash': hex(key), 'cached_hash': hex(cached)}

    try:
        root = ptr(game[1] + 0x6c297b8)
        phase = ptr(root + 0x38)
        phase_type = kind(phase)
        if phase_type.get('type') != '.?AVPhaseSequencerManager@pa@@':
            raise ValueError('Unexpected phase manager')
        system = ptr(phase + 0x30)
        if ptr(system) != game[1] + 0x5b63f48:
            raise ValueError('Sequence-system identity differs from observed version')
        prefix = reader.read(game[1] + 0x33fc900, 20)
        if prefix.hex() != '48895c240848896c24104889742420574883ec20':
            raise ValueError('Query implementation changed')
        lists = []
        total = 0
        for offset, stride in ((0x38, 8), (0x48, 8), (0x58, 8), (0xb8, 0x18)):
            vector = ptr(system + offset)
            count = struct.unpack('<I', read(system + offset + 8, 4))[0]
            total += count
            if total > 48:
                raise ValueError('Sequence inventory exceeds bounded budget')
            entries = []
            for index in range(count):
                player = ptr(vector + index * stride)
                entry = {'index': index, 'address': hex(player)}
                if player:
                    entry['vtable_rva'] = hex(ptr(player) - game[1])
                    entry['rtti'] = kind(player)
                    entry['id'] = struct.unpack('<I', read(player + 0x1d8, 4))[0]
                    entry['flag_1d1'] = read(player + 0x1d1, 1)[0]
                    entry['name'] = name(player + 0x100)
                    entry['prefix'] = reader.read(player, 0x110).hex()
                    entry['state_region'] = reader.read(player + 0x1d0, 0xc0).hex()
                    if entry['name']['text'] in details_for:
                        entry['related_objects'] = []
                        # These fields are evidenced by 33FAA00/12968430 and
                        # the captured player state. Descriptions stay neutral
                        # where resource subtype/ownership is not established.
                        for field in (0x1e8, 0x1f8):
                            related = ptr(player + field)
                            detail = {'field': hex(field), 'address': hex(related)}
                            if related:
                                detail['rtti'] = kind(related)
                                detail['prefix'] = reader.read(related, 128).hex()
                                table = ptr(related)
                                if game[1] <= table < game[1] + game[2] - 160:
                                    detail['vtable_rva'] = hex(table - game[1])
                                    detail['vtable_prefix'] = reader.read(table, 160).hex()
                                if field == 0x1f8 and detail['rtti'].get('type') == '.?AVClientSequencerStage@pa@@':
                                    try:
                                        detail['stage_context'] = read_stage_context(reader, game, related)
                                        detail['stage_context']['sequence_id_matches'] = (
                                            detail['stage_context']['sequence_id_298'] == entry['id'])
                                    except (OSError, ValueError, UnicodeError) as exc:
                                        # Keep the valid sequence/body observation even if
                                        # its separately-read stage is being torn down.
                                        detail['stage_context_error'] = str(exc)
                            entry['related_objects'].append(detail)
                entries.append(entry)
            lists.append({'offset': hex(offset), 'stride': stride, 'count': count, 'entries': entries})
        stable = all(reader.read(a, len(v)) == v for a, v in checks)
        return {'pid': game[0], 'system': hex(system), 'phase_type': phase_type,
                'lists': lists, 'links_stable': stable, 'bytes_read': reader.bytes_read,
                'scope': __doc__, 'function_called': False, 'owns_references': False}
    finally:
        reader.close()


if __name__ == '__main__':
    game, _ = open_session()
    report = observe_sequences(game)
    path = ROOT / 'research/runtime_observations' / (
        'sequence_players_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), **report}, indent=2))
    if not report['links_stable']:
        raise ValueError('Sequence links changed; discard association')
