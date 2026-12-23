"""Bounded passive inspection of the current player's own sequence manager.

ClientSelfSequencerActorComponent+18 is used by 996880 and 9BE1820.
Factory 996780 creates ClientSequencerStageManager, independently RTTI-checked.
Surveyed pointer fields remain candidates unless their use is separately proven.
"""
import json
import struct
from datetime import datetime, timezone
from probe_playback_clock import open_session
from probe_running_game import Reader, ROOT


def observe_manager(game, anchor):
    reader = Reader(*game[:3])
    checks = []

    def pointer(address):
        value = reader.ptr(address)
        checks.append((address, value))
        return value

    def kind(address):
        try:
            return reader.rtti(address)
        except (ValueError, OSError, UnicodeError):
            return None

    def require(address, expected):
        identity = kind(address)
        if not identity or identity['type'] != expected:
            raise ValueError('Unexpected object type: ' + str(identity))
        return identity

    try:
        world = pointer(game[1] + anchor)
        actors = pointer(world + 0x30)
        require(actors, '.?AVClientActorManager@pa@@')
        user = pointer(actors + 0x58)
        require(user, '.?AVClientUserActor@pa@@')
        actor = pointer(user + 0xd8)
        require(actor, '.?AVClientChildOnlyInGameActor@pa@@')
        table = pointer(actor + 0x68)
        component = pointer(table + 21 * 8)
        component_type = require(component, '.?AVClientSelfSequencerActorComponent@pa@@')
        manager = pointer(component + 0x18)
        manager_type = require(manager, '.?AVClientSequencerStageManager@pa@@')
        if pointer(manager) != game[1] + 0x54b7670:
            raise ValueError('Manager vtable differs from pinned version')
        raw = reader.read(manager, 512) + reader.read(manager + 512, 0xe8)
        actor_prefix = reader.read(actor, 0x80)
        related = []
        # Manager size 0x2E8 is evidenced by its factory. This is a bounded
        # candidate survey, not a contract for dereferencing arbitrary fields.
        for offset in range(8, 0x2e8, 8):
            candidate = struct.unpack_from('<Q', raw, offset)[0]
            if not 0x10000 <= candidate < 0x800000000000:
                continue
            identity = kind(candidate)
            if not identity:
                continue
            checks.append((manager + offset, candidate))
            related.append({'field': hex(offset), 'address': hex(candidate), 'rtti': identity})
        vectors = []
        for offset in (0x1a0, 0x1b0, 0x1c0):
            vector = pointer(manager + offset)
            count_raw = reader.read(manager + offset + 8, 4)
            count = struct.unpack('<I', count_raw)[0]
            if count > 16:
                raise ValueError('Manager vector exceeds read budget')
            entries = []
            for i in range(count):
                value = pointer(vector + i * 8)
                entries.append({'index': i, 'address': hex(value), 'rtti': kind(value)})
            vectors.append({'field': hex(offset), 'count': count, 'entries': entries})
            if reader.read(manager + offset + 8, 4) != count_raw:
                raise ValueError('Manager vector count changed')
        stable = all(reader.ptr(a) == v for a, v in checks)
        return {'pid': game[0], 'actor': hex(actor), 'component': hex(component),
                'component_rtti': component_type, 'manager': hex(manager), 'manager_rtti': manager_type,
                'manager_bytes': raw.hex(), 'actor_prefix': actor_prefix.hex(),
                'related_objects': related, 'vectors': vectors,
                'links_stable': stable, 'bytes_read': reader.bytes_read, 'scope': __doc__,
                'function_called': False, 'owns_references': False}
    finally:
        reader.close()


if __name__ == '__main__':
    game, anchor = open_session()
    report = observe_manager(game, anchor)
    path = ROOT / 'research/runtime_observations' / ('self_sequence_manager_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(path), **{k: v for k, v in report.items() if k != 'manager_bytes'}}, indent=2))
    if not report['links_stable']:
        raise ValueError('Manager links changed; discard associations')
